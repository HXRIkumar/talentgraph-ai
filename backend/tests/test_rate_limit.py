"""Login and upload are rate limited, and the limiter degrades instead of dying.

The limiter is disabled under TESTING so the rest of the suite stays
order-independent (a shared counter would make test N fail because of test N-1).
These tests enable it explicitly and reset its storage around each case.

Limits are read from `settings` rather than hardcoded here, so retuning
RATE_LIMIT_LOGIN / RATE_LIMIT_UPLOAD in config does not break the tests.
"""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.main import app
from app.rate_limit import MEMORY_STORAGE, _storage_uri, limiter

MINIMAL_PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


def _limit_count(limit_string: str) -> int:
    """"5/minute" -> 5."""
    return int(limit_string.split("/")[0])


@pytest.fixture
def limited():
    """Turn the limiter on for one test and leave it off afterwards."""
    limiter.reset()
    limiter.enabled = True
    try:
        yield
    finally:
        limiter.enabled = False
        limiter.reset()


class _NoUserResult:
    def scalar_one_or_none(self):
        return None


class _NoUserSession:
    """Every lookup misses, so login always answers 401 — never 200."""

    async def execute(self, *_args, **_kwargs):
        return _NoUserResult()


# ─── /auth/login ─────────────────────────────────────────────────────────────

def test_login_is_rate_limited_per_ip(limited):
    """Wrong credentials still consume the budget — otherwise the limit would
    protect nothing, since guessing is exactly what produces 401s."""
    async def _db():
        yield _NoUserSession()

    app.dependency_overrides[get_db] = _db
    try:
        client = TestClient(app)
        allowed = _limit_count(settings.RATE_LIMIT_LOGIN)
        body = {"email": "nobody@example.com", "password": "wrong"}

        for attempt in range(allowed):
            r = client.post("/auth/login/json", json=body)
            assert r.status_code == 401, f"attempt {attempt + 1}: {r.text}"

        r = client.post("/auth/login/json", json=body)
        assert r.status_code == 429, r.text
        payload = r.json()
        assert "Rate limit exceeded" in payload["detail"]
        assert payload["request_id"]
    finally:
        app.dependency_overrides.clear()


# ─── /resume/upload ──────────────────────────────────────────────────────────

class _FakeSession:
    def add(self, obj):
        pass

    async def flush(self):
        pass

    async def refresh(self, obj):
        if getattr(obj, "id", None) is None:
            obj.id = uuid.uuid4()


def test_upload_is_rate_limited_per_ip(limited, tmp_path, monkeypatch):
    """UPLOAD_DIR points at tmp so nothing lands in backend/uploads/."""
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    user = type("U", (), {"id": uuid.uuid4(), "is_active": True, "role": "user"})()

    async def _db():
        yield _FakeSession()

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = _db
    try:
        client = TestClient(app)
        allowed = _limit_count(settings.RATE_LIMIT_UPLOAD)
        files = {"file": ("cv.pdf", MINIMAL_PDF, "application/pdf")}

        for attempt in range(allowed):
            r = client.post("/resume/upload", files=files)
            assert r.status_code == 201, f"attempt {attempt + 1}: {r.text}"

        r = client.post("/resume/upload", files=files)
        assert r.status_code == 429, r.text
    finally:
        app.dependency_overrides.clear()


def test_limits_are_counted_per_route(limited):
    """Exhausting login must not lock out upload — slowapi keys per endpoint."""
    async def _db():
        yield _NoUserSession()

    app.dependency_overrides[get_db] = _db
    try:
        client = TestClient(app)
        body = {"email": "nobody@example.com", "password": "wrong"}
        for _ in range(_limit_count(settings.RATE_LIMIT_LOGIN) + 1):
            client.post("/auth/login/json", json=body)

        # A different route, same client: still served (401, not 429 — the
        # upload route needs auth, which we deliberately have not overridden).
        r = client.post(
            "/resume/upload",
            files={"file": ("cv.pdf", MINIMAL_PDF, "application/pdf")},
        )
        assert r.status_code != 429, r.text
    finally:
        app.dependency_overrides.clear()


# ─── Storage selection ───────────────────────────────────────────────────────

def test_storage_is_memory_under_testing():
    """The suite must never talk to a real Redis."""
    assert settings.TESTING
    assert _storage_uri() == MEMORY_STORAGE


def test_storage_falls_back_to_memory_when_redis_is_unreachable(monkeypatch):
    monkeypatch.setattr(settings, "TESTING", False)
    # Port 1 is reserved and never listening; the connect timeout is 1s.
    monkeypatch.setattr(settings, "REDIS_URL", "redis://127.0.0.1:1")
    assert _storage_uri() == MEMORY_STORAGE


def test_storage_uses_redis_when_it_answers(monkeypatch):
    """A reachable Redis wins — counters must be shared across workers."""
    import sys
    import types

    pinged = []

    class _FakeRedis:
        @staticmethod
        def from_url(url, **_kwargs):
            client = types.SimpleNamespace()
            client.ping = lambda: pinged.append(url)
            client.close = lambda: None
            return client

    fake_module = types.ModuleType("redis")
    fake_module.Redis = _FakeRedis
    monkeypatch.setitem(sys.modules, "redis", fake_module)
    monkeypatch.setattr(settings, "TESTING", False)
    monkeypatch.setattr(settings, "REDIS_URL", "redis://redis:6379")

    assert _storage_uri() == "redis://redis:6379"
    assert pinged == ["redis://redis:6379"]


def test_limiter_is_disabled_under_testing():
    """Pins the reason the rest of the suite is order-independent."""
    assert limiter.enabled is False
