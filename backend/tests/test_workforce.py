"""Phase 6 acceptance — Workforce Intelligence batch aggregation.

Counts must add up and every "ready" candidate must link back to a person with
the evidence (their missing core skills). Tested via the pure aggregate function,
the synthetic demo endpoint, and a real multipart PDF upload.
"""

import pytest

from app.services import workforce_service as wf
from app.talent import store

pytestmark = pytest.mark.skipif(
    not (store.GRAPH_JSON.exists() and store.ROLES_JSON.exists()),
    reason="ontology artifacts not built yet",
)


# ─── Pure aggregation ─────────────────────────────────────────────────────────

def test_aggregate_counts_and_evidence():
    profiles = wf.build_profiles_from_skillsets(wf.load_sample_profiles())
    agg = wf.aggregate(profiles)
    assert agg["headcount"] == len(profiles)
    # mobility counts must equal the candidate list length, and each candidate
    # must carry evidence (the missing core skills that justify the gap)
    for role, info in agg["mobility_candidates"].items():
        assert info["ready_count"] == len(info["candidates"])
        for c in info["candidates"]:
            assert "name" in c and "readiness" in c
            assert "missing_core" in c and "present_core" in c
    # role_potential mirrors ready_count
    for role, count in agg["role_potential"].items():
        assert count == agg["mobility_candidates"][role]["ready_count"]
    # skill distribution sums to total skill occurrences across people
    total_occurrences = sum(len(p["skills"]) for p in profiles)
    assert sum(agg["skill_distribution"].values()) == total_occurrences


def test_promotion_ready_ships_the_threshold_it_used():
    """The UI labels this count "readiness >= N%". N has to come from the same
    place the count does, or the label is true only until someone retunes
    PROMOTION_THRESHOLD."""
    profiles = wf.build_profiles_from_skillsets(wf.load_sample_profiles())
    agg = wf.aggregate(profiles)
    ready = agg["promotion_ready"]

    assert ready["threshold_pct"] == round(wf.PROMOTION_THRESHOLD * 100)
    assert ready["count"] == len(ready["people"])
    for person in ready["people"]:
        assert person["readiness"] * 100 >= ready["threshold_pct"]


def test_target_role_focuses_mobility():
    profiles = wf.build_profiles_from_skillsets(wf.load_sample_profiles())
    agg = wf.aggregate(profiles, target_roles=["DevOps Engineer"])
    assert agg["target_roles"] == ["DevOps Engineer"]
    assert "DevOps Engineer" in agg["mobility_candidates"]


# ─── Endpoints ────────────────────────────────────────────────────────────────

def test_demo_batch_and_fetch(db_client):
    r = db_client.post("/workforce/demo", json={"name": "demo"})
    assert r.status_code == 200, r.text
    body = r.json()
    bid, agg = body["id"], body["aggregate"]
    assert agg["headcount"] == 20
    assert agg["top_present_skills"]
    assert agg["mobility_candidates"]

    got = db_client.get(f"/workforce/batch/{bid}")
    assert got.status_code == 200
    assert got.json()["aggregate"]["headcount"] == 20

    assert db_client.get("/workforce/batch/nope").status_code == 404


def test_upload_real_pdfs(db_client, tmp_path):
    from fpdf import FPDF

    def make_pdf(name, skills):
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Helvetica", size=11)
        for line in [name, "SKILLS", ", ".join(skills)]:
            pdf.multi_cell(w=pdf.epw, h=6, text=line)
        path = tmp_path / f"{name}.pdf"
        pdf.output(str(path))
        return path

    p1 = make_pdf("Alpha", ["Python", "FastAPI", "Docker", "PostgreSQL", "Git"])
    p2 = make_pdf("Beta", ["JavaScript", "React", "TypeScript", "Node.js"])

    with open(p1, "rb") as f1, open(p2, "rb") as f2:
        r = db_client.post(
            "/workforce/batch",
            files=[("files", ("Alpha.pdf", f1, "application/pdf")),
                   ("files", ("Beta.pdf", f2, "application/pdf"))],
            data={"name": "uploaded"},
        )
    assert r.status_code == 200, r.text
    agg = r.json()["aggregate"]
    assert agg["headcount"] == 2
    assert agg["top_present_skills"]
