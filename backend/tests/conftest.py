"""Shared pytest fixtures.

The new talent/workforce endpoints are stateless over the posted payload, so we
test them with a sync TestClient and an auth override — no Postgres needed.
(The app's lifespan, which touches the DB, only runs when TestClient is used as
a context manager; we deliberately don't, so importing the app stays DB-free.)
"""

import os
from types import SimpleNamespace

os.environ.setdefault("TESTING", "1")
os.environ.setdefault("GEMINI_API_KEY", "")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.dependencies import get_current_user  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def fake_user():
    return SimpleNamespace(
        id="00000000-0000-0000-0000-000000000001",
        email="demo@talentgraph.ai",
        full_name="Demo User",
        role="user",
        is_active=True,
    )


@pytest.fixture
def client(fake_user):
    """Authenticated sync TestClient with the auth dependency overridden."""
    app.dependency_overrides[get_current_user] = lambda: fake_user
    with_client = TestClient(app)
    try:
        yield with_client
    finally:
        app.dependency_overrides.pop(get_current_user, None)
