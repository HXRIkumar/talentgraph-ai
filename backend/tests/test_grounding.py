"""Adversarial grounding harness (v2 §3) — the honesty contract, enforced.

Runs the REAL analyze pipeline on the four fixtures that broke v1 and asserts
nothing is fabricated: blank / non-résumé -> insufficient_content with zero
skills and zero scores; real résumés -> only skills provably in the text.
"""

import asyncio
from pathlib import Path

import pytest

from app.talent import store
from app.talent.grounding import STATUS_INSUFFICIENT, STATUS_OK, assess_content, clean_skills
from tests.qa_fixtures import make_fixtures

pytestmark = pytest.mark.skipif(
    not (store.GRAPH_JSON.exists() and store.ROLES_JSON.exists()),
    reason="ontology artifacts not built yet",
)


def _analyze(path: Path) -> dict:
    from app.agents.graph import run_graph
    return asyncio.run(run_graph(file_path=str(path)))


@pytest.fixture(scope="module")
def fixtures(tmp_path_factory):
    return make_fixtures(tmp_path_factory.mktemp("qa"))


# ─── The critical cases: NO fabrication ──────────────────────────────────────

def test_blank_pdf_is_insufficient_with_zero_everything(fixtures):
    s = _analyze(fixtures["blank"])
    assert s["content_status"] == STATUS_INSUFFICIENT
    assert s["present_skills"] == []
    assert s["resume_score"] == 0 and s["ats_score"] == 0
    assert s["adjacency"] == []
    assert s["trajectory"]["next_roles"] == []
    assert not s["trajectory"]["current_role"]


def test_non_resume_does_not_fabricate_skills(fixtures):
    s = _analyze(fixtures["not_a_resume"])
    assert s["content_status"] == STATUS_INSUFFICIENT
    # the recipe's "Plan C / go / Section R" must NOT become skills
    assert s["present_skills"] == []
    assert s["resume_score"] == 0 and s["ats_score"] == 0
    assert s["trajectory"]["next_roles"] == []


def test_keyword_stuffing_is_not_a_resume(fixtures):
    """The oldest ATS trick: a wall of technology names and nothing else.

    A naive matcher finds fifty "skills" in this document. There is no person in
    it — no sections, no dates, no employer, no contact details — so there is
    nothing to be honest *about*, and a graceful guess would be the exact failure
    this project exists to refuse. Zero skills, zero scores, no trajectory.
    """
    s = _analyze(fixtures["keyword_stuffed"])
    assert s["content_status"] == STATUS_INSUFFICIENT
    assert s["present_skills"] == []
    assert s["resume_score"] == 0 and s["ats_score"] == 0
    assert s["adjacency"] == []
    assert s["trajectory"]["next_roles"] == []
    # It is not rejected for being short — it is rejected for having no structure.
    assert len(s["raw_text"].split()) > 100


# ─── Real résumés: honest, provably-derived output ───────────────────────────

def test_sparse_resume_yields_real_skills(fixtures):
    s = _analyze(fixtures["sparse_resume"])
    assert s["content_status"] == STATUS_OK
    assert set(s["present_skills"]) == {"Python", "SQL"}
    assert s["ats_score"] > 0
    assert s["trajectory"]["current_role"]


def test_strong_resume_skills_are_grounded(fixtures):
    s = _analyze(fixtures["strong_resume"])
    assert s["content_status"] == STATUS_OK
    present = set(s["present_skills"])
    # real, present skills
    assert {"Python", "FastAPI", "Docker", "Kubernetes", "AWS"} <= present
    # the "Apache" false positive must be cleaned to "Apache Kafka"
    assert "Apache" not in present
    assert "Apache Kafka" in present
    # every present skill must actually appear in the résumé text
    raw_lower = s["raw_text"].lower()
    for skill in present:
        assert skill.lower() in raw_lower, f"{skill} not in résumé text"


def test_repetition_buys_nothing(fixtures):
    """A real résumé that says "Python" forty times must not out-score the
    otherwise-identical one that says it once.

    This is the stuffing attack the content gate cannot catch, because the
    document genuinely is a résumé. The defence has to be that frequency is not
    an input to the score and that the skill list is a set.
    """
    stuffed = _analyze(fixtures["stuffed_resume"])
    sparse = _analyze(fixtures["sparse_resume"])

    assert stuffed["content_status"] == STATUS_OK
    # Reported once, not forty times.
    assert stuffed["present_skills"] == sorted(set(stuffed["present_skills"]))
    assert set(stuffed["present_skills"]) == {"Python", "SQL"}
    # And it wins nothing for the repetition.
    assert stuffed["resume_score"] <= sparse["resume_score"]
    assert stuffed["ats_score"] <= sparse["ats_score"]


def test_the_same_resume_analyses_the_same_way_twice(fixtures):
    """No randomness anywhere in the scoring path.

    The v1 UI generated skill proficiency with `65 + Math.random() * 30`. This
    asserts the other end: two runs over the same bytes agree exactly, so any
    number a user sees is a property of their résumé and not of when they
    clicked.
    """
    first = _analyze(fixtures["strong_resume"])
    second = _analyze(fixtures["strong_resume"])

    assert first["present_skills"] == second["present_skills"]
    assert first["resume_score"] == second["resume_score"]
    assert first["ats_score"] == second["ats_score"]
    assert first["adjacency"] == second["adjacency"]
    assert first["trajectory"]["next_roles"] == second["trajectory"]["next_roles"]


# ─── Unit-level guards ────────────────────────────────────────────────────────

def test_assess_content_classifies():
    assert assess_content("")["status"] == STATUS_INSUFFICIENT
    assert assess_content("just a few words here")["status"] == STATUS_INSUFFICIENT
    resume = (
        "John Doe\nEXPERIENCE\nSoftware Engineer at Acme from 2020 to 2023, building "
        "web services.\nSKILLS\nPython, SQL, Docker\nEDUCATION\nBS Computer Science, State University"
    )
    assert assess_content(resume)["status"] == STATUS_OK


def test_clean_skills_drops_ambiguous_only_and_apache():
    assert clean_skills({"C", "Go", "R"}) == []          # ambiguous-only -> dropped
    assert clean_skills({"Python", "C"}) == ["C", "Python"]  # corroborated -> kept
    assert clean_skills({"Apache", "Apache Kafka"}) == ["Apache Kafka"]


def test_blank_pdf_is_success_not_500(fixtures):
    """A blank/unreadable PDF must produce an honest empty result (HTTP 200),
    NOT a pipeline failure (which the router turns into a 500)."""
    import uuid

    from app.agents.pipeline import AgentPipeline

    res = asyncio.run(AgentPipeline().run(
        file_path=str(fixtures["blank"]), job_description=None, resume_id=uuid.uuid4()))
    assert res.success is True                # not a failure -> router returns 200
    assert res.present_skills == []
    assert res.resume_score == 0 and res.ats_score == 0
    assert res.career_predictions.get("content_status") == "insufficient_content"


def test_empty_skillset_never_fabricates_trajectory():
    from app.talent.adjacency import adjacent_skills
    from app.talent.trajectory import next_roles
    assert adjacent_skills([]) == []
    t = next_roles([])
    assert t.current_role == "" and t.next_roles == []
