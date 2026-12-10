---
name: verify-test-viewer
description: Prove test-viewer behavior end to end on the live stack (Next.js UI, FastAPI, Postgres).
---

# Verify test-viewer

Project-local verification skill for the JUnit XML test-run viewer. It
launches the real three-service stack, drives the HTTP API and the browser
UI the way a user does, and captures evidence. Written for an agent working
in this repo.

## Layout (what you are driving)

- **Web** — Next.js 16 dev server on the host, port 3000 or 3003. Not in
  compose. The browser calls FastAPI directly (no BFF).
- **API** — FastAPI in Docker (`test-viewer-api`), :8000. Fails fast at boot
  without the DB.
- **DB** — Postgres 17 in Docker (`test-viewer-db`), host :5500, database
  `test_viewer` (the DB name defaults to the user; connection facts in
  `.env`). Schema comes from `schema.sql` via the image's init scripts —
  first boot on an empty volume only.
- Compose project `test-viewer` (this repo's docker-compose.yml).
- CORS allows browser origins localhost:3000 and :3003 only — drive the UI
  from those two.

## Launch

In order (each layer gates the next):

1. DB — `docker compose up -d db`. Ready when
   `docker inspect -f '{{.State.Health.Status}}' test-viewer-db` prints
   `healthy`.
2. API — `docker compose up -d api`. Ready when
   `curl -sf http://localhost:8000/health` prints `{"status":"ok"}`.
3. Web — check first: `lsof -nP -iTCP:3000 -iTCP:3003 -sTCP:LISTEN`. If a
   next-server already answers on 3000 or 3003, reuse it — never start a
   second dev server and never kill one you did not start. Otherwise run
   `npm run dev -- -p 3003` in the background (3003 sidesteps the Docker
   proxy that holds 3000) and wait until
   `curl -s http://localhost:3003/ | grep -q 'All test runs'`.

Seed data is manual and destructive to uploads:
`docker exec -i test-viewer-db psql -U test_viewer -d test_viewer < db/seed.sql`
TRUNCATEs all runs, then inserts 47 deterministic ones. `example_uploads/`
holds one uploadable JUnit XML per seeded run (regenerate with
`api/.venv/bin/python db/make_example_uploads.py` after seed edits).
Run 1 "main #1482"
is the canonical mixed run: 4 suites, 14 tests = 10 passed / 2 failed /
1 error / 1 skipped.

## Doctor

`bash .agents/skills/verify-test-viewer/scripts/doctor.sh` — read-only.
Checks: db container healthy, `/health` ok, list endpoint answers with a
total, a dev server serves the list page. Exit 0 = worth driving. Run it
first whenever anything looks off.

## Drive

Two surfaces. A UI claim needs the UI surface; the API surface proves
contracts and side effects.

### HTTP (curl) — contract and side effects

```bash
# list — flat envelope {runs,page,per_page,total}; page clamps to the last
# page; per_page strictly 1..100 (else 422)
curl -s 'http://localhost:8000/api/testruns?page=1&per_page=10'
# detail — same header, suite count swapped for the suites array
curl -s http://localhost:8000/api/testruns/1
# missing run
curl -s http://localhost:8000/api/testruns/999999   # {"detail":"test run not found"}
# upload — multipart; one or more .xml parts or exactly one .zip, optional name field
bash .agents/skills/verify-test-viewer/scripts/make-fixture.sh /tmp/probe.xml
bash .agents/skills/verify-test-viewer/scripts/upload-probe.sh /tmp/probe.xml "verify-probe"
```

Every upload validation failure is the same 400 body:
`{"status":400,"errors":[{"message":...}]}` — no 413, no 422.

Serialization to assert against: timestamps UTC ISO-8601 with a literal
`Z`; durations rounded to 3 decimals; `result` lowercase
(`passed|failed|error|skipped`); `failure` is a single object (first
error-kind fault, else first failure-kind, else null); aggregates are
recomputed from rows, never from XML count attributes.

### Browser UI — user paths

Drive with the CDP browser tooling (new_tab / goto_url / js / click_at_xy),
in an isolated named session.

List page `http://localhost:3003/`:

- `h1` = "All test runs"; each run card links to `/runs/{id}` and shows a
  verdict badge ("✓ PASSED" / "✕ FAILED"), a proportion bar
  (`role=img` with aria-label "N passed, M failed, ..."), stat pairs
  Tests/Passed/Failed/Errors/Skipped/Suites/Duration, and "Host: ..." when
  the run has one;
- footer `[role=status]` reads "Showing 1–10 of 47 runs";
- pagination `nav[aria-label="Pagination"]` with text buttons
  Previous/Next; page state lives in the URL (`/?page=N`, page 1 → `/`).

Detail page `http://localhost:3003/runs/{id}` (client-fetched — the SSR
HTML only contains the skeleton, so assert after load; in the headless CDP
browser a hard full-page load can stay blank — load `/` first and click
the run-card link instead):

- back link "← All test runs"; `h1` "Test results"; subtitle
  "<name or (unnamed run)> · received <date>";
- verdict pill "✕ Run failed: 3 of 14 tests" (run 1) or
  "✓ Run passed: N of N tests";
- five stat-card buttons (`aria-pressed`) filter rows — Total tests /
  Passed / Failed / Errors / Skipped; picking one also opens suites that
  contain matching cases;
- search `input[aria-label="Search tests"]` filters by suite/test name and
  opens all suites; no matches → "No tests match this filter.";
- "Expand all" / "Collapse all" buttons;
- suite card header = `button[aria-expanded]` with suite name, count badges
  ("2 failed" — zero-count badges omitted), duration;
- case row = `button[aria-expanded]` labeled "✓ PASS <name>" / "✕ FAIL" /
  "! ERROR" / "– SKIP"; failed/error rows and their suites auto-open on
  load, skipped rows stay closed;
- expanded case body: class line, Failure/Error/Reason box (kind: type,
  message, trace in a `<pre>`), "system-out" / "system-err" log consoles;
- bad id (`/runs/999999`, `/runs/abc`) → "Test run not found" panel.

Upload modal (list page → button "Upload results"):

- dialog `[aria-labelledby="upload-title"]`, `h2` "Upload test run";
  closes via "Cancel" or `[aria-label="Close"]`; backdrop clicks are
  deliberately ignored;
- file input `input[aria-label="Choose test result files"]`
  (accept=".xml,.zip", multiple);
- staged file rows show "✓ Ready · N KB" or "✕ Unsupported type. Use .xml
  or .zip" / "✕ File is empty"; remove via `[aria-label="Remove <name>"]`;
- run-name input `input[placeholder="e.g. main #1482"]`;
- footer `[role=status]`: "No files selected" → "N ready" (mixed batches
  add ", M will be skipped") → "Uploading…"; Upload button disabled until
  at least one good file;
- success closes the modal and navigates to `/runs/{id}`.

**React inputs:** a fill helper that only sets `.value` leaves the page
inert — controlled components never see it. Set the value through the
native prototype setter, then dispatch an `input` event.
**File inputs:** no JS-settable value at all. Stage the fixture file in the
browser session's workspace, then set it via CDP (`DOM.getDocument` →
`DOM.querySelector` for the input → `DOM.setFileInputFiles` with the
absolute path), and read the staged-row state from the DOM before
submitting.
**Do not verify UI from screenshots** — vision_analyze fails through the
zai GLM backend (error 1210, text-only). Assert on DOM text and computed
styles instead.
**Stale dev-server cache:** after the app dir moves or the dev server on
a port is replaced, cache-enabled hard loads can stall forever on the SSR
skeleton with ZERO console errors (the browser replays stale Turbopack
chunks). `cdp('Network.setCacheDisabled', cacheDisabled=True)` before
loading — or `Network.clearBrowserCache` + reload — separates this from a
real regression.

## Evidence

Capture to `.agents/skills/verify-test-viewer/evidence/`, one file per
proof: curl response bodies, DOM assertion transcripts (selector →
expected → actual), SQL counts.

- HTTP proof: the response bodies (201 summary, list envelope, 400/404
  shapes).
- UI proof: the DOM assertions you ran, not screenshots.
- Side effects: verify in the DB and the list endpoint, not just the
  screen — after an upload,
  `docker exec test-viewer-db psql -U test_viewer -d test_viewer -c 'SELECT id, name FROM test_run ORDER BY id DESC LIMIT 1'`,
  then confirm the new id appears in `/api/testruns`.

Proof standards: exercise the real user path (a UI claim goes through the
modal, not just curl); capture the action and the resulting state; no
mocks — every service here is real.

## Isolation

The stack is shared and single-instance: one db container (fixed name), one
API container (fixed :8000), at most one dev server per port, one schema.
There is no per-run database knob — two concurrent verifications collide.

- Never `docker compose down -v` while any verification or the user's work
  is live — it wipes all runs and forces a schema rebuild. Rebuild only for
  `schema.sql` changes, and say so before doing it.
- Re-seeding wipes uploaded runs. Announce before re-seeding; prefer
  read-only drives on the seeded data.
- Do not start a second API container or a second dev server on the other
  port — CORS and every recipe here assume one API behind 3000/3003.
- Upload probes create real rows. Delete them when done
  (`scripts/cleanup-run.sh <id>`) or disclose the leftover ids in your
  summary.

## Cleanup

- Kill only what you started. A dev server you launched dies by its PID;
  compose services stop only if you started them (`docker compose stop api`,
  `docker compose stop db`). Never kill by process name.
- Probe rows: `scripts/cleanup-run.sh <id>` per id (children first — the FK
  has no cascade), or disclose the residue. Re-running `db/seed.sql` is the
  blunt alternative that also wipes everything else.
- Never delete the evidence directory. After teardown, confirm the evidence
  files still exist — cleanup that eats the proof fails the run.

## Helpers

All executable; runnable from anywhere.

- `scripts/doctor.sh` — the read-only launch check (exit 0 = go).
- `scripts/make-fixture.sh <path>.xml` — writes a 4-case JUnit fixture
  (2 pass, 1 fail, 1 skip) and prints the path.
- `scripts/upload-probe.sh <fixture.xml> [name]` — POSTs it to the API,
  prints the 201 body (extract `id` from it).
- `scripts/cleanup-run.sh <run_id>` — deletes one probe run, children
  first.

## Feature map

`features/README.md` indexes the mapped features with per-state drive
recipes: `runs-list.md`, `run-detail.md`, `upload.md`, `read-api.md`. A
proof that drives one convenient entry point is incomplete when the map
lists others.

## Known stale docs (verified 2026-12-09)

- DESIGN.md §11 says wiring the upload button into the list page is an open
  ticket — it already ships (`frontend/app/TestRunListPage.tsx`).
- README's Database section still describes a psycopg ConnectionPool; the
  code uses a SQLAlchemy engine with psycopg as driver.
