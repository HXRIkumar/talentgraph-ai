"""Resume endpoint auth smoke tests (DB-free) — all require authentication."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)  # raw: unauthenticated


def test_list_resumes_unauthorized():
    assert client.get("/resume/").status_code == 401


def test_upload_resume_unauthorized():
    r = client.post(
        "/resume/upload",
        files={"file": ("test.pdf", b"%PDF-1.4 fake content", "application/pdf")},
    )
    assert r.status_code == 401


def test_get_resume_unauthorized():
    assert client.get("/resume/00000000-0000-0000-0000-000000000000").status_code == 401
