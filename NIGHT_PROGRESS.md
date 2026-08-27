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
Commit: 46813c4

## Task 2 — Confidence unit bug — DONE
Pass: 1
What changed: `career_prediction_agent._compute_confidence` returns a fraction in
0.0-1.0, but the AILab career-path bar rendered `width: ${confidence}%` and
`Math.round(confidence)%`, so 0.62 displayed as a 1% bar. Converted at the render
boundary only (backend unchanged), with a comment naming the unit and stating
that the conversion belongs there. Also dropped the `90 - i * 15` fabricated
fallback used when a prediction carried no confidence: it now renders no bar and
an em dash.
Files: frontend/src/pages/AILab.jsx
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 57 passed in 0.63s;
`cd frontend && npm run build` -> built in 1.86s
Commit: pending (recorded in the next entry)
