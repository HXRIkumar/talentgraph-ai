# NIGHT_BUILD.md — TalentGraph AI

Unattended overnight run. Nobody is awake. Work the queue in order.

## MISSION

This project's entire subject is refusal to fabricate — and two of its frontend
panels fabricate numbers. Fix the lying UI first, then the security holes, then
make the invariant enforceable in CI. Nothing else matters as much as the first
four tasks.

## HARD RULES

1. **`TESTING=1` stays set. Never flip it to 0.** The `.env` holds a real
   OpenAI key and the account has roughly $1.30 of credit. Flipping it starts
   billing on every analysis. This is the costliest accident available here.
2. **Never print, cat, echo, log or commit `.env`.**
3. **Never edit migrations `001` or `002` in place.** Compose runs
   `alembic upgrade head` on every backend start; editing an applied revision
   corrupts existing databases. New additive revisions only.
4. **Never run `make clean`.** It runs `docker compose down -v`, destroying the
   Postgres volume.
5. **Never run `docker compose build` or any build with `--build`.** The backend
   image installs torch CPU (~200 MB), sentence-transformers, spaCy and a model
   from a GitHub URL — a cold build is many minutes and network dependent.
6. **Never commit, publish, or copy anything from `backend/uploads/`.** It holds
   real people's résumés — actual PII, including `JECIN (1).pdf` and several
   `hari-k-resume.pdf`. Do not delete them either; that is the owner's call.
7. **Do not `git push`.** There are 7 unpushed commits, CI has never run on
   them, and the repo is outward-facing. Committing locally is fine.
8. **Do not drop the five dead columns.** Dropping is destructive; task 7 is
   additive only.
9. **Do not add a dependency that requires a large download.** slowapi and redis
   are small and allowed. Anything model-sized is not.

## VERIFY COMMAND

```
cd backend && .venv/bin/python -m pytest -q
```
Baseline is 57 passed in ~0.8s. Frontend changes additionally require:
```
cd frontend && npm run build
```
Postgres may not be running. If a task needs it, try `docker compose up -d
postgres` once; if that fails, mark the task BLOCKED and move on. Never
`--build`.

## QUEUE

### 1. The Score Radar is fabricated — fix it
`pages/Analysis.jsx:86-92` computes its axes as arithmetic on two scores
(`resume_score + 5`, `ats_score - 5`, `resume_score - 10`) with hardcoded
fallbacks of 50/45/40/55/60. The real ATS `component_scores` are already in the
payload and used correctly on the Dashboard. Rewrite the radar to read them.
When they are absent, render an explicit empty state — never a fallback number.
This single panel contradicts the project's central claim.

### 2. Confidence unit bug
`career_prediction_agent.py:178` returns 0.0–1.0. `AILab.jsx:309-325` renders
`width: ${confidence}%` and `Math.round(confidence)%`, so 0.62 displays as a 1%
bar. Multiply at the render boundary, not in the backend. Add a comment naming
the unit so it cannot regress.

### 3. Refresh tokens must not authenticate
`dependencies.py:22-27` never checks `payload["type"]`, so a 7-day refresh token
works anywhere an access token does. Reject anything where the type is not
`access`. Add tests: an access token passes, a refresh token gets 401, a
malformed token gets 401.

### 4. The fake pipeline animation
`AILab.jsx:50-62` runs a `setInterval(800ms)` over five hardcoded labels while
the page claims to show the pipeline "in real-time". Real per-agent
`execution_ms` only arrives after completion. Either stream real progress or
change the UI to an honest indeterminate state that says work is in progress and
then shows the real timings. Do not keep a fake progression.

### 5. One SECRET_KEY source
`utils/security.py:12` reads `os.getenv("SECRET_KEY",
"fallback-secret-key-change-in-production")`, bypassing pydantic settings — so a
process that loads `.env` through pydantic but not into the environment signs
JWTs with a publicly known string. Route it through `config.py` only. Add a
startup check that raises when the value is the default and the environment is
production. Add a test for both branches.

### 6. React error boundary
`main.jsx` has none, so any render throw is a blank page — a failure that has
already happened once (commit `37f480d`). Add a boundary with a route-level
fallback and a reset action.

### 7. The no-op loops
`analysis_service.py:102-127` contains two loops that do nothing (`for … break`,
empty body) and then persists `objectives_score` through `experience_score` as
0. Delete the loops. Either populate the five columns from the JSON that already
holds the data, or write a **new additive** migration `003_*` marking them
deprecated. **Do not drop them.**

### 8. Magic-byte upload validation
`utils/file_utils.py:validate_pdf` checks the extension only. Verify the `%PDF-`
header, enforce a max size, and return explicit 413 and 415 responses. Test with
a renamed non-PDF, an oversized file, and a valid PDF.

### 9. Rate limiting
`routers/auth.py:6,53` are notes saying to add slowapi. Add it with Redis as the
backend — Redis is already provisioned in both compose files and imported by
nothing, so this finally uses it. Limit `/auth/login` and `/resume/upload`.
Choose conservative defaults, put them in config, and document them. Degrade
gracefully to in-memory when Redis is unreachable.

### 10. Prod frontend config
`docker-compose.prod.yml:81-85` builds with no `VITE_API_URL` build arg and
`frontend/Dockerfile` declares no `ARG`, so `api/client.js:4` bakes
`http://localhost:8000` into the bundle and every call from a real host fails.
Add the ARG/ENV, point the SPA at `/api/`, make the nginx proxy actually used,
and fix the CSP `connect-src` to match. **Write the config; do not deploy.**

### 11. Prod migrations
`docker-compose.prod.yml` has no migration step, so a fresh prod database has
zero tables and every request 500s. Add `alembic upgrade head` to the backend
command, matching the dev compose pattern.

### 12. Integration tests against real Postgres
The 57 tests finish in 0.8s without touching Postgres — nothing covers a
successful login, `/analysis/run`, the upload happy path, or admin analytics.
Write them. Run against SQLite locally if Postgres is unavailable, but write the
CI job to use a `postgres:15` service container so they run against the real
thing on every push.

### 13. THE BIG ONE — provenance enforcement in CI
The project claims it does not fabricate. Make that an enforced invariant rather
than a claim.
- Build on the existing harnesses in `backend/scripts/qa_*.py`.
- Write a check that fails the build when any UI surface renders a numeric value
  with no traceable source in the API payload — the radar's arithmetic and the
  fake animation are exactly the two things it should have caught.
- Add adversarial grounding cases: a blank PDF, a non-résumé PDF, a résumé of
  pure keyword stuffing. Assert zero skills and zero scores, not a graceful
  guess.
- Wire it into `.github/workflows/ci.yml` as a required job.
This is the change that makes an interviewer stop skimming.

### 14. Frontend tests
The CI step is `npx vitest run --passWithNoTests … || echo "No test files
found"` and vitest is not even a dependency. Install it, write real component
tests for the radar (asserting it never renders a number absent from props), the
confidence bar, and the error boundary. Replace the echo-swallowing CI step with
a real one.

### 15. Rename leftovers and config drift
Local `DATABASE_URL` defaults to `smart_resume_db` (`config.py:24`,
`.env.example`) but compose creates `smart_resume`, so host-side alembic fails.
Pick one and make everything match. Rename the `sra-*` container names. Delete
`README_LEGACY.md`, `PROMPT-v1.md`, `build-v1.md`, `DECISIONS-v1.md`,
`answer-this-v1.md`.

### 16. Fix the lying docs
`BUILD_LOG.md:270` and `RELEASE_NOTES.md` claim the radar uses real component
scores — the opposite of what the code did. After task 1 that becomes true;
verify every other claim in those files against the code and correct any that
do not hold. In a project about not fabricating, the docs cannot fabricate.

### 17. Honest operator metrics
`admin_service.py:79` returns a literal `conversion_rate` of 30.0 and a
hardcoded $0.0002/call cost estimate. Either compute them or label them as
estimates in both the API response and the UI. No unlabelled invented number
survives tonight.

### 18. `/analysis/run` returns the wrong status
It returns 202 and documents "runs as a background task" but runs inline; the
injected `background_tasks` is unused and the axios timeout is 30s. Either make
it genuinely background with a polling endpoint, or return 200 and fix the
documentation. Honesty over ambition — 200 is fine.

### 19. Onwards
Extend the grounding harness, raise coverage, tighten the provenance check.
Never flip `TESTING`. Never touch `uploads/`. Prefer stopping over inventing
work.

## LEDGER FORMAT

Append to `NIGHT_PROGRESS.md`:

```
## Task N — <title> — DONE | BLOCKED
Pass: <n>  Time: <HH:MM>
What changed: <one or two sentences>
Files: <paths>
Verify: <pytest line, and npm run build result if frontend>
Commit: <sha>
Blocked because: <exact question for the human, only if BLOCKED>
```

## KNOWN BLOCKED — do not attempt

- Flipping `TESTING=0` / any live LLM call — needs spend approval.
- The real `SECRET_KEY` value — owner must generate it.
- Deleting the PII in `uploads/` — owner decision.
- `git push` — CI has never run on the 7 unpushed commits.
- Deploy target (Fly / Render / VPS) — sets `VITE_API_URL` and CORS
  `FRONTEND_URL`; owner decision.
- Google OAuth — needs client ID and secret.
- Where job-description entry lives in the UI — design decision, and it unlocks
  the 3 dead endpoints in `routers/job.py`.
