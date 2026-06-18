"""Tests for the deterministic agents (current AgentResult API).

These agents are now invoked as tools inside the LangGraph (see test_graph.py),
but they remain independently testable. Each `execute()` returns an AgentResult.
"""

import asyncio

from app.agents.ats_evaluator_agent import ATSEvaluatorAgent
from app.agents.skill_analyzer_agent import SkillAnalyzerAgent


def _run(coro):
    return asyncio.run(coro)


def test_skill_analyzer_extracts_skills():
    agent = SkillAnalyzerAgent()
    res = _run(agent.execute({
        "text": "Proficient in Python, JavaScript, React, Docker, PostgreSQL, AWS.",
        "job_description": None,
    }))
    assert res.success
    present = {s.lower() for s in res.output["present_skills"]}
    assert {"python", "javascript", "react"} <= present


def test_skill_analyzer_empty_text():
    agent = SkillAnalyzerAgent()
    res = _run(agent.execute({"text": ""}))
    assert res.success
    assert res.output["present_skills"] == []


def test_skill_analyzer_gap_vs_job():
    agent = SkillAnalyzerAgent()
    res = _run(agent.execute({
        "text": "Skilled in Python and Docker.",
        "job_description": "Need Python, Docker, Kubernetes.",
    }))
    assert res.success
    assert "Kubernetes" in res.output["missing_skills"]


def test_ats_evaluator_scores_in_range():
    agent = ATSEvaluatorAgent()
    res = _run(agent.execute({
        "text": ("John Doe\njohn@example.com\nEXPERIENCE\nSenior Engineer at Google "
                 "2020-Present, built microservices for 1M users.\nEDUCATION\nBS CS MIT\n"
                 "SKILLS\nPython, Docker, AWS, PostgreSQL"),
        "sections": {"experience": "x", "education": "y", "skills": "z"},
        "skills": ["Python", "Docker", "AWS"],
    }))
    assert res.success
    assert 0 <= res.output["ats_score"] <= 100
    assert 0 <= res.output["total_score"] <= 100


def test_ats_evaluator_poor_resume_scores_low():
    agent = ATSEvaluatorAgent()
    res = _run(agent.execute({"text": "hello world", "sections": {}, "skills": []}))
    assert res.success
    assert res.output["total_score"] < 50
