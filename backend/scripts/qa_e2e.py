"""qa_e2e.py — drive the REAL running stack over HTTP on the adversarial fixtures.

Registers a user, uploads each fixture PDF, runs /analysis/run, and prints what
the API actually returns — proving grounding through the full stack (DB + graph),
not just the in-process harness.

    cd backend && .venv/bin/python scripts/qa_e2e.py            # hits http://localhost:8000
"""

from __future__ import annotations

import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx  # noqa: E402

from tests.qa_fixtures import make_fixtures  # noqa: E402

BASE = "http://localhost:8000"


def main() -> None:
    email = f"qa_{uuid.uuid4().hex[:8]}@example.com"
    pw = "QaTest123!"
    with httpx.Client(base_url=BASE, timeout=60) as c:
        r = c.post("/auth/register", json={"email": email, "password": pw, "full_name": "QA Bot"})
        print("register:", r.status_code)
        r = c.post("/auth/login/json", json={"email": email, "password": pw})
        if r.status_code != 200:
            r = c.post("/auth/login", data={"username": email, "password": pw})
        token = r.json().get("access_token")
        print("login:", r.status_code, "token:", bool(token))
        c.headers["Authorization"] = f"Bearer {token}"

        fixtures = make_fixtures(Path(tempfile.mkdtemp(prefix="qae2e_")))
        for name, path in fixtures.items():
            with open(path, "rb") as f:
                up = c.post("/resume/upload", files={"file": (f"{name}.pdf", f, "application/pdf")})
            if up.status_code not in (200, 201):
                print(f"\n{name}: upload failed {up.status_code}: {up.text[:200]}")
                continue
            rid = up.json().get("id") or up.json().get("resume", {}).get("id")
            an = c.post("/analysis/run", json={"resume_id": rid})
            if an.status_code not in (200, 201, 202):
                print(f"\n{name}: analysis failed {an.status_code}: {an.text[:200]}")
                continue
            d = an.json()
            cp = d.get("career_predictions") or {}
            print("=" * 60)
            print(f"{name}")
            print(f"  content_status : {cp.get('content_status', '(none)')}")
            print(f"  present_skills : {len(d.get('present_skills') or [])}  {(d.get('present_skills') or [])[:10]}")
            print(f"  resume_score   : {d.get('resume_score')}   ats_score: {d.get('ats_score')}")
            print(f"  trajectory next: {len((cp.get('trajectory') or {}).get('next_roles', []))}")
            print(f"  message        : {cp.get('content_message', '')[:80]}")


if __name__ == "__main__":
    main()
