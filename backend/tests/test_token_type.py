"""A refresh token must not authenticate a request.

Refresh tokens are signed with the same key and algorithm as access tokens, so
they decode cleanly in `get_current_user`. Before the `type` claim was checked,
a 7-day refresh token worked anywhere a 30-minute access token did.

The 401 paths are exercised over HTTP (rejection happens before any DB query);
the accept path calls the dependency directly with a stub session so the suite
stays DB-free.
"""

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from types import SimpleNamespace

from app.dependencies import get_current_user
from app.main import app
from app.utils.security import create_access_token, create_refresh_token

USER_ID = "00000000-0000-0000-0000-000000000001"

client = TestClient(app, raise_server_exceptions=False)


class _StubResult:
    def __init__(self, user):
        self._user = user

    def scalar_one_or_none(self):
        return self._user


class _StubSession:
    """Stands in for AsyncSession; returns a fixed user for any query."""

    def __init__(self, user):
        self._user = user

    async def execute(self, _stmt):
        return _StubResult(self._user)


@pytest.fixture
def active_user():
    return SimpleNamespace(id=USER_ID, email="demo@talentgraph.ai", role="user", is_active=True)


async def _resolve(token: str, user):
    return await get_current_user(token=token, db=_StubSession(user))


@pytest.mark.asyncio
async def test_access_token_authenticates(active_user):
    token = create_access_token(data={"sub": USER_ID})
    assert await _resolve(token, active_user) is active_user


@pytest.mark.asyncio
async def test_refresh_token_is_rejected(active_user):
    with pytest.raises(HTTPException) as exc:
        await _resolve(create_refresh_token(USER_ID), active_user)
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_token_without_type_claim_is_rejected(active_user):
    """Tokens minted before the `type` claim existed no longer authenticate."""
    from datetime import datetime, timedelta

    from jose import jwt

    from app.utils.security import ALGORITHM, SECRET_KEY

    legacy = jwt.encode(
        {"sub": USER_ID, "exp": datetime.utcnow() + timedelta(minutes=30)},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    with pytest.raises(HTTPException) as exc:
        await _resolve(legacy, active_user)
    assert exc.value.status_code == 401


def test_refresh_token_gets_401_over_http():
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {create_refresh_token(USER_ID)}"})
    assert r.status_code == 401


def test_malformed_token_gets_401_over_http():
    r = client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert r.status_code == 401


def test_missing_token_gets_401_over_http():
    assert client.get("/auth/me").status_code == 401
