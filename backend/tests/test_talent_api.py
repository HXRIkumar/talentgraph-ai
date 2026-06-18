"""Endpoint tests for the talent-intelligence router (Phase 2 + 3).

Stateless over the posted skills; run against a sync TestClient with auth
overridden (see conftest). No Postgres required.
"""

import pytest

from app.talent import store

pytestmark = pytest.mark.skipif(
    not (store.GRAPH_JSON.exists() and store.ROLES_JSON.exists()),
    reason="ontology artifacts not built yet",
)

PRESENT = ["Python", "FastAPI", "PostgreSQL", "Docker", "Git", "REST"]


def test_adjacency_endpoint(client):
    r = client.post("/talent/adjacency", json={"present_skills": PRESENT, "top_n": 10})
    assert r.status_code == 200, r.text
    data = r.json()
    assert isinstance(data, list) and data
    for item in data:
        assert item["explainability"]["contributors"], "every score needs contributors"
        assert "data_provenance" in item["explainability"]


def test_trajectory_endpoint(client):
    r = client.post(
        "/talent/trajectory",
        json={"present_skills": PRESENT, "recent_title": "Backend Developer", "top_n": 5},
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["current_role"]
    assert data["next_roles"]
    assert data["current_readiness"]["explainability"]["contributors"]


def test_skill_graph_endpoint(client):
    r = client.post("/talent/skill-graph", json={"present_skills": PRESENT, "top_n": 12})
    assert r.status_code == 200, r.text
    data = r.json()
    statuses = {n["status"] for n in data["nodes"]}
    assert "present" in statuses and "adjacent" in statuses
    assert data["edges"], "expected at least some edges between nodes"
    assert data["provenance"]


def test_adjacency_requires_auth():
    # a client WITHOUT the auth override must be rejected
    from fastapi.testclient import TestClient
    from app.main import app

    raw = TestClient(app)
    r = raw.post("/talent/adjacency", json={"present_skills": PRESENT})
    assert r.status_code == 401
