"""Phase 1 acceptance — the skill graph has sensible, interpretable neighbours.

These assert on the *committed* skill_graph.json (real MiniLM cosine neighbours),
so they run without torch. Build with `python scripts/build_skill_graph.py`.
"""

import pytest

from app.talent import store

pytestmark = pytest.mark.skipif(
    not store.GRAPH_JSON.exists(),
    reason="skill_graph.json not built yet — run scripts/build_skill_graph.py",
)


def _neighbor_names(skill: str) -> set[str]:
    return {n for n, _ in store.neighbors(skill)}


def test_graph_is_populated():
    skills = store.get_skills()
    assert len(skills) >= 600, "ontology should have >=600 skills"
    g = store._graph_doc()
    assert len(g["edges"]) > 200, "graph should have a meaningful number of edges"
    # every skill should have a neighbour list (possibly empty for outliers)
    assert set(g["neighbors"].keys()) == {s["name"] for s in skills}


def test_docker_clusters_with_container_ecosystem():
    nbrs = _neighbor_names("Docker")
    container_world = {
        "Kubernetes", "Containerization", "Docker Compose", "Helm",
        "Podman", "AWS ECS", "AWS EKS", "containerd",
    }
    assert nbrs & container_world, f"Docker neighbours look wrong: {nbrs}"


def test_similarities_are_sorted_and_bounded():
    for name in ("Docker", "Python", "React"):
        sims = [s for _, s in store.neighbors(name)]
        assert sims == sorted(sims, reverse=True), f"{name} neighbours not sorted"
        assert all(0.0 <= s <= 1.0001 for s in sims), f"{name} sims out of range"


def test_data_science_skills_cluster():
    # at least one of these ML/data anchors should pull in a related skill
    pandas_nbrs = _neighbor_names("Pandas")
    related = {"NumPy", "scikit-learn", "Data Analysis", "Matplotlib",
               "Python", "Data Wrangling", "Jupyter"}
    assert pandas_nbrs & related, f"Pandas neighbours look wrong: {pandas_nbrs}"


def test_every_neighbor_is_a_real_skill():
    names = {s["name"] for s in store.get_skills()}
    for src, nbrs in store._graph_doc()["neighbors"].items():
        for n, _ in nbrs:
            assert n in names, f"neighbour {n} of {src} not in ontology"
