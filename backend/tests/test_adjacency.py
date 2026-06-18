"""Phase 2 acceptance — Adjacent Skill Intelligence with explainability.

For a backend-ish skill set, adjacency should surface infra/cloud skills the
person doesn't have, and EVERY result must carry a non-empty explainability
decomposition that names the held skills making it adjacent.
"""

import pytest

from app.talent import store
from app.talent.adjacency import adjacent_skills

pytestmark = pytest.mark.skipif(
    not store.GRAPH_JSON.exists(),
    reason="skill_graph.json not built yet — run scripts/build_skill_graph.py",
)

PRESENT = ["Python", "FastAPI", "MySQL", "Docker"]


def test_returns_adjacent_skills_not_already_held():
    out = adjacent_skills(PRESENT, top_n=20)
    assert out, "expected some adjacent skills"
    held = set(PRESENT)
    assert all(a.skill not in held for a in out), "must not recommend held skills"


def test_surfaces_infra_cloud_neighbours_of_docker():
    names = {a.skill for a in adjacent_skills(PRESENT, top_n=25)}
    infra_cloud = {
        "Kubernetes", "Containerization", "Helm", "Docker Compose", "Terraform",
        "AWS", "Ansible", "CI/CD", "Jenkins", "AWS ECS", "AWS EKS", "Podman",
    }
    assert names & infra_cloud, f"expected infra/cloud adjacency, got {names}"


def test_every_result_has_grounded_contributors():
    out = adjacent_skills(PRESENT, top_n=20)
    for a in out:
        assert a.explainability.contributors, f"{a.skill} has no contributors"
        # contributors must be held skills (grounded), not invented
        assert all(c.factor in set(PRESENT) for c in a.explainability.contributors), \
            f"{a.skill} contributor not in held skills"
        assert 0.0 <= a.learn_probability <= 1.0
        assert "weighted" in a.explainability.method.lower()


def test_results_sorted_by_learn_probability():
    out = adjacent_skills(PRESENT, top_n=20)
    probs = [a.learn_probability for a in out]
    assert probs == sorted(probs, reverse=True)


def test_some_recommendation_references_docker_or_python():
    out = adjacent_skills(PRESENT, top_n=25)
    factors = {c.factor for a in out for c in a.explainability.contributors}
    assert {"Docker", "Python"} & factors
