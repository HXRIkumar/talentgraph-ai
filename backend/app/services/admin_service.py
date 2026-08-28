"""Admin service — platform analytics and user management.

Provides aggregate statistics for the admin dashboard including
score distributions, time-series data, and missing section analysis.
"""

import logging
from collections import Counter
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analysis import AnalysisResult
from app.models.resume import Resume
from app.models.user import User
from app.schemas.analysis import AdminAnalyticsResponse, MonthlyCount
from app.schemas.user import UserResponse

logger = logging.getLogger(__name__)

# Shipped alongside the number so it cannot be read as something else.
CONVERSION_RATE_BASIS = (
    "Percentage of registered users with at least one completed analysis."
)


class AdminService:
    """Admin-level analytics queries and user management."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_analytics(self) -> AdminAnalyticsResponse:
        """Compute platform-wide analytics for the admin dashboard.

        Returns:
            AdminAnalyticsResponse with total counts, averages,
            score histogram, time-series, and missing section data.
        """
        # ── Total counts ─────────────────────────────────────────────────
        total_users = (
            await self.db.execute(select(func.count(User.id)))
        ).scalar() or 0

        total_resumes = (
            await self.db.execute(select(func.count(Resume.id)))
        ).scalar() or 0

        total_applications = (
            await self.db.execute(select(func.count(AnalysisResult.id)))
        ).scalar() or 0

        # ── Average resume score ─────────────────────────────────────────
        avg_score_raw = (
            await self.db.execute(
                select(func.avg(AnalysisResult.resume_score))
            )
        ).scalar()
        avg_resume_score = round(float(avg_score_raw or 0), 1)

        # ── Most popular career ──────────────────────────────────────────
        most_popular_career = await self._get_most_popular_career()

        # ── Applications over time (last 12 months) ──────────────────────
        applications_over_time = await self._get_applications_over_time()

        # ── Score distribution ───────────────────────────────────────────
        score_distribution = await self._get_score_distribution()

        # ── Top missing sections ─────────────────────────────────────────
        top_missing_sections = await self._get_top_missing_sections()

        # ── Conversion ───────────────────────────────────────────────────
        conversion_rate = await self._get_conversion_rate(total_users)

        return AdminAnalyticsResponse(
            total_users=total_users,
            total_resumes=total_resumes,
            total_applications=total_applications,
            avg_resume_score=avg_resume_score,
            most_popular_career=most_popular_career,
            applications_over_time=applications_over_time,
            score_distribution=score_distribution,
            top_missing_sections=top_missing_sections,
            conversion_rate=conversion_rate,
            conversion_rate_basis=CONVERSION_RATE_BASIS,
        )

    async def _get_conversion_rate(self, total_users: int) -> float:
        """Share of registered users who have completed at least one analysis.

        This used to be the literal 30.0, with a `# placeholder — expand later`
        beside it — an invented number served from an analytics endpoint. It is
        now counted: distinct owners of an analysed résumé, over all users. The
        definition travels with the number in `conversion_rate_basis`, because a
        conversion rate means nothing without one.

        Returns:
            Percentage, one decimal. 0.0 when there are no users — not a guess.
        """
        if not total_users:
            return 0.0
        converted = (
            await self.db.execute(
                select(func.count(func.distinct(Resume.user_id)))
                .select_from(AnalysisResult)
                .join(Resume, Resume.id == AnalysisResult.resume_id)
            )
        ).scalar() or 0
        return round(converted / total_users * 100, 1)

    async def get_operator_metrics(self) -> dict:
        """Operator-console observability (build-3): LLM config, usage, an honest
        cost ESTIMATE, and pipeline health computed from REAL audit logs."""
        from app.config import settings

        total_analyses = (
            await self.db.execute(select(func.count(AnalysisResult.id)))
        ).scalar() or 0

        testing = bool(getattr(settings, "TESTING", False))
        provider = getattr(settings, "LLM_PROVIDER", "gemini")
        model = {
            "openai": getattr(settings, "OPENAI_MODEL", "gpt-4o-mini"),
            "anthropic": getattr(settings, "ANTHROPIC_MODEL", ""),
            "gemini": getattr(settings, "GEMINI_MODEL", ""),
        }.get(provider, provider)

        # An ESTIMATE, and labelled as one everywhere it appears — this is not a
        # bill. The rate is a configured assumption (LLM_COST_PER_ANALYSIS_USD),
        # not a measurement: no token counts are recorded, so nothing here is
        # derived from actual usage. Under TESTING the LLM is mocked, so the
        # honest number is exactly zero.
        per_call_usd = 0.0 if testing else settings.LLM_COST_PER_ANALYSIS_USD
        est_total_usd = round(total_analyses * per_call_usd, 4)
        cost_basis = (
            "Mocked LLM under TESTING — no calls are made, so the cost is 0."
            if testing
            else (
                f"ESTIMATE, not measured: {total_analyses} analyses x a configured "
                f"${per_call_usd}/analysis (LLM_COST_PER_ANALYSIS_USD), assuming one "
                f"short rationale call per analysis. Token usage is not recorded, so "
                f"this tracks the assumption, not the bill."
            )
        )

        # Pipeline health from real agent_pipeline_log across recent analyses.
        rows = (await self.db.execute(
            select(AnalysisResult.agent_pipeline_log)
            .where(AnalysisResult.agent_pipeline_log.isnot(None))
            .order_by(AnalysisResult.created_at.desc())
            .limit(200)
        )).scalars().all()

        agent_stats: dict[str, dict] = {}
        pipeline_runs = 0
        for log in rows:
            if not isinstance(log, list):
                continue
            pipeline_runs += 1
            for e in log:
                if not isinstance(e, dict):
                    continue
                name = e.get("agent", "?")
                s = agent_stats.setdefault(name, {"runs": 0, "ok": 0, "ms_sum": 0.0, "ms_n": 0})
                s["runs"] += 1
                if e.get("success"):
                    s["ok"] += 1
                ms = e.get("execution_ms")
                if isinstance(ms, (int, float)):
                    s["ms_sum"] += ms
                    s["ms_n"] += 1

        agents = [
            {
                "agent": name,
                "runs": st["runs"],
                "success_rate": round(st["ok"] / st["runs"] * 100, 1) if st["runs"] else 0,
                "avg_ms": round(st["ms_sum"] / st["ms_n"], 1) if st["ms_n"] else None,
            }
            for name, st in sorted(agent_stats.items())
        ]
        # Counted from the raw stats, not re-derived from the rounded per-agent
        # percentages above — that round-trip silently lost runs.
        total_runs = sum(st["runs"] for st in agent_stats.values())
        total_ok = sum(st["ok"] for st in agent_stats.values())

        # Pipeline duration is READ, not reconstructed. It used to be the sum of
        # the per-agent execution_ms divided by the number of runs, which is not
        # a duration: only five of the ten graph nodes record a time, and the
        # career/transparency branches run concurrently, so the sum is neither
        # the wall clock nor the total agent work. On a real run it read 68 ms
        # against an actual 91.4. `pipeline_ms` is the perf_counter measurement
        # the pipeline always took and used to throw away.
        #
        # Averaged over the rows that HAVE it, and the count travels with the
        # number: analyses written before 003 are NULL, and an average over a
        # subset presented as if it covered everything is the same defect in a
        # new place.
        timed = (await self.db.execute(
            select(
                func.avg(AnalysisResult.pipeline_ms),
                func.count(AnalysisResult.pipeline_ms),
            )
        )).one()
        avg_pipeline_ms = round(float(timed[0]), 1) if timed[1] else None
        timed_analyses = int(timed[1] or 0)

        return {
            "llm": {"provider": provider, "model": model,
                    "mode": "mocked (TESTING=1, $0)" if testing else "live"},
            "usage": {"total_analyses": total_analyses, "analyses_with_logs": pipeline_runs},
            "cost": {"is_estimate": True,
                     "est_per_analysis_usd": per_call_usd,
                     "est_total_usd": est_total_usd,
                     "basis": cost_basis},
            "pipeline_health": {
                "overall_success_rate": round(total_ok / total_runs * 100, 1) if total_runs else 0,
                # None, not 0, when nothing has been timed — an untimed pipeline
                # is not an instant one.
                "avg_pipeline_ms": avg_pipeline_ms,
                "timed_analyses": timed_analyses,
                "agents": agents,
            },
        }

    async def get_all_users(
        self, skip: int = 0, limit: int = 50
    ) -> list[User]:
        """Return paginated list of all users, newest first.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            List of User models.
        """
        result = await self.db.execute(
            select(User)
            .order_by(User.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_all_analyses(self) -> list[AnalysisResult]:
        """Return all analyses across all users, newest first.

        Returns:
            List of AnalysisResult models.
        """
        result = await self.db.execute(
            select(AnalysisResult)
            .order_by(AnalysisResult.created_at.desc())
            .limit(200)
        )
        return list(result.scalars().all())

    # ─── Private Helpers ─────────────────────────────────────────────────

    async def _get_most_popular_career(self) -> str:
        """Extract the most frequently predicted career role.

        Reads career_predictions JSON from all analyses and counts
        the top-1 prediction role across all records.

        Returns:
            Most popular career role name, or empty string.
        """
        result = await self.db.execute(
            select(AnalysisResult.career_predictions)
            .where(AnalysisResult.career_predictions.isnot(None))
            .limit(500)
        )
        rows = result.scalars().all()

        counter: Counter[str] = Counter()
        for predictions in rows:
            if isinstance(predictions, dict):
                preds = predictions.get("predictions", [])
                if preds and isinstance(preds, list) and len(preds) > 0:
                    top_role = preds[0].get("role", "")
                    if top_role:
                        counter[top_role] += 1

        if counter:
            return counter.most_common(1)[0][0]
        return ""

    async def _get_applications_over_time(self) -> list[MonthlyCount]:
        """Count analyses grouped by month for the last 12 months.

        Returns:
            List of MonthlyCount entries (month string + count).
        """
        result = await self.db.execute(
            select(
                func.to_char(AnalysisResult.created_at, "YYYY-MM").label("month"),
                func.count(AnalysisResult.id).label("count"),
            )
            .group_by("month")
            .order_by("month")
            .limit(12)
        )
        rows = result.all()
        return [
            MonthlyCount(month=row.month, count=row.count)
            for row in rows
        ]

    async def _get_score_distribution(self) -> dict[str, int]:
        """Compute a histogram of resume scores in 5 buckets.

        Buckets: 0-20, 21-40, 41-60, 61-80, 81-100.

        Returns:
            Dict mapping bucket label → count.
        """
        result = await self.db.execute(
            select(AnalysisResult.resume_score)
        )
        scores = [row for row in result.scalars().all()]

        distribution = {"0-20": 0, "21-40": 0, "41-60": 0, "61-80": 0, "81-100": 0}
        for score in scores:
            if score <= 20:
                distribution["0-20"] += 1
            elif score <= 40:
                distribution["21-40"] += 1
            elif score <= 60:
                distribution["41-60"] += 1
            elif score <= 80:
                distribution["61-80"] += 1
            else:
                distribution["81-100"] += 1

        return distribution

    async def _get_top_missing_sections(self) -> list[dict]:
        """Aggregate the most commonly missing resume sections.

        Reads the improvements list from all analyses and counts
        section-related improvement mentions.

        Returns:
            List of {section, count} dicts, sorted by count descending.
        """
        result = await self.db.execute(
            select(AnalysisResult.improvements)
            .where(AnalysisResult.improvements.isnot(None))
            .limit(500)
        )
        rows = result.scalars().all()

        counter: Counter[str] = Counter()
        section_keywords = {
            "Summary": ["summary", "objective", "professional summary"],
            "Skills": ["skills", "technical skills"],
            "Projects": ["project"],
            "Experience": ["experience", "work experience"],
            "Education": ["education"],
            "Formatting": ["format", "header", "ats"],
        }

        for improvements in rows:
            if not isinstance(improvements, list):
                continue
            for imp in improvements:
                imp_lower = imp.lower() if isinstance(imp, str) else ""
                for section, keywords in section_keywords.items():
                    if any(kw in imp_lower for kw in keywords):
                        counter[section] += 1
                        break

        return [
            {"section": section, "count": count}
            for section, count in counter.most_common(10)
        ]
