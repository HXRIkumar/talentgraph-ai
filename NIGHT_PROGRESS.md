# NIGHT_PROGRESS

Ledger for unattended run.

## Task 1 — The Score Radar is fabricated — fix it — DONE
Pass: 1
What changed: The radar's five axes were arithmetic on `resume_score`/`ats_score`
(`+5`, `-5`, `-10`) with hardcoded 50/45/40/55/60 fallbacks, including an
"Education" axis with no source at all. It now reads the real ATS
`component_scores` out of `career_predictions`, normalised to a percentage of
each component's documented maximum, and renders an explicit empty state when
they are absent. A component key missing from the payload is simply not plotted.
Files: frontend/src/pages/Analysis.jsx
Verify: `cd backend && .venv/bin/python -m pytest -q` → 57 passed in 0.70s;
`cd frontend && npm run build` → built in 2.46s
Commit: ac015e3
