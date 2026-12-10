# Feature: read API contract

`GET /api/testruns` (list) and `GET /api/testruns/{id}` (detail) are the
app's read surface; the UI consumes them but curl/CI uses them directly.
CORS allows GET + POST from localhost:3000/3003, no credentials.

## Sub-features and states

- **List envelope** — flat `{runs, page, per_page, total}`; per-run header
  `{id, name, received_at, totals{tests,passed,failed,errors,skipped},
  suites, duration_s, host}`. `suites` is a count here.
- **Detail = same header, suites as array** — each suite
  `{id, name, duration_seconds, tests[]}`; each test
  `{id, name, result, duration_seconds, failure, skip, system_out,
  system_err}`.
- **Pagination semantics** — page: missing/garbage/`< 1` → 1, past-end
  clamps to last page; per_page: strict 1..100 → else 422.
  ```bash
  curl -s 'http://localhost:8000/api/testruns?page=abc' | python3 -c 'import sys,json;print(json.load(sys.stdin)["page"])'   # 1
  curl -s 'http://localhost:8000/api/testruns?page=99999' | python3 -c 'import sys,json;print(json.load(sys.stdin)["page"])' # clamped
  curl -so /dev/null -w '%{http_code}' 'http://localhost:8000/api/testruns?per_page=0'   # 422
  ```
- **Empty list** — `{runs: [], total: 0}` when no data. Reachable only
  before seeding on a fresh volume; do not wipe shared data to reach it —
  verify via API tests (`api/tests/test_testruns_get_api.py`).
- **404 detail** — `{"detail": "test run not found"}`, exactly.
- **Serialization rules** — timestamps `...Z` (UTC ISO-8601); durations
  rounded to 3 decimals (no float artifacts like 33.373000000000005);
  result lowercase; `failure` single object (first error-kind fault, else
  first failure-kind, else null); `system_out`/`system_err` newline-joined
  string or null.
- **Aggregates from rows** — totals recomputed with SQL COUNT/SUM over
  stored rows; XML count attributes were never stored. Reach: upload the
  fixture with doctored count attributes (`tests="99"`) and confirm the
  API reports the true counts. Pass: totals ignore the lie.
- **Duration derivation** — rolled-up durations sum over case rows using
  `COALESCE(end_at − start_at, duration_s)`; all-untimed data → null.
  Reach: upload a fixture with no `time` attributes anywhere.
  Pass: `duration_s: null` and per-test `duration_seconds: null`.
- **Health** — `GET /health` → `{"status":"ok"}`.
- **Trailing-slash tolerance** — both `/api/testruns` and
  `/api/testruns/` answer 200 (registered directly, no 307).

## How to get to it (user POV)

Not a UI feature; drive with curl from the host. The base URL is fixed:
`http://localhost:8000` (compose port mapping).

## Driving it

Everything above is a curl one-liner against the seeded DB (47 runs; run 1
totals 14/10/2/1/1, duration 33.373).

## Gotchas

- The list page fetches with `per_page=10` — when asserting UI numbers
  against the API, use the same per_page.
- `name` can be null (never-empty-string): renders "(unnamed run)" in UI.
- CORS preflight only matters for the browser; curl ignores it.
