"""Phase 3 acceptance — Career Trajectory with grounded explanations.

A backend-developer-like profile should yield infra/platform/senior next roles,
each ranked by readiness, with a full explainability payload and the horizon
HEURISTIC honestly labelled.
"""

import pytest

from app.talent import store
from app.talent.trajectory import (
    horizon_months,
    infer_current_role,
    next_roles,
    role_readiness,
)

pytestmark = pytest.mark.skipif(
    not store.GRAPH_JSON.exists(),
    reason="skill_graph.json not built yet — run scripts/build_skill_graph.py",
)

BACKEND = ["Python", "FastAPI", "PostgreSQL", "Docker", "Git", "REST", "SQL", "Linux"]


def test_infers_a_software_role():
    rr = infer_current_role(BACKEND, recent_title="Backend Developer")
    assert rr.role
    assert rr.readiness > 0
    assert rr.explainability.contributors


def test_next_roles_ranked_by_readiness():
    result = next_roles(BACKEND, recent_title="Backend Developer", top_n=6)
    assert result.next_roles, "expected next-role suggestions"
    readinesses = [r.readiness for r in result.next_roles]
    assert readinesses == sorted(readinesses, reverse=True)
    assert result.current_role != result.next_roles[0].role


def test_every_next_role_has_full_contract():
    result = next_roles(BACKEND, top_n=6)
    for r in result.next_roles:
        e = r.explainability
        assert e.contributors, f"{r.role} missing contributors"
        assert 0.0 <= r.readiness <= 1.0
        assert 6 <= r.horizon_months <= 24
        assert "heuristic" in e.method.lower(), "horizon must be labelled a heuristic"
        assert e.confidence in {"low", "medium", "high"}


def test_readiness_decomposition_is_literal():
    # readiness must equal the sum of positive contributor weights (literal decomposition)
    roles = {r["title"]: r for r in store.get_roles()}
    title = next(iter(roles))
    rr = role_readiness(BACKEND, roles[title])
    pos = sum(c.weight for c in rr.explainability.contributors if c.direction == "positive")
    assert abs(pos - rr.readiness) < 0.02, "readiness should equal sum of positive contributions"


def test_horizon_is_monotonic():
    assert horizon_months(0.9, 0) <= horizon_months(0.6, 2) <= horizon_months(0.2, 6)


def test_missing_skills_show_as_negative_contributors():
    # a role the profile is weak on should expose missing core skills as negatives
    result = next_roles(BACKEND, top_n=8)
    has_negatives = any(
        any(c.direction == "negative" for c in r.explainability.contributors)
        for r in result.next_roles
    )
    assert has_negatives, "expected some missing-skill negative contributors"
