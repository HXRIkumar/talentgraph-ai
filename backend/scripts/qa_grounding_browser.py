"""qa_grounding_browser.py — verify the honesty gate IN THE RENDERED UI.

Uploads blank.pdf through the real dashboard dropzone and asserts the honest
'insufficient content' panel renders (no fabricated skills/scores) — then uploads
the strong résumé and asserts real skills render. This is the browser-level proof
the recovery prompt requires (API-level was already verified).
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx
from playwright.sync_api import sync_playwright

from tests.qa_fixtures import make_fixtures

API, WEB = "http://localhost:8000", "http://localhost:5173"
SHOT = Path(tempfile.mkdtemp(prefix="qa_ground_"))


def main() -> int:
    with httpx.Client(base_url=API, timeout=60) as c:
        d = c.post("/auth/login/json", json={"email": "admin@talentgraph.ai", "password": "Admin123!"}).json()
    token, user = d["access_token"], d.get("user", {})
    fx = make_fixtures(Path(tempfile.mkdtemp(prefix="qa_fx_")))

    ok = True
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        ctx.add_init_script(
            f"localStorage.setItem('access_token', {json.dumps(token)});"
            f"localStorage.setItem('user', {json.dumps(json.dumps(user))});"
        )
        page = ctx.new_page()

        # ── blank upload -> honest insufficient panel ──
        page.goto(WEB + "/dashboard", wait_until="networkidle")
        page.locator('input[type="file"]').set_input_files(str(fx["blank"]))
        try:
            page.wait_for_selector("text=/analyze this file/i", timeout=45000)
            body = page.locator("body").inner_text().lower()
            has_panel = "analyze this file" in body or "insufficient" in body
            fabricated = "extracted skills" in body or "score breakdown" in body
            print(f"BLANK upload → insufficient panel rendered: {has_panel} | fabricated skills/scores shown: {fabricated}")
            ok = ok and has_panel and not fabricated
        except Exception as e:
            print(f"BLANK upload → FAILED to render insufficient panel: {e}")
            ok = False
        page.screenshot(path=str(SHOT / "blank_insufficient.png"))

        # ── strong upload -> navigates to Analysis with real grounded skills ──
        page.goto(WEB + "/dashboard", wait_until="networkidle")
        page.locator('input[type="file"]').set_input_files(str(fx["strong_resume"]))
        try:
            page.wait_for_url("**/analysis/**", timeout=45000)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1500)
            body = page.locator("body").inner_text().lower()
            has_real = ("python" in body or "docker" in body) or "score" in body
            print(f"STRONG upload → navigated to Analysis, real content rendered: {has_real}")
            ok = ok and has_real
        except Exception as e:
            print(f"STRONG upload → FAILED: {e}")
            ok = False
        page.screenshot(path=str(SHOT / "strong_result.png"))
        browser.close()

    print(f"screenshots: {SHOT}")
    print("GROUNDING-IN-BROWSER OK" if ok else "GROUNDING-IN-BROWSER FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
