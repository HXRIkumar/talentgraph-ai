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


# ─── a role nothing matches must not be named ────────────────────────────────
# `infer_current_role` used to sort every role by blend and return `scored[0]`
# unconditionally. When a skill set matches nothing, every readiness ties at
# 0.0, so the "best-fit current role" was decided by the catalogue's array
# order — roles.json's first entry, reported to the user as an inference, with a
# ranked list of next roles and horizons hanging off it.

OUT_OF_DOMAIN = ["Cooking", "Baking"]


def test_out_of_domain_skills_are_genuinely_unmatched():
    """Guard against a vacuous test: the fixture must reach the all-zero path.

    If a future catalogue scored these above zero, the tests below would pass
    without exercising anything.
    """
    roles = store.get_roles()
    assert roles, "expected a role catalogue"
    assert all(role_readiness(OUT_OF_DOMAIN, r).readiness == 0.0 for r in roles)


def test_unmatched_skills_infer_no_role_rather_than_the_first_in_the_file():
    rr = infer_current_role(OUT_OF_DOMAIN)
    assert rr.role == "", "named a role nothing in the profile matched"
    assert rr.readiness == 0.0
    assert rr.role != store.get_roles()[0]["title"], "returned the catalogue's first entry"
    assert "0 readiness" in rr.explainability.method
    # and the whole trajectory collapses with it — no next roles, no horizons
    result = next_roles(OUT_OF_DOMAIN)
    assert result.current_role == ""
    assert result.next_roles == []


def test_a_typed_title_cannot_resurrect_a_zero_readiness_role():
    """A title the user typed is not evidence about their skills.

    With `recent_title` set the blend is half title-similarity, so an exact
    title match outranks every real fit — including when readiness is 0.0.
    """
    rr = infer_current_role(OUT_OF_DOMAIN, recent_title="Backend Engineer")
    assert rr.role == ""
    # but a title must not suppress a role the skills genuinely do support
    fit = infer_current_role(BACKEND, recent_title="Backend Engineer")
    assert fit.role and fit.readiness > 0.0


def test_the_zero_state_says_which_zero_it_is():
    assert "no skills provided" in infer_current_role([]).explainability.method
    assert "0 readiness" in infer_current_role(OUT_OF_DOMAIN).explainability.method
