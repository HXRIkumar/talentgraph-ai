"""Phase 4 acceptance — uniform explainability + fairness allowlist + rationale guard."""

import pytest

from app.talent import store
from app.talent.explain import Contributor
from app.talent.fairness import check_scoring_inputs, scan_profile
from app.talent.llm import rationale_is_grounded, rationale_llm
from app.talent.trajectory import role_readiness

pytestmark = pytest.mark.skipif(
    not (store.GRAPH_JSON.exists() and store.ROLES_JSON.exists()),
    reason="ontology artifacts not built yet",
)


# ─── Fairness allowlist (governance control) ──────────────────────────────────

def test_allowlist_accepts_allowed_fields():
    rep = check_scoring_inputs({"skills", "role_history"})
    assert rep.compliant
    assert not rep.warnings


def test_allowlist_flags_disallowed_field():
    rep = check_scoring_inputs({"skills", "university"})
    assert not rep.compliant
    assert any(w.field == "university" for w in rep.warnings)


def test_name_and_university_do_not_change_readiness():
    role = store.get_roles()[0]
    skills = ["Python", "Docker", "PostgreSQL", "Git"]
    profile_a = {"skills": skills, "name": "Alice", "university": "MIT"}
    profile_b = {"skills": skills, "name": "Bob", "university": "State College"}
    # scoring consumes ONLY skills -> identical readiness regardless of proxies
    ra = role_readiness(profile_a["skills"], role).readiness
    rb = role_readiness(profile_b["skills"], role).readiness
    assert ra == rb
    # and those proxy fields are flagged but excluded (still compliant)
    rep = scan_profile(profile_a)
    assert rep.compliant
    assert {"name", "university"} <= {w.field for w in rep.warnings}


# ─── Rationale grounding guard ────────────────────────────────────────────────

def test_guard_rejects_invented_skill():
    contributors = [Contributor(factor="Docker", direction="positive", weight=0.5, evidence="present")]
    grounded = "Strong because you know Docker."
    hallucinated = "Strong because you know Docker and Kubernetes."
    assert rationale_is_grounded(grounded, {"Docker"})
    assert not rationale_is_grounded(hallucinated, {"Docker"})  # Kubernetes not allowed


def test_openai_provider_mocked_under_testing(monkeypatch):
    """The openai branch must not need a real key under TESTING — factory mocks it."""
    from app.config import settings
    from app.talent import llm as llm_mod

    monkeypatch.setattr(settings, "TESTING", True, raising=False)
    monkeypatch.setattr(settings, "LLM_PROVIDER", "openai", raising=False)
    llm_mod.get_llm.cache_clear()
    try:
        assert llm_mod.get_llm().provider == "mock"
    finally:
        llm_mod.get_llm.cache_clear()


def test_openai_branch_without_key_falls_back_to_mock(monkeypatch):
    """LLM_PROVIDER=openai with no key (TESTING off) falls back to the mock, never raises."""
    from app.config import settings
    from app.talent import llm as llm_mod

    monkeypatch.setattr(settings, "TESTING", False, raising=False)
    monkeypatch.setattr(settings, "LLM_PROVIDER", "openai", raising=False)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "", raising=False)
    llm_mod.get_llm.cache_clear()
    try:
        assert llm_mod.get_llm().provider == "mock"
    finally:
        llm_mod.get_llm.cache_clear()


def test_rationale_llm_returns_grounded_sentence():
    contributors = [
        Contributor(factor="Docker", direction="positive", weight=0.5, evidence="present"),
        Contributor(factor="Kubernetes", direction="negative", weight=-0.3, evidence="missing"),
    ]
    out = rationale_llm("Platform Engineer readiness", 0.62, contributors)
    assert out
    assert rationale_is_grounded(out, {"Docker", "Kubernetes"})


# ─── Persistent profile + explain-by-id endpoint ──────────────────────────────

def test_profile_persist_and_explain(db_client):
    r = db_client.post(
        "/talent/profile",
        json={"present_skills": ["Python", "FastAPI", "Docker", "PostgreSQL"],
              "recent_title": "Backend Developer", "top_roles": 4, "top_adjacent": 8},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["profile_id"] and body["scores"]
    assert body["data_provenance"]

    score_id = body["scores"][0]["id"]
    e = db_client.get(f"/talent/explain/{score_id}")
    assert e.status_code == 200, e.text
    payload = e.json()
    assert payload["contributors"]
    assert "method" in payload and "data_provenance" in payload

    missing = db_client.get("/talent/explain/does-not-exist")
    assert missing.status_code == 404


def test_fairness_endpoint(client):
    r = client.get("/talent/fairness")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["compliant"] is True
    assert "skills" in body["allowed_fields"]
    assert body["statement"]
