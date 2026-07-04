"""qa_ailab.py — verify AI Lab shows REAL per-agent timings (not the fake animation)
and REAL decision metrics, after a real upload. Browser-level check.
"""
from __future__ import annotations
import json, re, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import httpx
from playwright.sync_api import sync_playwright
from tests.qa_fixtures import make_fixtures

API, WEB = "http://localhost:8000", "http://localhost:5173"
SHOT = Path(tempfile.mkdtemp(prefix="qa_ailab_"))


def main() -> int:
    d = httpx.post(f"{API}/auth/login/json", json={"email": "admin@talentgraph.ai", "password": "Admin123!"}, timeout=60).json()
    token, user = d["access_token"], d.get("user", {})
    fx = make_fixtures(Path(tempfile.mkdtemp(prefix="qa_fx_")))
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(viewport={"width": 1440, "height": 900})
        ctx.add_init_script(
            f"localStorage.setItem('access_token', {json.dumps(token)});"
            f"localStorage.setItem('user', {json.dumps(json.dumps(user))});")
        page = ctx.new_page()
        page.goto(WEB + "/lab", wait_until="networkidle")
        page.locator('input[type="file"]').set_input_files(str(fx["strong_resume"]))
        page.wait_for_selector("text=/Agent Pipeline/i", timeout=45000)
        # wait for the completed state with real timings ("NN ms")
        page.wait_for_selector("text=/\\d+\\s*ms/", timeout=45000)
        page.wait_for_timeout(1500)
        body = page.locator("body").inner_text()
        ms_hits = re.findall(r"(\d+)\s*ms", body)
        real_timings = len(ms_hits) >= 3 and any(int(m) > 0 for m in ms_hits)
        # decision metrics should be real component-derived, not the old hardcoded 35/25/20/10/10
        hardcoded = bool(re.search(r"Skills Match", body)) and "35%" in body
        page.screenshot(path=str(SHOT / "ailab_done.png"), full_page=True)
        b.close()
    print(f"AI Lab real per-agent timings shown: {real_timings} (ms values: {ms_hits[:8]})")
    print(f"old hardcoded 35% decision metric present: {hardcoded}")
    print(f"screenshot: {SHOT}")
    ok = real_timings and not hardcoded
    print("AILAB OK" if ok else "AILAB NEEDS ATTENTION")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
