"""End-to-end tests through the real HTTP stack against a real database.

The rest of the suite runs DB-free with `get_current_user` overridden, so until
now nothing covered a *successful* login, the upload happy path, `/analysis/run`
or admin analytics — the four flows a user actually performs. These tests
override nothing but `get_db`: tokens are minted by the real login endpoint and
presented in a real Authorization header, and every row is really written.

Which database:
    TEST_DATABASE_URL unset  -> SQLite file in a tmp dir (local default)
    TEST_DATABASE_URL set    -> that URL (CI points it at a postgres:15 service)

SQLite is an approximation, deliberately a thin one — `analysis_results` carries
its Postgres `text[]` columns as JSON there (see models/analysis.py) and
`to_char` is registered as a Python function below. Both gaps are exactly why
the CI job runs this same file against real Postgres.
"""

import asyncio
import os
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models.user import User, UserRole
from app.schemas.analysis import AnalysisResponse
from tests.qa_fixtures import make_fixtures

# `app.main` imports every model, so Base.metadata already holds the whole
# schema by the time these fixtures call create_all. (Importing `app.models`
# here would rebind the name `app` from the FastAPI instance to the package.)

# The login used by every account these tests create. Long enough for the
# 8-character minimum in UserCreate; it never leaves this file.
FIXTURE_LOGIN = "Integration123!"


def _sqlite_to_char(value, fmt):
    """Stand-in for Postgres `to_char(timestamp, 'YYYY-MM')`.

    AdminService groups analyses by month with `func.to_char`, which SQLite does
    not have. SQLite stores the timestamp as an ISO string, so the first seven
    characters are already 'YYYY-MM'. Only the one format the service uses is
    supported — anything else should fail loudly rather than quietly return
    something plausible.
    """
    if value is None:
        return None
    if fmt != "YYYY-MM":
        raise ValueError(f"sqlite to_char shim only implements 'YYYY-MM', got {fmt!r}")
    return str(value)[:7]


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    """Engine + schema. NullPool because the fixture's event loop is not the
    TestClient's, so no connection may be reused across loops."""
    url = os.getenv("TEST_DATABASE_URL") or (
        f"sqlite+aiosqlite:///{tmp_path_factory.mktemp('itdb') / 'integration.db'}"
    )
    eng = create_async_engine(url, poolclass=NullPool)

    if eng.dialect.name == "sqlite":
        @event.listens_for(eng.sync_engine, "connect")
        def _register_to_char(dbapi_connection, _record):
            dbapi_connection.create_function("to_char", 2, _sqlite_to_char)

    async def _create():
        async with eng.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_create())
    yield eng
    asyncio.run(eng.dispose())


@pytest.fixture
def client(engine, tmp_path, monkeypatch):
    """A TestClient wired to the test database. Auth is NOT overridden."""
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path / "uploads"))
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    Session = async_sessionmaker(engine, expire_on_commit=False)

    async def _get_db():
        async with Session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = _get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def pdfs(tmp_path_factory):
    return make_fixtures(tmp_path_factory.mktemp("pdfs"))


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _register(client, email: str) -> dict:
    r = client.post(
        "/auth/register",
        json={"email": email, "password": FIXTURE_LOGIN, "full_name": "Integration User"},
    )
    assert r.status_code == 201, r.text
    return r.json()


def _login(client, email: str) -> str:
    r = client.post("/auth/login/json", json={"email": email, "password": FIXTURE_LOGIN})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}@example.com"


def _upload(client, token: str, path, filename="resume.pdf"):
    return client.post(
        "/resume/upload",
        headers=_auth(token),
        files={"file": (filename, path.read_bytes(), "application/pdf")},
    )


# ─── Auth: register → login → authenticated request ──────────────────────────

def test_register_then_login_then_me(client):
    email = _unique_email("login")
    _register(client, email)

    r = client.post("/auth/login/json", json={"email": email, "password": FIXTURE_LOGIN})
    assert r.status_code == 200, r.text
    tokens = r.json()
    assert tokens["token_type"] == "bearer"
    assert tokens["access_token"] and tokens["refresh_token"]
    assert tokens["access_token"] != tokens["refresh_token"]

    me = client.get("/auth/me", headers=_auth(tokens["access_token"]))
    assert me.status_code == 200, me.text
    assert me.json()["email"] == email
    assert me.json()["is_active"] is True


def test_login_with_the_wrong_password_is_401(client):
    email = _unique_email("wrongpw")
    _register(client, email)
    r = client.post("/auth/login/json", json={"email": email, "password": "not-it-at-all"})
    assert r.status_code == 401, r.text


def test_duplicate_registration_is_409(client):
    email = _unique_email("dupe")
    _register(client, email)
    r = client.post(
        "/auth/register",
        json={"email": email, "password": FIXTURE_LOGIN, "full_name": "Someone Else"},
    )
    assert r.status_code == 409, r.text


def test_refresh_token_does_not_authenticate_over_http(client):
    """The type-claim check from task 3, end to end against a real user row."""
    email = _unique_email("refresh")
    tokens = _register(client, email)
    r = client.get("/auth/me", headers=_auth(tokens["refresh_token"]))
    assert r.status_code == 401, r.text


# ─── Upload happy path ───────────────────────────────────────────────────────

def test_upload_persists_a_row_and_a_file(client, pdfs):
    tokens = _register(client, _unique_email("upload"))
    token = tokens["access_token"]

    r = _upload(client, token, pdfs["strong_resume"], "my-cv.pdf")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["original_filename"] == "my-cv.pdf"
    assert body["file_size_bytes"] == pdfs["strong_resume"].stat().st_size

    listed = client.get("/resume/", headers=_auth(token))
    assert listed.status_code == 200, listed.text
    ids = [row["id"] for row in listed.json()]
    assert body["id"] in ids

    fetched = client.get(f"/resume/{body['id']}", headers=_auth(token))
    assert fetched.status_code == 200, fetched.text
    assert os.path.exists(fetched.json()["file_path"])


def test_another_user_cannot_read_my_resume(client, pdfs):
    owner = _register(client, _unique_email("owner"))["access_token"]
    resume_id = _upload(client, owner, pdfs["sparse_resume"]).json()["id"]

    intruder = _register(client, _unique_email("intruder"))["access_token"]
    r = client.get(f"/resume/{resume_id}", headers=_auth(intruder))
    assert r.status_code in (403, 404), r.text

    assert client.get("/resume/", headers=_auth(intruder)).json() == []


# ─── /analysis/run ───────────────────────────────────────────────────────────

def test_analysis_run_persists_grounded_results(client, pdfs):
    """The whole pipeline, over HTTP, into the database, and back out.

    Every asserted number has to come from the résumé: the skills must appear in
    it, and the five component columns must equal the ATS component scores that
    travel in the same payload (task 7 — they used to all be persisted as 0).
    """
    token = _register(client, _unique_email("analysis"))["access_token"]
    resume_id = _upload(client, token, pdfs["strong_resume"]).json()["id"]

    r = client.post("/analysis/run", headers=_auth(token), json={"resume_id": resume_id})
    # 200, not 202: the pipeline runs inline and the body is the finished record.
    assert r.status_code == 200, r.text
    analysis = r.json()

    assert analysis["resume_id"] == resume_id
    assert analysis["resume_score"] > 0 and analysis["ats_score"] > 0
    assert {"Python", "FastAPI", "Docker"} <= set(analysis["present_skills"])

    components = (analysis["career_predictions"] or {}).get("component_scores") or {}
    assert components, "the ATS component scores should be in the payload"
    for name in ("objectives", "skills", "projects", "formatting", "experience"):
        assert analysis[f"{name}_score"] == int(components[name]), name
    assert any(analysis[f"{n}_score"] > 0 for n in ("skills", "experience"))

    stored = client.get(f"/analysis/result/{analysis['id']}", headers=_auth(token))
    assert stored.status_code == 200, stored.text
    assert stored.json()["present_skills"] == analysis["present_skills"]

    mine = client.get("/analysis/my", headers=_auth(token))
    assert mine.status_code == 200, mine.text
    assert analysis["id"] in [row["id"] for row in mine.json()]


def test_analysis_run_on_a_non_resume_invents_nothing(client, pdfs):
    """A recipe, uploaded as a résumé, must produce zeros — not a polite guess."""
    token = _register(client, _unique_email("nonresume"))["access_token"]
    resume_id = _upload(client, token, pdfs["not_a_resume"]).json()["id"]

    r = client.post("/analysis/run", headers=_auth(token), json={"resume_id": resume_id})
    assert r.status_code == 200, r.text
    analysis = r.json()
    assert analysis["present_skills"] == []
    assert analysis["resume_score"] == 0 and analysis["ats_score"] == 0


def test_a_non_resume_serves_zero_for_every_score_it_has(client, pdfs):
    """The test above names two of the eight numeric fields on the response.

    The other six were never asserted, and a ninth added tomorrow would not be
    either — so this reads the field list off the schema instead of repeating
    it. Every measurement-named number the response can carry has to be zero
    for a document that is not a résumé, whether or not anyone remembered to
    write it down here.

    R7 is the static half of this: it proves no field *declares* a non-zero
    default. This proves the served body agrees, which is the part a default
    would hide — an unset field and a field set to its default serialise
    identically.
    """
    # `ai_confidence` is the one numeric field that is not a claim about the
    # résumé: it is the share of pipeline agents that completed without
    # raising, so a non-résumé legitimately scores 1.0 — every agent ran and
    # honestly found nothing. It is excluded by name and with a reason rather
    # than by a rule, so that adding a field cannot quietly widen the exception.
    NOT_ABOUT_THE_RESUME = {"ai_confidence"}
    scored = [
        name for name, f in AnalysisResponse.model_fields.items()
        if f.annotation in (int, float) and name not in NOT_ABOUT_THE_RESUME
    ]
    assert len(scored) >= 7, f"expected the score fields, found {scored}"

    token = _register(client, _unique_email("nonresume-all"))["access_token"]
    resume_id = _upload(client, token, pdfs["not_a_resume"]).json()["id"]

    r = client.post("/analysis/run", headers=_auth(token), json={"resume_id": resume_id})
    assert r.status_code == 200, r.text
    analysis = r.json()

    served = {name: analysis[name] for name in scored}
    assert served == dict.fromkeys(scored, 0), served

    # And the excluded one must still be what its exclusion claims it is: a
    # completed run over a document with nothing in it.
    assert analysis["ai_confidence"] == 1.0
    assert analysis["present_skills"] == []


def test_analysis_run_on_someone_elses_resume_is_refused(client, pdfs):
    owner = _register(client, _unique_email("a-owner"))["access_token"]
    resume_id = _upload(client, owner, pdfs["sparse_resume"]).json()["id"]

    intruder = _register(client, _unique_email("a-intruder"))["access_token"]
    r = client.post("/analysis/run", headers=_auth(intruder), json={"resume_id": resume_id})
    assert r.status_code in (403, 404), r.text


# ─── Admin analytics ─────────────────────────────────────────────────────────

def _promote_to_admin(engine, email: str) -> None:
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async def _run():
        async with Session() as session:
            await session.execute(
                update(User).where(User.email == email).values(role=UserRole.ADMIN)
            )
            await session.commit()

    asyncio.run(_run())


def _count_converted_users(engine) -> int:
    """Distinct users owning at least one analysed résumé."""
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async def _run():
        from app.models.analysis import AnalysisResult
        from app.models.resume import Resume
        from sqlalchemy import distinct, func

        async with Session() as session:
            return (await session.execute(
                select(func.count(distinct(Resume.user_id)))
                .select_from(AnalysisResult)
                .join(Resume, Resume.id == AnalysisResult.resume_id)
            )).scalar() or 0

    return asyncio.run(_run())


def _count_users(engine) -> int:
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async def _run():
        async with Session() as session:
            return len((await session.execute(select(User))).scalars().all())

    return asyncio.run(_run())


def test_admin_analytics_counts_real_rows(client, engine, pdfs):
    email = _unique_email("admin")
    _register(client, email)
    _promote_to_admin(engine, email)
    token = _login(client, email)

    r = client.get("/admin/analytics", headers=_auth(token))
    assert r.status_code == 200, r.text
    data = r.json()

    assert data["total_users"] == _count_users(engine)
    assert sum(data["score_distribution"].values()) == data["total_applications"]
    assert isinstance(data["applications_over_time"], list)
    for bucket in data["applications_over_time"]:
        assert len(bucket["month"]) == 7 and bucket["month"][4] == "-"

    users = client.get("/admin/users", headers=_auth(token))
    assert users.status_code == 200, users.text
    assert email in [u["email"] for u in users.json()]


def test_admin_endpoints_are_closed_to_normal_users(client):
    token = _register(client, _unique_email("normal"))["access_token"]
    assert client.get("/admin/analytics", headers=_auth(token)).status_code == 403
    assert client.get("/admin/users", headers=_auth(token)).status_code == 403
    assert client.get("/admin/analytics").status_code == 401


def test_conversion_rate_is_counted_not_invented(client, engine, pdfs):
    """It used to be the literal 30.0, with `# placeholder — expand later`
    beside it. It is now the share of users who have completed an analysis, and
    the number has to move when that share does."""
    email = _unique_email("conversion")
    _register(client, email)
    _promote_to_admin(engine, email)
    token = _login(client, email)

    before = client.get("/admin/analytics", headers=_auth(token)).json()
    assert before["conversion_rate"] != 30.0 or before["total_users"] == 0
    assert "at least one completed analysis" in before["conversion_rate_basis"]

    # One more user, who uploads and analyses: converted count +1.
    fresh = _register(client, _unique_email("converts"))["access_token"]
    resume_id = _upload(client, fresh, pdfs["sparse_resume"]).json()["id"]
    client.post("/analysis/run", headers=_auth(fresh), json={"resume_id": resume_id})

    after = client.get("/admin/analytics", headers=_auth(token)).json()
    assert after["conversion_rate"] > before["conversion_rate"], (before, after)
    assert 0.0 <= after["conversion_rate"] <= 100.0

    # And it is the real ratio, not a coincidence.
    converted = _count_converted_users(engine)
    expected = round(converted / after["total_users"] * 100, 1)
    assert after["conversion_rate"] == expected


def test_operator_metrics_reports_the_mocked_llm(client, engine):
    """Under TESTING the LLM is mocked, so the cost estimate must be exactly 0 —
    an operator console that reported spend here would be inventing it."""
    email = _unique_email("operator")
    _register(client, email)
    _promote_to_admin(engine, email)
    token = _login(client, email)

    r = client.get("/admin/operator-metrics", headers=_auth(token))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["cost"]["est_per_analysis_usd"] == 0.0
    assert body["cost"]["est_total_usd"] == 0.0
    assert "mocked" in body["llm"]["mode"]
    # The number is flagged as an estimate and says what it assumes.
    assert body["cost"]["is_estimate"] is True
    assert "no calls are made" in body["cost"]["basis"]


def _persisted_pipeline_ms(engine) -> list:
    """Every analysis row's stored wall-clock duration, with its agent log."""
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async def _run():
        from app.models.analysis import AnalysisResult

        async with Session() as session:
            return list((await session.execute(
                select(AnalysisResult.pipeline_ms, AnalysisResult.agent_pipeline_log)
                .order_by(AnalysisResult.created_at)
            )).all())

    return asyncio.run(_run())


def test_pipeline_duration_is_measured_not_reconstructed(client, engine, pdfs):
    """`avg_pipeline_ms` used to be the sum of the per-agent `execution_ms`
    divided by the number of runs, rendered as "avg N ms/analysis".

    That is not a duration. Only five of the ten graph nodes record a time at
    all — `skill_intelligence_agent`, `career_trajectory_agent`,
    `transparency_agent`, `learning_agent` and `aggregator` build their log
    entries by hand and carry none — and the career/transparency branches run
    concurrently, so the sum is neither the wall clock nor the total agent work.
    Measured on a real run it read 68 ms against an actual 91.4.

    The pipeline had the honest number the whole time: `AgentPipeline.run`
    brackets the run with perf_counter. It was logged and discarded. Now it is
    persisted, and this pins that the console reports *that* and not a sum.
    """
    email = _unique_email("duration")
    _register(client, email)
    _promote_to_admin(engine, email)
    token = _login(client, email)

    resume_id = _upload(client, token, pdfs["strong_resume"]).json()["id"]
    run = client.post(
        "/analysis/run", headers=_auth(token), json={"resume_id": resume_id}
    )
    assert run.status_code == 200, run.text

    rows = _persisted_pipeline_ms(engine)
    assert rows, "no analyses persisted"
    timed = [ms for ms, _log in rows if ms is not None]
    assert timed, "the run was not timed at all"
    assert all(ms > 0 for ms in timed), timed

    health = client.get(
        "/admin/operator-metrics", headers=_auth(token)
    ).json()["pipeline_health"]

    # Read from the column, averaged over the rows that have one.
    assert health["timed_analyses"] == len(timed)
    assert health["avg_pipeline_ms"] == pytest.approx(
        round(sum(timed) / len(timed), 1), abs=0.05
    )

    # Not vacuous: the old formula gives a different, smaller answer, because
    # half the log entries carry no time. If these ever coincide the assertion
    # above has stopped distinguishing anything.
    agent_sum = sum(
        e["execution_ms"]
        for _ms, log in rows
        for e in (log or [])
        if isinstance(e, dict) and isinstance(e.get("execution_ms"), (int, float))
    )
    old_formula = round(agent_sum / len(rows), 1)
    assert old_formula < health["avg_pipeline_ms"], (old_formula, health)


def test_untimed_analyses_are_absent_not_instant(client, engine):
    """A row written before 003 has `pipeline_ms` NULL. It must not be counted
    as a 0 ms pipeline: an average that silently folds in untimed runs reports a
    faster pipeline than the one that ran, and `timed_analyses` is what tells an
    operator how much of the corpus the average covers."""
    email = _unique_email("untimed")
    _register(client, email)
    _promote_to_admin(engine, email)
    token = _login(client, email)

    before = client.get(
        "/admin/operator-metrics", headers=_auth(token)
    ).json()["pipeline_health"]

    # Blank the durations, as a pre-003 row would have them.
    Session = async_sessionmaker(engine, expire_on_commit=False)

    async def _blank():
        from app.models.analysis import AnalysisResult

        async with Session() as session:
            await session.execute(update(AnalysisResult).values(pipeline_ms=None))
            await session.commit()

    asyncio.run(_blank())

    after = client.get(
        "/admin/operator-metrics", headers=_auth(token)
    ).json()["pipeline_health"]

    assert before["timed_analyses"] > 0, before
    assert after["timed_analyses"] == 0
    # None, not 0.0 — "nothing has been timed", not "the pipeline took no time".
    assert after["avg_pipeline_ms"] is None
