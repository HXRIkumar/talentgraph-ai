"""agents/graph.py — the TalentGraph multi-agent orchestration (build.md §3.2).

Refactors the old 5 sequential agents into a LangGraph `StateGraph`. The original
deterministic agents (parser, skill analyzer, ATS, career, feedback) are kept and
called as TOOLS inside the nodes — this is a refactor, not a rewrite. New nodes
(Skill Intelligence, Transparency, Learning) layer the talent engines on top.

    Resume Intelligence
        -> Skill Intelligence
            -> Career Trajectory  ┐
            -> Transparency       ┘-> Learning -> Aggregator

LangSmith tracing is OFF by default; it activates only if the human sets the
standard LANGCHAIN_TRACING_V2 / LANGCHAIN_API_KEY env vars (no account required
for the build to run).
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Optional, TypedDict

from langgraph.graph import END, StateGraph

from app.agents.ats_evaluator_agent import ATSEvaluatorAgent
from app.agents.career_prediction_agent import CareerPredictionAgent
from app.agents.feedback_agent import FeedbackAgent
from app.agents.parser_agent import ParserAgent
from app.agents.skill_analyzer_agent import SkillAnalyzerAgent
from app.talent import store
from app.talent.adjacency import adjacent_skills
from app.talent.fairness import check_scoring_inputs
from app.talent.grounding import STATUS_INSUFFICIENT, assess_content, clean_skills
from app.talent.learning import learning_recommendations
from app.talent.trajectory import next_roles

# Deterministic agents are stateless → instantiate once.
_parser = ParserAgent()
_skills = SkillAnalyzerAgent()
_ats = ATSEvaluatorAgent()
_career = CareerPredictionAgent()
_feedback = FeedbackAgent()


class TalentState(TypedDict, total=False):
    # ── inputs ──
    file_path: Optional[str]
    text: Optional[str]
    job_description: Optional[str]
    recent_title: Optional[str]
    resume_id: Optional[str]
    # ── resume intelligence ──
    raw_text: str
    sections: dict
    content_status: str
    content_reason: str
    present_skills: list[str]
    missing_skills: list[str]
    skill_scores: dict
    recommended_skills: list[dict]
    ats_score: int
    resume_score: int
    component_scores: dict
    strengths: list[str]
    improvements: list[str]
    # ── skill / career / transparency / learning ──
    adjacency: list[dict]
    trajectory: dict
    legacy_predictions: dict
    explainability: dict
    fairness: dict
    bias_warnings: list[dict]
    learning: list[dict]
    ai_feedback_text: str
    result_bundle: dict
    # ── bookkeeping (add-reducer so parallel nodes can append safely) ──
    agent_log: Annotated[list, operator.add]


# ─── Nodes ────────────────────────────────────────────────────────────────────

async def node_resume_intelligence(state: TalentState) -> dict:
    """Parse + extract skills + ATS score using the original deterministic agents."""
    out: dict[str, Any] = {"agent_log": []}
    raw_text = state.get("text") or ""
    sections: dict = {}

    if state.get("file_path"):
        pres = await _parser.execute({"file_path": state["file_path"]})
        out["agent_log"].append(pres.to_log_entry())
        if pres.success:
            raw_text = pres.output.get("raw_text", raw_text)
            sections = pres.output.get("sections", {})
    out["raw_text"] = raw_text
    out["sections"] = sections

    # ── GROUNDING GATE (honesty): blank / non-résumé -> honest empty state ──
    assessment = assess_content(raw_text)
    out["content_status"] = assessment["status"]
    out["content_reason"] = assessment["reason"]
    if assessment["status"] == STATUS_INSUFFICIENT:
        # Derive NOTHING from non-content: no skills, no scores, no downstream.
        out.update({
            "present_skills": [], "missing_skills": [], "skill_scores": {},
            "recommended_skills": [], "resume_score": 0, "ats_score": 0,
            "component_scores": {}, "strengths": [], "improvements": [],
        })
        return out

    sres = await _skills.execute({"text": raw_text, "job_description": state.get("job_description")})
    out["agent_log"].append(sres.to_log_entry())
    # clean false positives (ambiguous tokens, "Apache" vs "Apache Kafka")
    present = clean_skills(sres.output.get("present_skills", []) if sres.success else [])
    out["present_skills"] = present
    if sres.success:
        out["missing_skills"] = sres.output.get("missing_skills", [])
        present_set = set(present)
        out["skill_scores"] = {
            k: v for k, v in sres.output.get("skill_scores", {}).items() if k in present_set
        }
        out["recommended_skills"] = sres.output.get("recommended_skills", [])

    ares = await _ats.execute({
        "text": raw_text, "sections": sections, "skills": present,
    })
    out["agent_log"].append(ares.to_log_entry())
    if ares.success:
        out["resume_score"] = ares.output.get("total_score", 0)
        out["ats_score"] = ares.output.get("ats_score", 0)
        out["component_scores"] = ares.output.get("component_scores", {})
        out["strengths"] = ares.output.get("strengths", [])
        out["improvements"] = ares.output.get("improvements", [])
    return out


def node_skill_intelligence(state: TalentState) -> dict:
    """Embedding-based adjacent-skill intelligence (the new talent layer)."""
    present = state.get("present_skills", [])
    adj = adjacent_skills(present, top_n=15)
    return {
        "adjacency": [a.model_dump() for a in adj],
        "agent_log": [{"agent": "skill_intelligence_agent", "success": True}],
    }


async def node_career_async(state: TalentState) -> dict:
    """Async career node: trajectory (new) + legacy CareerPredictionAgent."""
    present = state.get("present_skills", [])
    traj = next_roles(present, recent_title=state.get("recent_title"), top_n=5)
    log = [{"agent": "career_trajectory_agent", "success": True}]
    legacy: dict = {}
    if present:  # no skills -> no career prediction (honesty gate)
        cres = await _career.execute({
            "present_skills": present,
            "experience_text": state.get("sections", {}).get("experience", ""),
        })
        log.append(cres.to_log_entry())
        if cres.success:
            legacy = cres.output
    return {"trajectory": traj.model_dump(), "legacy_predictions": legacy, "agent_log": log}


def node_transparency(state: TalentState) -> dict:
    """Collect every score's §3.3 payload + run the fairness allowlist."""
    traj = state.get("trajectory", {})
    adjacency = state.get("adjacency", [])
    role_payloads = []
    if traj:
        role_payloads.append(traj.get("current_readiness", {}).get("explainability", {}))
        role_payloads += [r.get("explainability", {}) for r in traj.get("next_roles", [])]
    adj_payloads = [a.get("explainability", {}) for a in adjacency]
    fairness = check_scoring_inputs({"skills", "role_history"}).model_dump()
    bundle = {
        "role_readiness": [p for p in role_payloads if p],
        "adjacency": adj_payloads,
        "contract": "build.md §3.3 — every score carries value/contributors/method/rationale/confidence/provenance",
    }
    return {
        "explainability": bundle,
        "fairness": fairness,
        "bias_warnings": fairness.get("warnings", []),
        "agent_log": [{"agent": "transparency_agent", "success": True}],
    }


async def node_learning(state: TalentState) -> dict:
    """Courses/projects/certs to close gaps (illustrative) + AI feedback text."""
    if state.get("content_status") == STATUS_INSUFFICIENT:
        return {"learning": [], "ai_feedback_text": "",
                "agent_log": [{"agent": "learning_agent", "success": True}]}
    traj = state.get("trajectory", {})
    missing = []
    if traj.get("next_roles"):
        missing = traj["next_roles"][0].get("missing_core", []) + \
            traj["next_roles"][0].get("adjacent_core", [])
    adj_names = [a["skill"] for a in state.get("adjacency", [])][:8]
    recs = learning_recommendations(missing, adj_names, top_n=8)

    feedback_text = ""
    fres = await _feedback.execute({
        "resume_text": state.get("raw_text", ""),
        "scores": state.get("component_scores", {}),
        "missing_skills": state.get("missing_skills", []),
        "present_skills": state.get("present_skills", []),
        "career_predictions": state.get("legacy_predictions", {}).get("predictions", []),
        "strengths": state.get("strengths", []),
        "improvements": state.get("improvements", []),
    })
    if fres.success:
        feedback_text = fres.output.get("summary_feedback", "")
    return {
        "learning": recs,
        "ai_feedback_text": feedback_text,
        "agent_log": [fres.to_log_entry(), {"agent": "learning_agent", "success": True}],
    }


def node_aggregate(state: TalentState) -> dict:
    """Assemble the talent bundle into `career_predictions` so it flows through the
    existing AnalysisResult JSON column with zero schema change."""
    bundle = {
        "content_status": state.get("content_status", "ok"),
        "content_message": state.get("content_reason", ""),
        "component_scores": state.get("component_scores", {}),  # REAL ATS sub-scores
        "predictions": state.get("legacy_predictions", {}).get("predictions", []),
        "current_role": state.get("trajectory", {}).get("current_role"),
        "trajectory": state.get("trajectory", {}),
        "adjacency": state.get("adjacency", []),
        "explainability": state.get("explainability", {}),
        "fairness": state.get("fairness", {}),
        "learning": state.get("learning", []),
        "provenance": f"{store.skills_provenance()} | {store.roles_provenance()}",
    }
    return {
        "result_bundle": bundle,
        "agent_log": [{"agent": "aggregator", "success": True}],
    }


# ─── Graph assembly ───────────────────────────────────────────────────────────

def build_graph():
    g = StateGraph(TalentState)
    g.add_node("resume_intelligence", node_resume_intelligence)
    g.add_node("skill_intelligence", node_skill_intelligence)
    g.add_node("career", node_career_async)
    g.add_node("transparency", node_transparency)
    g.add_node("learning_path", node_learning)
    g.add_node("aggregate", node_aggregate)

    g.set_entry_point("resume_intelligence")
    g.add_edge("resume_intelligence", "skill_intelligence")
    g.add_edge("skill_intelligence", "career")
    g.add_edge("skill_intelligence", "transparency")
    g.add_edge("career", "learning_path")
    g.add_edge("transparency", "learning_path")
    g.add_edge("learning_path", "aggregate")
    g.add_edge("aggregate", END)
    return g.compile()


_COMPILED = None


def get_compiled_graph():
    global _COMPILED
    if _COMPILED is None:
        _COMPILED = build_graph()
    return _COMPILED


async def run_graph(
    *,
    file_path: Optional[str] = None,
    text: Optional[str] = None,
    job_description: Optional[str] = None,
    recent_title: Optional[str] = None,
    resume_id: Optional[str] = None,
) -> dict:
    """Run the TalentGraph end-to-end and return the final state dict."""
    initial: TalentState = {
        "file_path": file_path,
        "text": text,
        "job_description": job_description,
        "recent_title": recent_title,
        "resume_id": resume_id,
        "agent_log": [],
    }
    return await get_compiled_graph().ainvoke(initial)
