"""qa_audit.py — run the REAL analyze pipeline on the adversarial fixtures and
print what it produces, so we can SEE fabrication instead of guessing.

    cd backend && TESTING=1 python scripts/qa_audit.py
"""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tests.qa_fixtures import make_fixtures  # noqa: E402


async def _audit() -> None:
    from app.agents.graph import run_graph

    tmp = Path(tempfile.mkdtemp(prefix="qa_"))
    fixtures = make_fixtures(tmp)

    for name, path in fixtures.items():
        state = await run_graph(file_path=str(path))
        raw = state.get("raw_text", "") or ""
        present = state.get("present_skills", []) or []
        bundle = state.get("result_bundle", {})
        print("=" * 64)
        print(f"FIXTURE: {name}")
        print(f"  raw_text chars : {len(raw)}  | words: {len(raw.split())}")
        print(f"  status         : {state.get('content_status', '(none)')}")
        print(f"  present_skills : {len(present)}  {present[:12]}")
        print(f"  resume_score   : {state.get('resume_score')}")
        print(f"  ats_score      : {state.get('ats_score')}")
        print(f"  adjacency      : {len(bundle.get('adjacency', []))}")
        print(f"  trajectory next: {len((bundle.get('trajectory') or {}).get('next_roles', []))}")


if __name__ == "__main__":
    asyncio.run(_audit())
