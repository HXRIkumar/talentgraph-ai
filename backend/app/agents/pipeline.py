"""AgentPipeline — thin adapter over the LangGraph TalentGraph (build.md §3.2).

Historically this ran 5 agents in a hand-written sequence. It is now a thin
adapter that invokes the compiled `StateGraph` in `app.agents.graph` and maps the
final state back onto `PipelineResult`, so existing routes/tests keep working
unchanged while every run now also produces adjacency + trajectory +
explainability (carried inside `career_predictions['talent_intelligence']`).
"""

import logging
import time
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

logger = logging.getLogger(__name__)


# ─── Pipeline Result ────────────────────────────────────────────────────────

@dataclass
class PipelineResult:
    """Aggregated result from the pipeline. Same shape as before so the mapping
    in AnalysisService is unchanged; `career_predictions` now also carries the
    full talent-intelligence bundle under the `talent_intelligence` key."""

    resume_id: UUID
    success: bool = True
    resume_score: int = 0
    ats_score: int = 0
    ai_confidence: float = 0.0
    present_skills: list[str] = field(default_factory=list)
    missing_skills: list[str] = field(default_factory=list)
    recommended_skills: list[dict[str, Any]] = field(default_factory=list)
    strengths: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)
    career_predictions: dict[str, Any] = field(default_factory=dict)
    keyword_heatmap: dict[str, float] = field(default_factory=dict)
    ai_feedback_text: str = ""
    agent_pipeline_log: list[dict[str, Any]] = field(default_factory=list)
    raw_text: str = ""
    sections: dict[str, str] = field(default_factory=dict)
    total_execution_ms: float = 0.0


# ─── Pipeline Orchestrator (LangGraph adapter) ───────────────────────────────

class AgentPipeline:
    """Thin adapter: drives the compiled TalentGraph and maps state -> result.

    The deterministic agents (parser, skill analyzer, ATS, career, feedback) now
    live as TOOLS inside the graph's nodes (see app.agents.graph); this class just
    invokes the graph and adapts the output to the legacy `PipelineResult`.
    """

    def __init__(self) -> None:
        # Import here so importing this module stays cheap and avoids cycles.
        from app.agents.graph import get_compiled_graph
        self._graph = get_compiled_graph()
        logger.info("AgentPipeline initialized as LangGraph adapter (TalentGraph)")

    async def run(
        self,
        file_path: str,
        job_description: str | None,
        resume_id: UUID,
    ) -> PipelineResult:
        """Run the TalentGraph on a résumé PDF and map the state to PipelineResult."""
        from app.agents.graph import run_graph

        started = time.perf_counter()
        result = PipelineResult(resume_id=resume_id)
        logger.info("═══ TalentGraph run started ═══ resume_id=%s", resume_id)

        try:
            state = await run_graph(
                file_path=file_path,
                job_description=job_description,
                resume_id=str(resume_id),
            )
        except Exception as exc:  # pragma: no cover - defensive
            logger.exception("TalentGraph run failed: %s", exc)
            result.success = False
            result.total_execution_ms = (time.perf_counter() - started) * 1000
            return result

        # The graph ran to completion, so the analysis SUCCEEDED — even when the
        # content was insufficient (blank / non-résumé). That honest empty state
        # (content_status="insufficient_content", zero skills/scores) must reach
        # the user as a normal 200 response, NOT a 500. Only a hard exception
        # (handled above) is a failure.
        result.raw_text = state.get("raw_text", "") or ""
        result.success = True

        result.sections = state.get("sections", {}) or {}
        result.present_skills = state.get("present_skills", []) or []
        result.missing_skills = state.get("missing_skills", []) or []
        result.recommended_skills = state.get("recommended_skills", []) or []
        result.keyword_heatmap = state.get("skill_scores", {}) or {}
        result.resume_score = state.get("resume_score", 0) or 0
        result.ats_score = state.get("ats_score", 0) or 0
        result.strengths = state.get("strengths", []) or []
        result.improvements = state.get("improvements", []) or []
        result.ai_feedback_text = state.get("ai_feedback_text", "") or ""
        # The full talent-intelligence bundle rides inside career_predictions.
        result.career_predictions = state.get("result_bundle", {}) or {}
        result.agent_pipeline_log = state.get("agent_log", []) or []

        logs = result.agent_pipeline_log
        succeeded = [e for e in logs if e.get("success")]
        # Unit: a 0-1 fraction, converted to a percentage at the render
        # boundary only. It measures the RUN, not the résumé — the share of
        # agents that returned without raising. A blank or non-résumé PDF
        # scores 1.0 here, because every agent completed and correctly
        # extracted nothing. Do not surface it as certainty about the result.
        result.ai_confidence = round(len(succeeded) / max(len(logs), 1), 2)
        result.total_execution_ms = round((time.perf_counter() - started) * 1000, 2)

        logger.info(
            "═══ TalentGraph run completed ═══ resume_id=%s score=%d ats=%d nodes=%d/%d %.1fms",
            resume_id, result.resume_score, result.ats_score,
            len(succeeded), len(logs), result.total_execution_ms,
        )
        return result
