"""qa_browser.py — REAL browser verification of every route (Playwright headless).

Drives the running stack (frontend :5173, backend :8000). For each route it:
  - seeds an auth token in localStorage (authStore hydrates isAuthenticated from it)
  - navigates, waits for the app to mount
  - captures console errors, uncaught pageerrors, and the Vite error overlay
    (the signature of a runtime import failure like framer-motion)
  - checks the screen isn't blank (rendered text length) and has no error boundary
  - screenshots each route to /tmp for the record

    cd backend && .venv/bin/python scripts/qa_browser.py
Exit 0 = every route rendered cleanly; non-zero = at least one route broke.
"""

from __future__ import annotations

import json
import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx
from playwright.sync_api import sync_playwright

from tests.qa_fixtures import make_fixtures

API = "http://localhost:8000"
WEB = "http://localhost:5173"
SHOT_DIR = Path(tempfile.mkdtemp(prefix="qa_shots_"))


def api_login_and_seed():
    """Log in as admin, and create one real analysis so /analysis/:id is testable."""
    with httpx.Client(base_url=API, timeout=120) as c:
        r = c.post("/auth/login/json", json={"email": "admin@talentgraph.ai", "password": "Admin123!"})
        r.raise_for_status()
        data = r.json()
        token, user = data["access_token"], data.get("user", {})
        c.headers["Authorization"] = f"Bearer {token}"
        # upload a strong résumé -> analysis id (for the /analysis/:id route)
        analysis_id = None
        try:
            fx = make_fixtures(Path(tempfile.mkdtemp(prefix="qa_fx_")))
            with open(fx["strong_resume"], "rb") as f:
                up = c.post("/resume/upload", files={"file": ("strong.pdf", f, "application/pdf")})
            rid = up.json().get("id")
            an = c.post("/analysis/run", json={"resume_id": rid})
            analysis_id = an.json().get("id")
        except Exception as e:
            print(f"  (could not create analysis for /analysis/:id: {e})")
        return token, user, analysis_id


def main() -> int:
    token, user, analysis_id = api_login_and_seed()
    routes = [
        ("/login", False),
        ("/dashboard", True),
        ("/talent-graph", True),
        ("/career", True),
        ("/workforce", True),
        ("/lab", True),
        ("/admin", True),
    ]
    if analysis_id:
        routes.append((f"/analysis/{analysis_id}", True))

    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        # seed auth so protected routes hydrate as authenticated
        ctx.add_init_script(
            f"localStorage.setItem('access_token', {json.dumps(token)});"
            f"localStorage.setItem('user', {json.dumps(json.dumps(user))});"
        )
        for route, _protected in routes:
            page = ctx.new_page()
            errors, pageerrors = [], []
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: pageerrors.append(str(e)))
            try:
                page.goto(WEB + route, wait_until="networkidle", timeout=30000)
            except Exception as e:
                results.append((route, "NAV_FAIL", str(e)[:80], 0, 0, 0))
                page.close()
                continue
            page.wait_for_timeout(1200)  # let React mount + charts render
            body_text = (page.locator("body").inner_text() or "").strip()
            overlay = page.locator("vite-error-overlay").count()
            boundary = 1 if ("Something went wrong" in body_text or "Application error" in body_text) else 0
            shot = SHOT_DIR / f"{route.strip('/').replace('/', '_') or 'root'}.png"
            page.screenshot(path=str(shot))
            status = "OK"
            if overlay:
                status = "VITE_OVERLAY"
            elif len(body_text) < 40:
                status = "BLANK"
            elif boundary:
                status = "ERROR_BOUNDARY"
            elif pageerrors:
                status = "PAGEERROR"
            results.append((route, status, (pageerrors[0][:80] if pageerrors else (errors[0][:80] if errors else "")),
                            len(body_text), len(errors), overlay))
            page.close()
        browser.close()

    print("\n" + "=" * 90)
    print(f"{'ROUTE':<26}{'STATUS':<16}{'chars':>7}{'cerr':>6}{'ovl':>5}   note")
    print("-" * 90)
    ok = True
    for route, status, note, chars, cerr, ovl in results:
        if status != "OK":
            ok = False
        print(f"{route:<26}{status:<16}{chars:>7}{cerr:>6}{ovl:>5}   {note}")
    print("=" * 90)
    print(f"screenshots: {SHOT_DIR}")
    print("ALL ROUTES OK" if ok else "SOME ROUTES BROKEN")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
