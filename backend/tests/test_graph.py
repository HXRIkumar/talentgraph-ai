"""Phase 5 acceptance — the LangGraph TalentGraph runs end-to-end and every run
produces adjacency + trajectory + explainability (the new intelligence)."""

import asyncio

import pytest

from app.talent import store

pytestmark = pytest.mark.skipif(
    not (store.GRAPH_JSON.exists() and store.ROLES_JSON.exists()),
    reason="ontology artifacts not built yet",
)

SAMPLE_RESUME = """Jane Smith
Experience: Backend Developer at Acme (3 yrs). Built REST APIs with Python and
FastAPI on PostgreSQL, containerised with Docker, deployed on Linux. Daily Git, SQL.
Skills: Python, FastAPI, PostgreSQL, Docker, Git, SQL, Linux, REST
Education: BS Computer Science
"""


def _run():
    from app.agents.graph import run_graph
    return asyncio.run(run_graph(text=SAMPLE_RESUME, recent_title="Backend Developer"))


def test_graph_runs_end_to_end():
    state = _run()
    assert state.get("present_skills"), "resume intelligence should extract skills"
    assert state.get("adjacency"), "skill intelligence should produce adjacency"
    traj = state.get("trajectory", {})
    assert traj.get("current_role")
    assert traj.get("next_roles")
    assert state.get("learning"), "learning node should produce recommendations"
    assert state.get("fairness", {}).get("compliant") is True


def test_bundle_carries_all_intelligence():
    bundle = _run().get("result_bundle", {})
    for key in ("trajectory", "adjacency", "explainability", "fairness", "learning", "provenance"):
        assert key in bundle, f"bundle missing {key}"
    # every next-role carries the §3.3 contract
    for role in bundle["trajectory"]["next_roles"]:
        assert role["explainability"]["contributors"]


def test_all_nodes_executed():
    agents = {e.get("agent") for e in _run().get("agent_log", [])}
    # original deterministic agents are kept as tools…
    assert {"skill_analyzer_agent", "ats_evaluator_agent", "career_prediction_agent"} <= agents
    # …and the new talent nodes ran
    assert {"skill_intelligence_agent", "career_trajectory_agent", "transparency_agent", "aggregator"} <= agents


def test_pipeline_adapter_maps_bundle(monkeypatch):
    """AgentPipeline.run maps graph state -> PipelineResult, bundle in career_predictions."""
    import uuid

    from app.agents import pipeline as pipeline_mod

    async def fake_run_graph(**kwargs):
        return {
            "raw_text": "x", "present_skills": ["Python"], "missing_skills": [],
            "skill_scores": {}, "recommended_skills": [], "resume_score": 42,
            "ats_score": 55, "strengths": [], "improvements": [],
            "ai_feedback_text": "ok", "result_bundle": {"trajectory": {}, "adjacency": []},
            "agent_log": [{"agent": "a", "success": True}, {"agent": "b", "success": False}],
        }

    monkeypatch.setattr(pipeline_mod, "AgentPipeline", pipeline_mod.AgentPipeline)
    from app.agents.graph import get_compiled_graph  # noqa: F401
    monkeypatch.setattr("app.agents.graph.run_graph", fake_run_graph)

    pipe = pipeline_mod.AgentPipeline()
    res = asyncio.run(pipe.run(file_path="x.pdf", job_description=None, resume_id=uuid.uuid4()))
    assert res.success and res.resume_score == 42 and res.ats_score == 55
    assert res.career_predictions == {"trajectory": {}, "adjacency": []}
    assert res.ai_confidence == 0.5  # 1 of 2 agents succeeded
