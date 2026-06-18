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


@pytest.fixture
def db_client(fake_user, tmp_path):
    """Authenticated TestClient backed by a real (SQLite) DB for the persistent
    talent endpoints. Creates ONLY the new talent/workforce tables (the legacy
    ARRAY-based tables aren't SQLite-portable, and we don't need them here)."""
    import asyncio

    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
    from sqlalchemy.pool import NullPool

    from app.database import Base, get_db
    from app.models.talent import Skill, SkillEdge, TalentProfile, TalentScore
    from app.models.workforce import WorkforceBatch

    url = f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
    engine = create_async_engine(url, poolclass=NullPool)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    tables = [t.__table__ for t in (TalentProfile, TalentScore, Skill, SkillEdge, WorkforceBatch)]

    async def _setup():
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: Base.metadata.create_all(c, tables=tables))

    asyncio.run(_setup())

    async def _get_db():
        async with Session() as s:
            try:
                yield s
                await s.commit()
            except Exception:
                await s.rollback()
                raise

    app.dependency_overrides[get_current_user] = lambda: fake_user
    app.dependency_overrides[get_db] = _get_db
    c = TestClient(app)
    try:
        yield c
    finally:
        app.dependency_overrides.clear()
        asyncio.run(engine.dispose())
