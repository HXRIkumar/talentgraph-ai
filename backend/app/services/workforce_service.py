"""workforce_service — org-level talent intelligence over many résumés.

Builds an interpretable per-person profile (current role + ranked next roles via
the trajectory engine), then aggregates: skill distribution, top gaps, internal-
mobility candidates per target role (with evidence), promotion-ready count, and
"potential X" role-potential counts. Every candidate links back to the person and
their readiness — aggregate-level explainability.

All numbers are computed from the interpretable readiness model over the input
profiles (synthetic/illustrative for the demo).
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.workforce import WorkforceBatch
from app.talent import store
from app.talent.trajectory import next_roles, role_readiness

SAMPLE_PROFILES_JSON = Path(__file__).resolve().parent.parent / "talent" / "ontology" / "sample_profiles.json"

MOBILITY_THRESHOLD = 0.60     # readiness to be an internal-mobility candidate
PROMOTION_THRESHOLD = 0.70    # readiness in top next-role to be "promotion-ready"
MAX_BATCH = 50


def build_profile(name: str, skills: list[str], recent_title: Optional[str] = None) -> dict:
    """One person's interpretable profile (no DB)."""
    held, _ = store.resolve_skills(skills)
    traj = next_roles(skills, recent_title=recent_title, top_n=3)
    return {
        "name": name,
        "recent_title": recent_title,
        "skills": held,
        "current_role": traj.current_role,
        "current_readiness": traj.current_readiness.readiness,
        "top_next": [
            {
                "role": r.role,
                "readiness": r.readiness,
                "horizon_months": r.horizon_months,
                "missing_core": r.missing_core,
            }
            for r in traj.next_roles
        ],
    }


def aggregate(profiles: list[dict], target_roles: Optional[list[str]] = None) -> dict:
    """Compute the org-level aggregate. Pure, DB-free, fully testable."""
    n = len(profiles)
    roles_by_title = {r["title"]: r for r in store.get_roles()}

    # default targets = the most common "best next role" across the population
    if not target_roles:
        nxt = Counter(p["top_next"][0]["role"] for p in profiles if p["top_next"])
        target_roles = [r for r, _ in nxt.most_common(6)]
    target_roles = [t for t in target_roles if t in roles_by_title]

    # skill distribution
    counter: Counter = Counter()
    for p in profiles:
        counter.update(p["skills"])
    top_present = [{"skill": s, "count": c} for s, c in counter.most_common(15)]

    # internal-mobility candidates per target role (with evidence)
    mobility: dict[str, dict] = {}
    for tr in target_roles:
        role = roles_by_title[tr]
        cands = []
        for p in profiles:
            if p["current_role"] == tr:
                continue
            rr = role_readiness(p["skills"], role)
            if rr.readiness >= MOBILITY_THRESHOLD:
                cands.append({
                    "name": p["name"],
                    "current_role": p["current_role"],
                    "readiness": rr.readiness,
                    "present_core": rr.present_core,
                    "missing_core": rr.missing_core,   # evidence: exactly what they'd need
                })
        cands.sort(key=lambda c: c["readiness"], reverse=True)
        mobility[tr] = {"ready_count": len(cands), "candidates": cands}

    # top skill gaps vs the union of target-role core skills
    target_core: set[str] = set()
    for tr in target_roles:
        target_core.update(roles_by_title[tr]["core_skills"])
    gap_counter: Counter = Counter()
    for p in profiles:
        held = set(p["skills"])
        for cs in target_core:
            if cs not in held:
                gap_counter[cs] += 1
    top_gaps = [{"skill": s, "missing_in": c} for s, c in gap_counter.most_common(15)]

    # promotion-ready (top next-role readiness high)
    promotion = [
        {
            "name": p["name"],
            "current_role": p["current_role"],
            "next_role": p["top_next"][0]["role"],
            "readiness": p["top_next"][0]["readiness"],
        }
        for p in profiles
        if p["top_next"] and p["top_next"][0]["readiness"] >= PROMOTION_THRESHOLD
    ]

    role_potential = {tr: mobility[tr]["ready_count"] for tr in target_roles}

    return {
        "headcount": n,
        "target_roles": target_roles,
        "top_present_skills": top_present,
        "skill_distribution": dict(counter),
        "top_skill_gaps": top_gaps,
        "mobility_candidates": mobility,
        # The threshold travels with the count: the UI used to label this
        # "readiness >= 70%" from a hardcoded string, which was correct only for
        # as long as nobody changed PROMOTION_THRESHOLD.
        "promotion_ready": {
            "count": len(promotion),
            "people": promotion,
            "threshold_pct": round(PROMOTION_THRESHOLD * 100),
        },
        "role_potential": role_potential,
        "people": [
            {"name": p["name"], "current_role": p["current_role"],
             "skills": p["skills"], "top_next": p["top_next"]}
            for p in profiles
        ],
        "provenance": f"{store.roles_provenance()} | interpretable readiness model",
        "note": "Aggregates computed from the interpretable readiness model; demo profiles are synthetic.",
    }


def load_sample_profiles() -> list[dict]:
    data = json.loads(SAMPLE_PROFILES_JSON.read_text())
    return data["profiles"]


def build_profiles_from_skillsets(skillsets: list[dict]) -> list[dict]:
    """skillsets: [{name, skills, recent_title?}, ...] -> profiles."""
    return [
        build_profile(s["name"], s["skills"], s.get("recent_title"))
        for s in skillsets
    ]


async def process_and_store(
    db: AsyncSession,
    skillsets: list[dict],
    *,
    owner_id: Optional[str] = None,
    name: str = "Workforce batch",
    description: str = "",
    target_role: Optional[str] = None,
) -> WorkforceBatch:
    profiles = build_profiles_from_skillsets(skillsets)
    agg = aggregate(profiles, target_roles=[target_role] if target_role else None)
    batch = WorkforceBatch(
        owner_id=str(owner_id) if owner_id else None,
        name=name,
        description=description,
        aggregate_stats=agg,
    )
    db.add(batch)
    await db.flush()
    return batch


async def get_batch(db: AsyncSession, batch_id: str) -> Optional[WorkforceBatch]:
    res = await db.execute(select(WorkforceBatch).where(WorkforceBatch.id == batch_id))
    return res.scalar_one_or_none()


# ─── PDF extraction path (for real uploads) ──────────────────────────────────

async def extract_skillset_from_pdf(file_path: str, name: str) -> dict:
    """Extract a skillset from one résumé PDF using the deterministic agents."""
    from app.agents.graph import _parser, _skills

    skills: list[str] = []
    pres = await _parser.execute({"file_path": file_path})
    raw_text = pres.output.get("raw_text", "") if pres.success else ""
    if raw_text:
        sres = await _skills.execute({"text": raw_text, "job_description": None})
        if sres.success:
            skills = sres.output.get("present_skills", [])
    return {"name": name, "skills": skills, "recent_title": None}
