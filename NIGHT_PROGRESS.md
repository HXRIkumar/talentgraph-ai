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
Commit: 28d4d22

## Task 3 — Refresh tokens must not authenticate — DONE
Pass: 1
What changed: `get_current_user` never inspected the token's `type` claim, so a
7-day refresh token authenticated anywhere a 30-minute access token did (both are
signed with the same key and algorithm). Access tokens now carry an explicit
`type: access` claim and the dependency rejects anything else with 401. Named
constants TOKEN_TYPE_ACCESS / TOKEN_TYPE_REFRESH replace the bare strings.
Note: tokens minted before this change carry no `type` claim and no longer
authenticate; with a 30-minute access lifetime that window is small, and the
test suite pins the behaviour.
Files: backend/app/dependencies.py, backend/app/utils/security.py,
backend/tests/test_token_type.py (new, 6 tests)
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 63 passed in 0.66s
(baseline 57 + 6 new). Confirmed the new tests fail without the fix: stashing the
two source files gives 3 failed / 3 passed, and the HTTP refresh-token case falls
through to a DB query, proving the token was previously accepted.
Commit: 61b6db5

## Task 4 — The fake pipeline animation — DONE
Pass: 1
What changed: Deleted the `setInterval(800ms)` that marched a fabricated
`activeStep` through five hardcoded labels, marking agents "Completed" that may
never have run. The pipeline reports nothing until it finishes (per-agent
`execution_ms` exists only in a completed run's audit log), so the in-flight UI
is now an honest indeterminate state: one spinner, the agent list shown as
neutral/queued, and a caption saying no step is marked complete until the real
audit log arrives. The completed state still renders the real per-agent timings.
Also removed the branch that marked every step done whenever an analysis existed
even with no audit log, and corrected the page's "in real-time" claim in both the
header copy and the module docstring.
Files: frontend/src/pages/AILab.jsx
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 63 passed in 0.74s;
`cd frontend && npm run build` -> built in 2.38s; `npx eslint` clean on the file.
Commit: 5a086e1

## Task 5 — One SECRET_KEY source — DONE
Pass: 1
What changed: `utils/security.py` read `os.getenv("SECRET_KEY",
"fallback-secret-key-change-in-production")`, bypassing pydantic settings, so a
process that loaded `.env` through pydantic but not into `os.environ` signed
every JWT with a string published in this repo. SECRET_KEY / ALGORITHM /
ACCESS_TOKEN_EXPIRE_MINUTES now come from `config.settings` only; no module reads
them from the environment directly. Added `config.check_secret_key`, which raises
RuntimeError when ENVIRONMENT is production and SECRET_KEY is still the
`.env.example` placeholder, and called it first thing in the FastAPI lifespan.
The guarded value is exactly the one in `backend/.env.example`, so it catches the
copy-paste case.
Files: backend/app/config.py, backend/app/utils/security.py, backend/app/main.py,
backend/tests/test_secret_key.py (new, 4 tests)
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 67 passed in 0.68s
(63 + 4 new). Tests cover both branches: production+default raises,
production+real key passes, development+default passes.
Commit: 35ff5eb

## Task 6 — React error boundary — DONE
Pass: 1
What changed: The app had no error boundary, so any render throw unmounted the
tree and left a blank page with the error only in the console. Added
`components/ErrorBoundary.jsx` exporting a class boundary plus a
`RouteErrorBoundary` that keys on `location.pathname`. Two are mounted: the root
one in `main.jsx` (outside the router, as a backstop — its fallback uses a plain
anchor since router components are unavailable there) and a route-level one
inside `Layout` in both `ProtectedRoute` and `AdminRoute`, so a page that throws
keeps the shell and navigation usable. The fallback shows the actual error
message, a "Try again" reset button, and a link back to the dashboard; it also
clears itself automatically when the route changes.
Files: frontend/src/components/ErrorBoundary.jsx (new), frontend/src/main.jsx,
frontend/src/App.jsx
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 67 passed in 0.67s;
`cd frontend && npm run build` -> built in 1.89s; `npx eslint` clean on all three
files. Component tests for the boundary are queued for task 14.
Commit: 83e46b5

## Task 7 — The no-op loops — DONE
Pass: 1
What changed: `analysis_service.analyze` held two loops whose entire body was
`break`, followed by five locals hardcoded to 0 — so `objectives_score` through
`experience_score` were persisted as 0 on every analysis ever run, and the API
schema exposed those zeros. Deleted both loops and populated the five columns
from the data that already existed in the payload:
`career_predictions["component_scores"]`, the ATS evaluator's real per-component
scores. Non-numeric or absent values fall back to 0, which is the honest value
when the ATS agent produced no scores (insufficient content).
Took the "populate the columns" branch, so no migration was needed; the columns
were not dropped and no existing revision was touched. Historical rows keep their
zeros.
Files: backend/app/services/analysis_service.py,
backend/tests/test_component_score_persistence.py (new, 3 tests)
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 70 passed in 0.70s
(67 + 3 new). Confirmed the new tests fail against the old code: stashing
analysis_service.py gives 2 failed / 1 passed.
Commit: e2860a8

## Task 8 — Magic-byte upload validation — DONE
Pass: 1
What changed: `validate_pdf` checked only the filename extension. It now takes
the uploaded bytes and requires the `%PDF-` signature at offset 0 (leading junk
is rejected: allowing it would let any file smuggle a header into its first
kilobyte). `resume_service.upload_resume` validates in order — declared type,
then size against `max_upload_bytes()`, then the actual signature — so a rejected
upload never reaches disk. `InvalidFileTypeError` now returns 415 Unsupported
Media Type instead of 400 (the request is well-formed; the payload's media type
is the problem); `FileTooLargeError` already returned 413. Both are declared in
the route's OpenAPI `responses`, and the route description no longer hardcodes
"10MB" as if it were fixed.
Files: backend/app/utils/file_utils.py, backend/app/utils/exceptions.py,
backend/app/services/resume_service.py, backend/app/routers/resume.py,
backend/tests/test_upload_validation.py (new, 6 tests)
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 76 passed in 1.22s
(70 + 6 new). Tests cover a renamed PNG declared as application/pdf (415), a
non-PDF extension (415), an oversized real PDF (413), a valid PDF (201, written
to disk), and the signature check in isolation. Every test points UPLOAD_DIR at
a tmp directory, so nothing is written into `backend/uploads/`.
Commit: 7e5c74b

## Task 9 — Rate limiting — DONE
Pass: 2  Time: 06:08
What changed: Pass 1 had landed the limiter module, the config values and the
two `/auth/login*` limits but stopped before the rest, and slowapi/redis were
never added to `requirements.txt` — so a fresh `pip install -r requirements.txt`
would have failed at import. Completed the task: pinned `slowapi==0.1.10` and
`redis==8.1.0`, applied `RATE_LIMIT_UPLOAD` to `POST /resume/upload` (the
expensive surface — it writes to disk and runs the agent pipeline) with 429 in
its OpenAPI `responses`, and documented the three settings in `.env.example` and
a README section. Redis (already provisioned in both compose files, `REDIS_URL`
already injected, and until now imported by nothing) is the counter store;
an unreachable Redis degrades to in-memory counters with a logged warning rather
than failing requests or blocking boot. Defaults are conservative: 5/minute for
login, 10/minute for upload.
Files: backend/requirements.txt, backend/app/routers/resume.py,
backend/.env.example, README.md, backend/tests/test_rate_limit.py (new, 7 tests)
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 83 passed in 1.20s
(76 + 7 new); ruff clean on the touched files. Confirmed the upload test fails
against the old code: stashing `routers/resume.py` gives 1 failed / 6 passed.
Tests cover the login limit (wrong credentials still consume the budget), the
upload limit, per-route keying (exhausting login does not lock out upload), and
all three storage branches — TESTING, Redis reachable, Redis unreachable. The
limiter stays disabled under TESTING so the suite is order-independent; the
tests enable it explicitly and reset its storage around each case.
Commit: 813989f

## Task 10 — Prod frontend config — DONE
Pass: 2  Time: 06:11
What changed: The prod frontend image was built with no build args and
`frontend/Dockerfile` declared no `ARG`, so Vite inlined `client.js`'s dev
fallback and every API call from a real host went to `http://localhost:8000`.
Meanwhile the nginx `/api/` reverse proxy already existed and nothing reached
it. Added `ARG`/`ENV VITE_API_URL` (default `/api`) and `VITE_GOOGLE_CLIENT_ID`
to the Dockerfile and passed both as `build.args` from `docker-compose.prod.yml`
— they have to be build args, not runtime env, because Vite inlines
`import.meta.env.*` at build time. The SPA is now same-origin, so the proxy is
the API path and there is no CORS. CSP `connect-src` dropped
`http://backend:8000` (a compose-internal name no browser can resolve, and mixed
content under HTTPS) in favour of `'self'` plus the Google OAuth endpoints.
Also added `--proxy-headers` to the prod uvicorn command: routing everything
through the proxy would otherwise make `request.client.host` the proxy's
container IP, collapsing task 9's per-IP limits into one bucket for the whole
internet. Config only — nothing was deployed.
Files: frontend/Dockerfile, frontend/nginx.conf, docker-compose.prod.yml,
DEPLOY.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 83 passed in 2.48s;
`cd frontend && npm run build` -> built in 5.42s. Verified the mechanism rather
than assuming it: building with `VITE_API_URL=/api` set (exactly what the
Dockerfile `ENV` does) produces `baseURL:"/api"` in the emitted bundle.
Docker is not running on this machine, so `nginx -t` could not be run; the
compose file was parsed with PyYAML and the CSP line checked for balanced
quotes and terminator.
Commit: c4ddf08

## Task 11 — Prod migrations — DONE
Pass: 2  Time: 06:12
What changed: `docker-compose.prod.yml` had no migration step, so a fresh
production database started with zero tables and every request 500'd. The
backend command is now `sh -c "alembic upgrade head && uvicorn ..."`, the same
order as the dev compose. `&&` rather than `;` on purpose: a failed migration
should stop the container, not serve against a half-built schema. `upgrade head`
is a no-op once the database is current, so restarts are safe. No migration file
was touched — 001 and 002 are untouched and this adds no revision.
Files: docker-compose.prod.yml
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 83 passed in 3.55s.
The command itself was verified rather than eyeballed: PyYAML parse + `shlex`
split gives argv `['sh', '-c', "alembic upgrade head && uvicorn app.main:app
--host 0.0.0.0 --port 8000 --workers 1 --proxy-headers --forwarded-allow-ips=
'*'"]`, and `sh -n` accepts the inner script. Docker is not running on this
machine, so the migration could not be executed end to end against a real
container; `alembic/env.py` already sets the URL from `settings.DATABASE_URL`,
which compose injects.
Commit: 4d20e00

## Task 12 — Integration tests against real Postgres — DONE
Pass: 2  Time: 06:20
What changed: Added `backend/tests/test_integration_api.py` — 12 tests that
drive the real HTTP stack against a real database, overriding nothing but
`get_db`. Tokens are minted by the real `/auth/login/json` and presented in a
real Authorization header, every row is really written, and the files really
land on disk (in a tmp UPLOAD_DIR — nothing touches `backend/uploads/`).
Covers: register -> login -> `/auth/me`; wrong password 401; duplicate register
409; a refresh token rejected end to end; the upload happy path (row + file +
list + fetch); cross-user isolation on both read and analyse; `/analysis/run`
persisting grounded results (every asserted skill must be in the résumé, and the
five component columns must equal the ATS component scores in the same payload —
task 7's regression, now pinned end to end); a non-résumé producing zeros;
`/admin/analytics` counts matching the real row counts; admin endpoints closed
to normal users and to anonymous callers; and operator metrics reporting a $0
cost estimate because the LLM is mocked.

Two production changes were required, both real defects the tests surfaced:
- `models/analysis.py`: the four `text[]` columns now carry a SQLite JSON
  variant, so the legacy schema is creatable in a test database. Postgres DDL
  and behaviour are unchanged; `with_variant` only applies to the named dialect,
  and no migration was touched.
- `dependencies.py`: `get_current_user` compared the JWT `sub` (a str) to a UUID
  column. That only ever worked because the Postgres driver cast it — on any
  other backend it raises. It now converts explicitly, and a malformed `sub`
  falls through to the existing 401.
CI: the `test-backend` job already had a `postgres:15-alpine` service that the
suite never used. It now exports `TEST_DATABASE_URL` pointing at it, so this
file runs against real `text[]`, native uuid and a real `to_char` on every push
rather than the local SQLite approximation.
Files: backend/tests/test_integration_api.py (new, 12 tests),
backend/app/models/analysis.py, backend/app/dependencies.py,
.github/workflows/ci.yml, README.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 95 passed in 14.80s
(83 + 12 new); ruff clean on all touched files.
Caveat, stated plainly: the Postgres path could not be executed here. The Docker
daemon is not running on this machine (`docker compose up -d postgres` fails with
`dial unix .../docker.sock: no such file or directory`) and no local Postgres is
installed, so the 12 tests were verified against SQLite only — which is exactly
the fallback the task specifies. The SQLite gaps are named in the module
docstring: `text[]` stored as JSON, and a `to_char` shim registered as a Python
function that implements only the one format the service uses and raises on
anything else.
Commit: 95c9f82

## Task 13 — THE BIG ONE: provenance enforcement in CI — DONE
Pass: 2  Time: 06:26
What changed: Added `backend/scripts/qa_provenance.py`, a required CI job that
reads the frontend source and fails the build when a displayed number cannot be
traced to the API payload. It builds on the existing `scripts/qa_*.py` family
but is deliberately static: the Playwright harnesses need the whole stack up, so
they cannot gate a push, and this one is pure stdlib and runs in seconds.

Four rules, each named after a shape fabrication actually took in this repo:
  R1 fabricated-arithmetic  — a displayed value adds/subtracts a constant.
                              Scaling (`* 100`) and clamps (`Math.min(x, 100)`)
                              are exempt and tested as exempt: task 2's fix is a
                              unit conversion, and a bound is not a value.
  R2 fabricated-fallback    — a non-zero constant stands in for missing data
                              (`?? 60`, `: 50`). Falling back to 0 or to a
                              string is honest; 60 is a claim.
  R3 hardcoded-unit-literal — a `%` or `ms` number written into rendered text.
  R4 timer-driven-progress  — a timer increments a counter and feeds it to a
                              state setter. Polling that stores *fetched* data
                              on a timer is not flagged, and that distinction is
                              tested — otherwise the rule would ban polling.

`tests/test_provenance.py` (16 tests) pins the checker against the code that
actually shipped, pasted out of the two pre-fix revisions, so the claim "it
would have caught them" is verified rather than asserted. Run against those two
historical files in full it reports 8 violations in the radar (3x R1, 5x R2)
and 1 in AI Lab (R4). Against the current tree: clean, 33 files.

It immediately found a third fabrication nobody had listed: `AdminDashboard.jsx`
plotted `count: item.count || 1`, inventing a tally of 1 for any row without
one — a bar reading "one résumé is missing this section" that no analysis
produced. Rows with no numeric count are now dropped instead of drawn.

Adversarial grounding: added a `keyword_stuffed` fixture — a wall of technology
names and buzzwords with no sections, dates or contact details, the oldest ATS
trick — asserted to produce `insufficient_content`, zero skills, zero scores,
no adjacency and no trajectory. The blank and non-résumé cases already existed;
all three now sit together. The new case also asserts >100 words, so it is
provably rejected for having no structure rather than for being short.

CI: new `provenance` job, and `docker-build` now needs it, which is how a job is
made required in this workflow.
Files: backend/scripts/qa_provenance.py (new),
backend/tests/test_provenance.py (new, 16 tests), backend/tests/qa_fixtures.py,
backend/tests/test_grounding.py, frontend/src/pages/AdminDashboard.jsx,
.github/workflows/ci.yml, README.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 112 passed in 7.76s
(95 + 16 provenance + 1 grounding); `.venv/bin/python scripts/qa_provenance.py`
-> PROVENANCE OK, exit 0; `cd frontend && npm run build` -> built in 2.38s;
ruff clean on the new Python, eslint on AdminDashboard.jsx shows only its
pre-existing unused-variable warning.
Honest limits, stated in the script's own docstring: this is a syntactic check,
not a proof. It reasons about four shapes and will not catch fabrication that
takes a fifth. It is a regression test for a class of bug, and it is paired
with the grounding harness, which guards the other end of the pipe.
Commit: db8e39c

## Task 14 — Frontend tests — DONE
Pass: 2  Time: 06:33
What changed: The CI step was `npx vitest run --passWithNoTests 2>/dev/null ||
echo "No test files found"` — it swallowed its own failure, and vitest was not
even a dependency, so it reported success no matter what happened. Installed
vitest 2, @testing-library/react 16, @testing-library/jest-dom and jsdom as dev
dependencies, added a `test` block to vite.config.js and a `vitest.setup.js`,
and replaced the CI step with a plain `npm test` that can actually fail.

To make the two fabricating panels testable, each was extracted into its own
component with behaviour unchanged: `components/Charts/ScoreRadar.jsx` (with a
pure `buildRadarData`) and `components/CareerPredictionRow.jsx` (with a pure
`confidencePercent`). `Analysis.jsx` and `AILab.jsx` now render those.

24 tests in three files:
- ScoreRadar: every plotted value must be derivable from the props by the
  documented normalisation; a component absent from the payload is not plotted;
  a key the ATS evaluator does not score (the old "Education" axis) is ignored;
  a real 0 is kept because a scored zero is data; and for an analysis carrying
  only `resume_score`/`ats_score` — the exact shape the old radar fabricated
  50/45/40/55/60 from — the rendered text contains no digit at all.
- CareerPredictionRow: 0.62 reads as "62%" with a 62%-wide bar (it used to read
  "1%" with a 0.62% bar); a missing confidence renders no bar and an em dash;
  the rank is the only number on such a row; and no percentage is derived from
  the row index, which is what the old `90 - i * 15` fallback did.
- ErrorBoundary: children render when nothing throws; the real error message is
  shown instead of a blank page; "Try again" recovers; the fallback links back
  to the dashboard; the boundary resets when the route changes; and it logs
  rather than swallowing.

Also: `qa_provenance.py` now skips `*.test.jsx` / `*.test.js`. Those files paste
the fabricated code in on purpose as fixtures, so scanning them would make the
gate fail on its own regression tests. A new provenance test asserts the
components are still scanned and their tests are not.
Files: frontend/package.json, frontend/package-lock.json,
frontend/vite.config.js, frontend/vitest.setup.js (new),
frontend/src/components/Charts/ScoreRadar.jsx (new),
frontend/src/components/Charts/ScoreRadar.test.jsx (new),
frontend/src/components/CareerPredictionRow.jsx (new),
frontend/src/components/CareerPredictionRow.test.jsx (new),
frontend/src/components/ErrorBoundary.test.jsx (new),
frontend/src/pages/Analysis.jsx, frontend/src/pages/AILab.jsx,
backend/scripts/qa_provenance.py, backend/tests/test_provenance.py,
.github/workflows/ci.yml, README.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 113 passed in 10.88s;
`cd frontend && npm test` -> 24 passed (3 files); `npm run build` -> built in
3.21s; `npx eslint src` clean; `qa_provenance.py` -> OK.
The two regressions were re-introduced locally to prove the tests catch them
rather than merely pass: with the old radar logic restored, 8 of 9 ScoreRadar
tests fail; with the confidence conversion removed, 4 of 8 fail. Both files were
restored from the copies taken before the experiment.
One test needed care worth recording: a component that throws only on its first
render recovers on its own, because React re-attempts a failed render — so that
test would have passed with the boundary doing nothing. The throwing is now
controlled by the test instead.
Commit: 9d4c44f

## Task 15 — Rename leftovers and config drift — DONE
Pass: 2  Time: 06:36
What changed: Three separate drifts, all fixed toward one value each.
Database name: the local default was `smart_resume_db` in `config.py`, both
`.env.example` files and `alembic.ini`, while both compose files create
`smart_resume` — so `alembic upgrade head` run from the host connected to a
database that does not exist. Standardised on `smart_resume`, not on a nicer
`talentgraph`: Postgres only honours `POSTGRES_DB` on an empty volume, so
renaming it would leave the existing volume holding a database the app no longer
asks for. Same reasoning keeps the role `sra_user`, which DECISIONS.md had
already recorded as a functional identifier rather than the flagged brand
string. While there, the host-facing examples were corrected to the ports compose
actually publishes (postgres 5434, redis 6381 — the previous 5432/6379 would
also have failed), and the root `.env.example` gained `POSTGRES_DB` /
`POSTGRES_USER` / `POSTGRES_PASSWORD`, because `docker-compose.prod.yml` has no
default for the password and will not start without it.
Container names: `sra-*` -> `talentgraph-*` in both compose files, and the CI
image tags and check containers renamed to match.
Deleted `README_LEGACY.md`, `PROMPT-v1.md`, `build-v1.md`, `DECISIONS-v1.md`,
`answer-this-v1.md`. Two references would have dangled and were fixed:
`DECISIONS.md` had a markdown link to `DECISIONS-v1.md`, and
`PROJECT_RECOVERY.md` told a future reader to open `build-v1.md`. Historical
prose that merely mentions the files in the past tense was left alone, except
`BUILD_LOG.md`'s claim that `README_LEGACY.md` was "kept", which now says it was
removed later.
Files: backend/app/config.py, backend/.env.example, backend/alembic.ini,
.env.example, docker-compose.yml, docker-compose.prod.yml,
.github/workflows/ci.yml, README.md, DECISIONS.md, BUILD_LOG.md,
PROJECT_RECOVERY.md, and the five deletions
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 113 passed in 12.55s;
`cd frontend && npm test` -> 24 passed; `qa_provenance.py` -> OK; all three YAML
files parse. Docker is not running here, so the renamed containers and the
corrected DSN could not be exercised against a live stack; `grep smart_resume_db`
across the repo now returns nothing outside the audit documents.
Commit: efd15b7

## Task 16 — Fix the lying docs — DONE
Pass: 2  Time: 06:39
What changed: Went through both files claim by claim against the code.
`BUILD_LOG.md` is a dated append-only log, so the corrections are inline notes
rather than edits — silently rewriting the record of what was believed at the
time would be its own fabrication. Five claims did not hold:
- "Score Radar / Key Impact Map: fed by `/analysis/result` which qa_e2e
  confirmed returns real component scores" — the API returned them; the radar
  did not read them. Verifying the endpoint was not verifying the panel, and
  that is exactly how the bug survived a QA pass that was looking for it.
- "AI Lab: replaced fake step animation with REAL per-agent timings ... (commit
  1615111)" — only the second half happened. `git show 1615111 --
  frontend/src/pages/AILab.jsx` touches neither `setInterval` nor `activeStep`;
  the commit message said it removed the animation and it did not.
- "Fabrication removed from the UI" — not true when written.
- "2819 edges, avg degree 8.0" — the committed `skill_graph.json` holds 5692
  directed adjacency entries over 712 nodes, i.e. 3952 unique undirected edges.
  The average degree does round to 8.0; the edge count matches neither
  convention. The artifacts have been regenerated since, so it may have been
  true once.
- "92% of skills resolve to the ontology" — 170 of 175 across the 20 personas
  resolve through `store.resolve_skill`: 97%.
`RELEASE_NOTES.md` describes the current release, so it was edited directly: the
AI Lab line now claims only what that pass actually did; a new section records
what the overnight pass fixed and why; the adversarial fixture list includes
`keyword_stuffed`; the test counts are current (113 backend + 24 frontend); the
still-hardcoded `conversion_rate` of 30.0 is listed under known limitations; the
unqualified "No fabricated data, no fake metrics" is removed until task 17 makes
it true; and the verification section now separates the recovery pass's browser
verification from the overnight pass, which had no Docker daemon.
Also added a staleness banner to `STATE_OF_TRUTH.md`, which is a dated snapshot
still quoting 57 tests and still asserting the two panels were clean.
Files: BUILD_LOG.md, RELEASE_NOTES.md, STATE_OF_TRUTH.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 113 passed in 11.44s.
The numeric claims were re-derived from the committed artifacts, not taken on
trust: 712 skills, 82 roles, 20 synthetic personas and 20 rendered PDFs all
check out; the edge count and the resolution rate did not.
Commit: c9e4ede

## Task 17 — Honest operator metrics — DONE
Pass: 2  Time: 06:43
What changed: Two numbers, handled differently because they are different kinds
of number.
`conversion_rate` was `30.0,  # placeholder — expand later` — a literal invented
figure served from an analytics endpoint. It is computable, so it is now
computed: distinct owners of an analysed résumé over all registered users, one
decimal, and 0.0 when there are no users rather than a guess. A conversion rate
is meaningless without a definition, so the response carries
`conversion_rate_basis` stating it in words, and the schema field descriptions
say the same.
The LLM cost genuinely cannot be computed here — no token usage is recorded —
so it is labelled instead of faked. The rate moved out of the service into
`settings.LLM_COST_PER_ANALYSIS_USD` (documented as an assumption, not a
measurement), the payload gained `is_estimate: true` and a `basis` string
spelling out the assumption and the arithmetic, and the operator console now
shows an amber "Estimate" badge beside the figure and prints the basis under the
table. Under TESTING the LLM is mocked and the basis says the cost is 0 because
no calls are made.
While in the same function: `overall_success_rate` summed
`int(success_rate * runs / 100)` across agents — re-deriving a count from an
already-rounded percentage, which silently loses runs. It now sums the raw
counters.
Files: backend/app/services/admin_service.py, backend/app/config.py,
backend/app/schemas/analysis.py, frontend/src/pages/AdminDashboard.jsx,
backend/tests/test_integration_api.py, RELEASE_NOTES.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 114 passed in 15.38s
(113 + 1 new); `cd frontend && npm test` -> 24 passed; `npm run build` -> built
in 2.42s; `npx eslint src` clean; `qa_provenance.py` -> OK. The new integration
test registers a user, has them upload and analyse, and asserts the rate moves
and equals the ratio recomputed independently from the database — so it would
fail against any constant.
Noted, not touched: `admin_service.py` carries five pre-existing unused imports
(`datetime`, `timezone`, `UUID`, `extract`, `UserResponse`). They are ruff
errors but predate this work.
Commit: f982f7f

## Task 18 — /analysis/run returns the wrong status — DONE
Pass: 2  Time: 06:45
What changed: Took the 200 branch, as the queue recommends. The endpoint
answered `202 Accepted` and documented "the pipeline runs as a background task;
this endpoint returns immediately" — but a `BackgroundTasks` was injected and
never used, and `service.analyze` was awaited inline, so the response was only
written after the work had finished. It now returns 200 with the completed
record, the unused `BackgroundTasks` and its import are gone, and the OpenAPI
description states plainly that the call is synchronous and holds the request
open. It also records what the endpoint used to claim, so anyone who wrote a
poller against the 202 can see why it never observed a transition. Added 403 and
404 to the documented responses, which the service already raised.
The axios timeout mattered here: the client's 30s default would have failed a
request the server was still serving. `runAnalysis` now passes 120s for this one
call, matching `proxy_read_timeout 120s` in `frontend/nginx.conf`, so the
browser and the proxy give up at the same moment.
`CODEBASE_MAP.md` said `(202)`; corrected. `scripts/qa_e2e.py` already accepted
200, so it needed no change.
Files: backend/app/routers/analysis.py, frontend/src/api/analysis.js,
backend/tests/test_integration_api.py, CODEBASE_MAP.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 114 passed in 19.18s;
`cd frontend && npm test` -> 24 passed; `npm run build` -> built in 5.42s;
`npx eslint src` clean; ruff clean on the router; `qa_provenance.py` -> OK. The
two integration tests that exercise `/analysis/run` were tightened from
`in (200, 202)` to `== 200`.
Commit: 5021c62

## Task 19 — Onwards — DONE (one pass)
Pass: 2  Time: 06:49
What changed: The three things task 19 names, and nothing invented beyond them.

Tightened the provenance check:
- New rule **R5 hardcoded-value-prop** — a numeric literal passed to a
  value-bearing JSX prop (`<ScoreCard value={82} />`). That is the same claim R2
  catches as an object key, made through a prop instead; it is the shape the
  radar would have taken had it been a component from the start. Writing the
  rule surfaced its own false positive: `width` is a data-driven CSS percentage
  as an object key but a pixel dimension as a JSX prop, and the first version
  flagged `<YAxis width={110} />`. The fix was to narrow the rule, not to
  allowlist the code — a checker that needs exemptions for correct code trains
  people to add exemptions. Both halves are now tested.
- **R3** also reads string literals inside JSX expression containers, so
  `{'35%'}` is caught where `>35%<` already was.
- Fixed a real gap in **R2**: `{ value: 50 }` on a single line left a trailing
  brace on the captured expression, so a bare hardcoded literal slipped through.

Extended the grounding harness with two invariants the content-sufficiency gate
structurally cannot express, because both inputs *are* résumés:
- **Repetition buys nothing.** New `stuffed_resume` fixture: the sparse résumé
  with "Python" repeated forty times. Asserted that the skill is reported once
  and that neither score exceeds the sparse résumé's. Verified against the real
  pipeline: identical skills and identical 32/55 either way.
- **Determinism.** Two runs over the same bytes must agree exactly on skills,
  both scores, adjacency and trajectory. The v1 UI generated skill proficiency
  with `65 + Math.random() * 30`; this pins the other end, so any number a user
  sees is a property of their résumé and not of when they clicked.

Raised coverage where a number could drift silently: `promotion_ready` now ships
the `threshold_pct` it actually used, and the workforce dashboard renders that
instead of the hardcoded string "top next-role readiness >= 70%". The label was
correct today — `PROMOTION_THRESHOLD` is 0.70 — and would have quietly become
false the first time anyone retuned it. A test asserts the shipped threshold
matches the constant and that every listed person clears it.
Files: backend/scripts/qa_provenance.py, backend/tests/test_provenance.py,
backend/tests/qa_fixtures.py, backend/tests/test_grounding.py,
backend/app/services/workforce_service.py, backend/tests/test_workforce.py,
frontend/src/pages/WorkforceDashboard.jsx, README.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 122 passed in 8.93s
(114 + 5 provenance + 2 grounding + 1 workforce); `qa_provenance.py` -> OK;
`cd frontend && npm test` -> 24 passed; `npm run build` -> built in 1.75s;
`npx eslint src` clean. ruff on the touched files is clean; the one remaining
ruff error in `tests/` (`test_explain_fairness.py:49` unused `contributors`)
predates this run and was left alone.
Stopping here rather than inventing further work, as the queue asks.
Commit: a69d59c

## Task 19 — Onwards (pass 2) — DONE
Pass: 3  Time: 07:12
What changed: Closed a structural hole in the provenance gate. R1-R5 read only
the frontend, so they are blind by construction to the other way a fabricated
number reaches a user — being *served* as one. Task 17's `conversion_rate=30.0`
rendered through `{stats.conversion_rate}%`, a template with nothing wrong with
it; the gate would have passed that build. Task 17 was fixed by hand and nothing
prevented its return.

New rule **R6 served-literal-metric**, an AST pass over `backend/app/`: a numeric
literal bound to a measurement-named key, local or keyword argument inside a
function body. Literals in branches count — `0.0 if testing else 0.0002` is where
the cost estimate hid. Exempt: zero (says "none"), anything read from a name,
call or attribute (sourced by definition), and policy knobs, because a threshold
is an operator's input, not a claim about a person.

Writing it produced the pass's one real finding, and it was in the rule itself:
matching policy names by substring made `con*version*_rate` read as a version
field, so the first draft silently exempted the exact number it was written to
catch, while reporting a clean scan. Names are now matched by identifier segment
(snake_case and camelCase), and `test_segments_not_substrings` pins it. This is
the failure mode a checker has that a test does not — it can be vacuous and look
green — so R6 was validated in both directions before being wired in: run against
`git show f982f7f~1`, it flags both numbers task 17 fixed; run against today's
tree, zero hits and therefore zero allowlist entries.

Scope is all of `backend/app/` rather than just services/routers: the whole tree
came back clean, so the broader scope costs no exemptions.

Docs corrected to match, per task 16's rule: README, RELEASE_NOTES and the CI job
comment all described the gate as frontend-only, which this change made false.
Files: backend/scripts/qa_provenance.py, backend/tests/test_provenance.py,
.github/workflows/ci.yml, README.md, RELEASE_NOTES.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 131 passed in 8.65s
(122 + 9 R6 tests); `qa_provenance.py` -> OK, 92 source files (34 frontend + 58
backend, up from 35); `cd frontend && npm run build` -> built in 2.02s; ruff
clean on both touched files; `ci.yml` parses under yaml.safe_load.
Noted, not touched (pre-existing, outside this task): ruff reports 19 unused
imports/variables in `backend/app`, including `skill_analyzer_agent.py:168`
`present_in_jd` and `auth.py:51` `user`. Both are dead assignments, not honesty
bugs — neither reaches a payload.
Commit: 1b46efb

## Task 19 — Onwards (pass 3) — DONE
Pass: 4  Time: 07:15
What changed: The gate's remaining structural hole, and the bug that found.

**Tightened the check.** R6 reads function bodies, so it never saw the *other*
place task 17's invented number lived. `git show 3287d90` has
`conversion_rate: float = 30.0` on `AdminAnalyticsResponse` itself: the service
passed 30.0 and the response model defaulted to it, and deleting either copy
alone still serves 30.0. Task 17 fixed both by hand; the gate written afterwards
learned only one, so half that fix stood on trust.
- New rule **R7 schema-default-metric** — a measurement-named field on a served
  model with a non-zero numeric default. A default is what a user gets when
  nothing measured, and an unset field and a field at its default serialise
  identically. Read however the default is written: `= 30.0`, `Field(30.0)` and
  `Field(default=30.0)` are one declaration, and this codebase already writes
  the third, so reading only the bare form would have been one keyword from
  useless. Exempt: zero; `default_factory` and required fields, which supply no
  number; the policy-knob names R6 exempts; and settings classes, whose every
  field is an operator input read from the environment — that is where the
  openly-labelled `LLM_COST_PER_ANALYSIS_USD` lives.
- Fixed a real gap in R6: `_named_values` handled `Assign` but not `AnnAssign`,
  so writing a type on a local (`conversion_rate: float = 30.0`) walked past the
  rule. One word.
- Validated in both directions before wiring in, per the pass-2 standard: run
  against `git show 3287d90` it flags the shipped default; run against f982f7f
  and today's tree, zero hits and zero allowlist entries.

**Extended the grounding harness, and it found something.** The non-résumé test
asserted two of the eight numeric fields on `AnalysisResponse`; the other six
were never checked and a ninth would not have been either. The new test reads
the field list off the schema, so the contract covers fields nobody remembered
to write down — the dynamic twin of R7.

It failed on first run. `ai_confidence` is **1.0** for a recipe uploaded as a
résumé. The number is real — `succeeded_agents / total_agents` — but it shipped
to the user as a KPI card labelled **"AI Confidence"**, beside zero skills and
zero scores. Every agent completed, having honestly extracted nothing, and the
UI read that as the AI being 100% certain. This is the one shape R1-R7 cannot
catch by construction: the source is genuine, the *label* is the claim. The
number was left alone and the label corrected to "Pipeline Completed", with the
unit and the meaning named at the computation and in the column comment so it
cannot drift back. Also fixed `a.ai_confidence ? … : 'N/A'`, which rendered a
measured zero — no agent completed — as missing data.

The test excludes `ai_confidence` by name with a written reason rather than by a
rule, so adding a field cannot quietly widen the exception, and asserts the
excluded field still is what the exclusion says it is.

Docs corrected to match, per task 16: README claimed "six shapes" and did not
mention that a labelled number can lie with an honest source.
Files: backend/scripts/qa_provenance.py, backend/tests/test_provenance.py,
backend/tests/test_integration_api.py, backend/app/agents/pipeline.py,
backend/app/models/analysis.py, frontend/src/pages/Analysis.jsx, README.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 140 passed in 13.37s
(131 + 8 R6/R7 + 1 grounding); `qa_provenance.py` -> OK, 92 source files, 0
allowlist entries; `cd frontend && npm test` -> 24 passed; `npm run build` ->
built in 3.06s; `npx eslint src` clean; ruff clean on all touched files;
`ci.yml` parses under yaml.safe_load.
No migration touched: the `ai_confidence` column comment is model-level and
appears in no applied revision (001 declares the column without one).
Commit: 0748b77

## Task 19 — Onwards (pass 4) — DONE
Pass: 5  Time: 07:22
What changed: Audited the rest of the UI for the class pass 3 turned up — a
number with an honest source and a label that overstates it — and found task 1's
bug alive in the component next to the one task 1 fixed.

`Dashboard` renders `ScoreRadar` and `ScoreBreakdownChart` side by side in the
same grid, from the same `career_predictions.component_scores` object, and they
disagreed about what a missing key means. The radar declines to plot it (task
1). The breakdown mapped over all five known keys through
`pctOf(comp[k], max)` — and `Math.round(((Number(undefined) || 0) / 25) * 100)`
is 0 — so a component the analysis never recorded rendered as a bar reading
"0%". The component then compounded it: an empty `scores` array fell back to
`defaultScores`, five labelled bars at 0%.

Reachable, not hypothetical. `graph.py:130` only fills `component_scores` when
the ATS agent succeeds, so an agent failure leaves it `{}` while the content is
sufficient and `hasResult` stays true. In that state the radar said "No
component scores available" and the chart beside it reported zero on five
dimensions.

A labelled zero is not an empty state. "Objectives 0%" says a dimension was
measured and came out at zero; that is a different claim from having no
component scores, and it is the claim the radar was rewritten to stop making.
Fixed both ends: the Dashboard maps only keys present in the payload, and the
chart renders the radar's explicit empty state instead of substituting zeros.

Why no new rule for it: R2 and R5 exempt zero on purpose, because a measured
zero is the honest value for a non-résumé, and a rule that stopped exempting it
would fire on every correct empty state in the app. The distinction here is
absent-vs-zero, which is a property of the call site rather than of the
literal — so the defence is the component test, not the gate. Five tests pin the
contract, including that a genuinely measured 0 still renders as a bar.

The rest of the audit was clean: the admin cards, the operator console and the
AI Lab component labels all name the field they render
(`total_applications` -> "Total Applications", `success_rate` -> "Success"), and
the pipeline-health card already says "pipeline", which is what it measures.
Files: frontend/src/pages/Dashboard.jsx,
frontend/src/components/Charts/ScoreBreakdownChart.jsx,
frontend/src/components/Charts/ScoreBreakdownChart.test.jsx
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 140 passed in 14.02s;
`qa_provenance.py` -> OK, 92 source files, 0 allowlist entries;
`cd frontend && npm test` -> 29 passed in 4 files (24 + 5); `npm run build` ->
built in 3.03s; `npx eslint src` clean.
Commit: ea59828

## Task 19 — Onwards (pass 5) — DONE
Pass: 6  Time: 07:31
What changed: Closed the gap left by pass 3's own fix, and swept the rest of the
UI for the same defect class.

Pass 3 found the pipeline metric shipping as "AI Confidence" and relabelled it.
That fix had a backend test asserting `ai_confidence == 1.0` for a non-résumé
with the reason written down — but nothing pinned the *label*, which was the
actual defect. Extracted `buildKpis(analysis)` as a pure exported function,
matching the pattern the earlier fixes established here (`buildRadarData` in
ScoreRadar, `confidencePercent` in CareerPredictionRow), and tested the
contract: the pipeline metric is never labelled a confidence, the fraction
converts at the render boundary, and a measured 0 renders "0%" while an absent
field renders "N/A".

Verified the guard is not vacuous rather than assuming it: restoring the old
label fails four of the five tests. A checker that can be green for the wrong
reason is the failure mode this project keeps rediscovering.

Swept the rest of the frontend for the absent-rendered-as-zero signature that
produced both of tonight's findings — every `?? 0` and `Number(x) || 0` feeding
a displayed value. Clean: `CareerTrajectory`'s `readiness ?? 0` and
`WhyPanel`'s `value ?? 0` are defensive on fields the backend always emits
(`trajectory.py:140` and `explain.py:107` both set them unconditionally, and
`_empty_role()` sets an honest 0.0), and the remaining hits are counts, where
zero is the true value. Left alone deliberately — a defensive `?? 0` on a
guaranteed field claims nothing.

Also audited every user-visible metric label against its source, which is what
turned up the ScoreBreakdown bug in pass 4. The admin cards, operator console
and AI Lab component labels all name the field they render.
Files: frontend/src/pages/Analysis.jsx, frontend/src/pages/Analysis.test.jsx
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 140 passed in 9.39s;
`qa_provenance.py` -> OK, 92 source files, 0 allowlist entries;
`cd frontend && npm test` -> 34 passed in 5 files (29 + 5); `npm run build` ->
built in 2.26s; `npx eslint src` clean.
Stopping the task-19 loop here. Three passes tonight each found something real
(R7's schema defaults, the mislabelled confidence, the zeroed component
scores); the fourth sweep came back clean, which is the signal to stop rather
than to keep looking.
Commit: e8b76f2

## Task 19 — Onwards (pass 6) — DONE
Pass: 7  Time: 07:31
What changed: Pass 5 stopped on a clean sweep. Re-probed rather than taking that
as settled, and the first hypothesis was wrong in a useful way.

Suspected `_get_conversion_rate` was untested — it is not; task 12 covers it
properly (`test_conversion_rate_is_counted_not_invented` asserts the real ratio,
the basis string and the 0-100 bound). Checked instead of assuming, which is the
point.

The real finding was one line down. The operator console's **`avg_pipeline_ms`**
summed the per-agent `execution_ms` out of `agent_pipeline_log` and divided by
the number of runs, rendered as "avg N ms/analysis". That is not a duration:
- Five of the ten graph nodes record no time at all — `skill_intelligence_agent`,
  `career_trajectory_agent`, `transparency_agent`, `learning_agent` and
  `aggregator` build their log entries by hand (`graph.py:142,182,190,236`) and
  carry no `execution_ms`.
- `career` and `transparency` are both successors of `skill_intelligence` and
  both predecessors of `learning_path`, so LangGraph runs them in one superstep,
  concurrently.

So the sum is neither the wall clock nor the total agent work, and the numerator
covers half the pipeline while the denominator counts whole runs. Measured, not
assumed: ran the real pipeline over the `strong_resume` fixture and it reported
68.0 ms against an actual 91.4 — a 26% understatement, in the direction that
flatters the system.

Same class as pass 3's "AI Confidence": every `execution_ms` in that sum is a
genuine perf_counter measurement. The source is honest; the label is the claim.

The correct number already existed and was being thrown away — `AgentPipeline.run`
brackets the whole run with perf_counter into `total_execution_ms`, which was
logged at `analysis_service.py:159` and never persisted. So the fix reports the
measurement instead of reconstructing a worse one:
- New **additive** migration `003_pipeline_duration` — one nullable `pipeline_ms`
  column on `analysis_results`. 001 and 002 untouched. Pre-003 rows stay NULL
  deliberately: those analyses were never timed, and NULL says so where 0.0 would
  claim they were instant.
- `avg_pipeline_ms` is now `avg()` over that column, and ships `timed_analyses`
  beside it — an average over a subset presented as covering everything is the
  same defect in a new place, so the count travels with the number (the
  `threshold_pct` precedent from pass 2). It is `None`, never `0`, when nothing
  has been timed; the card renders "no analyses timed yet" rather than a number.
- Per-agent `avg_ms` was already correct (divides by `ms_n`, the count that
  reported) and is unchanged.

Verified the guard is not vacuous rather than assuming it, per the standard this
task set: the test asserts the old formula yields a strictly smaller number than
the new one on real data, so if the two ever coincide the assertion has stopped
distinguishing anything. Second test blanks the durations to reproduce a pre-003
row and pins that untimed runs are excluded, not counted as 0 ms.

Migration proved to execute, not merely parse: ran `upgrade()` through a real
alembic `MigrationContext` against a throwaway pre-003 SQLite table — column
arrives nullable, the existing row keeps its data, and its `pipeline_ms` is NULL.
Docker is not running, so Postgres was tried once and skipped as the rules allow;
nothing here needs it, and CI runs this same suite against `postgres:15`.

Docs corrected to match, per task 16: RELEASE_NOTES claimed pipeline health had
"real per-agent timings" without saying half the nodes report none.
Files: backend/alembic/versions/003_pipeline_duration.py,
backend/app/models/analysis.py, backend/app/services/analysis_service.py,
backend/app/services/admin_service.py, backend/tests/test_integration_api.py,
frontend/src/pages/AdminDashboard.jsx, RELEASE_NOTES.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 142 passed in 25.89s
(140 + 2); `qa_provenance.py` -> OK, 92 source files, 0 allowlist entries;
`alembic history` -> 003 is head off 002; `cd frontend && npm test` -> 34 passed
in 5 files; `npm run build` -> built in 5.31s; `npx eslint src` clean. ruff on the
touched files reports only the 5 unused imports in `admin_service.py` that were
there before this change (identical count against `git stash`) — pre-existing,
left alone.
Commit: d41fce2

## Task 19 — Onwards (pass 7) — DONE
Pass: 8  Time: 07:36
What changed: Probed the one major surface tonight's passes had not touched —
the career trajectory engine — and found the sharpest instance of the project's
own defect yet.

`infer_current_role` scored all 82 roles, sorted by blend, and returned
`scored[0]` unconditionally. There was no floor. Measured, not assumed:

    next_roles(["Cooking", "Baking"])
    -> current_role "Backend Engineer", readiness 0.0
       next: Senior Backend Engineer 0.0, Platform Engineer 0.0,
             Engineering Manager 0.0

`readiness` is 0.0 exactly when neither `present_core` nor `adjacent_core` has a
single entry — not one core skill of that role is held, or even graph-adjacent
to a held skill. So every score tied at 0.0, and Python's stable sort broke the
tie by catalogue order: "Backend Engineer" is the **first object in roles.json**.
The UI rendered it under the heading "Best-fit current role", beside "0% match",
above three role cards each with a `~24 mo` horizon badge and a list of missing
skills. A baker was told they are a backend engineer because of an array index.

This is a shape none of R1-R7 can catch by construction. Every number in that
payload is honestly computed and honestly displayed; 0.0 really is the
readiness. The fabrication is the *role name*, which is a string, and the
claim is carried by naming it at all. Nearest precedent is pass 3's "AI
Confidence" — honest source, lying label — except here the label is fine and the
subject is invented.

`_empty_role()` already existed for exactly this and was wired to only one of
the two ways to reach it (`held` empty). The fix routes the second way there
too: candidates are filtered to `readiness > 0.0` before ranking, and
`_empty_role` takes the reason so the payload says which zero it is. The whole
trajectory collapses with it — `current_role` "" means `typical_next` is empty,
so the `or title in typical_next` bypass admits nothing and `READINESS_FLOOR`
(0.45) excludes the rest.

Filtering rather than gating on `scored[0]` matters because of `recent_title`:
it contributes `TITLE_WEIGHT` (0.5) of the blend, so an exact title match
outranks every genuine fit. Checking only the winner's readiness would have let
a typed string resurrect a zero-readiness role, and would also have wrongly
blanked a real fit that a title match happened to outrank. A title the user
typed is not evidence about their skills. Both directions are tested.

Frontend: the fix made an unreachable empty state reachable, and its hardcoded
copy was the wrong story — "Add some skills above" is addressed to someone who
just supplied skills, since `load()` returns early without them. Extracted
`noRoleMessage(data)` (the `buildRadarData` / `confidencePercent` / `buildKpis`
pattern) to quote `current_readiness.explainability.method`. An empty state has
no more right to invent its explanation than a chart has to invent its numbers.

Verified the guard is not vacuous rather than assuming it, per the standard this
task set: reverted `trajectory.py` alone and re-ran — 3 of the 4 new tests fail.
The fourth is the deliberate vacuity guard: it asserts all 82 roles really do
score 0.0 for the fixture, so the other two cannot pass by the input being
rejected somewhere earlier.

Considered and deliberately left alone: `next_roles` still admits a
0.0-readiness role via `title in typical_next` (`["Excel"]` lists Data Engineer
at 0%). That one has a source — the catalogue's `typical_next_roles` edge — and
its readiness is displayed. Changing it is a product decision about what to
recommend, not an honesty fix, and this queue says prefer stopping over
inventing work.
Files: backend/app/talent/trajectory.py, backend/tests/test_trajectory.py,
frontend/src/pages/CareerTrajectory.jsx,
frontend/src/pages/CareerTrajectory.test.jsx, README.md
Verify: `cd backend && .venv/bin/python -m pytest -q` -> 146 passed in 24.01s
(142 + 4); `qa_provenance.py` -> OK, 92 source files, 0 allowlist entries;
`cd frontend && npm test` -> 38 passed in 6 files (34 + 4); `npm run build` ->
built in 5.67s; `npx eslint src` clean; ruff clean on both touched Python files.
Commit: 306b7bd
