"""Uploads are validated by their bytes, not by their name.

`validate_pdf` used to check only the extension, so any file renamed to `.pdf`
was written to disk and handed to the parser. These tests drive the real HTTP
route with a stubbed session, and point UPLOAD_DIR at a tmp directory so nothing
is ever written into `backend/uploads/` (which holds real résumés).
"""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.main import app
from app.utils.file_utils import max_upload_bytes, validate_pdf

MINIMAL_PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


class _FakeSession:
    """Captures the insert; assigns an id the way the DB would."""

    def __init__(self):
        self.added = []

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        pass

    async def refresh(self, obj):
        if getattr(obj, "id", None) is None:
            obj.id = uuid.uuid4()


@pytest.fixture
def upload_client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    user = type("U", (), {"id": uuid.uuid4(), "is_active": True, "role": "user"})()

    async def _db():
        yield _FakeSession()

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = _db
    try:
        yield TestClient(app), tmp_path
    finally:
        app.dependency_overrides.clear()


# ─── Unit: the signature check itself ────────────────────────────────────────

def test_validate_pdf_accepts_the_signature():
    assert validate_pdf(MINIMAL_PDF)


def test_validate_pdf_rejects_other_content():
    assert not validate_pdf(b"MZ\x90\x00")          # a Windows executable
    assert not validate_pdf(b"")                     # empty file
    assert not validate_pdf(b"junk%PDF-1.4")         # signature not at offset 0


# ─── HTTP: explicit status codes ─────────────────────────────────────────────

def test_valid_pdf_is_accepted(upload_client):
    client, tmp_path = upload_client
    r = client.post(
        "/resume/upload",
        files={"file": ("cv.pdf", MINIMAL_PDF, "application/pdf")},
    )
    assert r.status_code == 201, r.text
    assert r.json()["file_size_bytes"] == len(MINIMAL_PDF)
    assert list(tmp_path.rglob("*.pdf")), "the PDF should have been written to disk"


def test_renamed_non_pdf_gets_415(upload_client):
    """A PNG called cv.pdf, declared as application/pdf — extension and
    Content-Type both lie; only the bytes tell the truth."""
    client, tmp_path = upload_client
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    r = client.post(
        "/resume/upload",
        files={"file": ("cv.pdf", png, "application/pdf")},
    )
    assert r.status_code == 415
    assert "%PDF-" in r.json()["detail"]
    assert not list(tmp_path.rglob("*")), "a rejected upload must not touch disk"


def test_non_pdf_extension_gets_415(upload_client):
    client, _ = upload_client
    r = client.post(
        "/resume/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert r.status_code == 415


def test_oversized_file_gets_413(upload_client, monkeypatch):
    """A genuine PDF, one byte over the configured ceiling.

    The ceiling is lowered to 1MB here so the test does not have to build a
    10MB payload; `max_upload_bytes()` reads the setting at call time.
    """
    client, tmp_path = upload_client
    monkeypatch.setattr(settings, "MAX_FILE_SIZE_MB", 1)
    oversized = MINIMAL_PDF + b"0" * (max_upload_bytes() - len(MINIMAL_PDF) + 1)
    r = client.post(
        "/resume/upload",
        files={"file": ("big.pdf", oversized, "application/pdf")},
    )
    assert r.status_code == 413
    assert str(settings.MAX_FILE_SIZE_MB) in r.json()["detail"]
    assert not list(tmp_path.rglob("*")), "a rejected upload must not touch disk"
