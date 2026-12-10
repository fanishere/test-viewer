# Feature: upload test run

The list page header's "Upload results" button opens a modal that stages
files, validates them client-side, POSTs multipart to
`POST /api/testruns/`, and navigates to the new run. Optional run-name
field overrides the XML's `testsuites@name`.

Server contract: one or more `.xml` parts OR exactly one `.zip` part,
never both; kind by filename extension (case-insensitive), declared
content-type ignored; total upload < 30 MB; zip uncompressed < 100 MB;
every validation failure is the same 400 body
`{"status":400,"errors":[{"message":...}]}`; all-or-nothing persistence;
201 body `{id, name, received_at, totals}`.

## Sub-features and states

- **Modal opens/closes** — button "Upload results" → dialog
  `[aria-labelledby="upload-title"]` (h2 "Upload test run"). Close via
  "Cancel" or the × (`aria-label="Close"`). Backdrop click deliberately
  does nothing (`onClose` ignores `backdropClick`).
- **Empty state** — footer `[role=status]` "No files selected", Upload
  disabled.
- **Staged XML** — row per file: "✓ Ready · N KB". Pass: row appears with
  green check text.
- **Unsupported extension** — "✕ Unsupported type. Use .xml or .zip" (red).
  Reach: stage a `.txt`. Pass: row flagged; it is excluded from submit;
  summary reads "0 ready, 1 will be skipped".
- **Empty file** — "✕ File is empty". Reach: `touch empty.xml`, stage it.
- **Oversize (client mirror)** — total ≥ 30 MB → summary is "Upload
  exceeds 30 MB limit." and Upload disables. Server enforces the same cap
  (400 with that message) and Starlette's part cap backs it.
- **Run name** — `input[placeholder="e.g. main #1482"]`. Pass: posted run
  carries the typed name; empty → name falls back to first
  `testsuites@name` (fixture: "verify-probe"); both absent → run is
  unnamed, list/detail render "(unnamed run)".
- **Success navigation** — Upload → footer "Uploading…" → modal closes →
  browser lands on `/runs/{id}` of the new run.
- **Server 400 rendered** — `role=alert` div inside the modal shows the
  server message. Reach: stage an XML file that is valid-by-extension but
  malformed XML (e.g. `<testsuite name="x"` unclosed); Upload. Pass:
  alert text contains the filename and line number from JUnitParseError.
  (Client-side validation cannot catch this — good cross-layer check.)
- **Zip upload** — stage a single `.zip` of xml files. Server skips
  `__MACOSX/` components and `.DS_Store` entries (component-wise match),
  rejects zips containing non-xml entries, empty-of-xml zips, corrupt
  zips — all as the uniform 400.
- **Mixed batch rejected** — zip + xml together (or two zips) → 400
  "Upload xml file or zip of xml files only." Reachable via curl, not the
  modal (the modal's accept filter steers to one kind).

## How to get to it (user POV)

List page → "Upload results" (top right).

## Driving it (browser)

File inputs have no JS-settable value. Stage the fixture inside the
browser session's workspace, then set it via CDP:

```python
# browser tool session
# 1. open the modal
js(`(() => { [...document.querySelectorAll('button')].find(b => b.textContent.includes('Upload results')).click(); return 'opened'; })()`)
# 2. set the file input via CDP (absolute path of the staged fixture):
#    cdp('DOM.getDocument') -> find nodeid for 'input[aria-label="Choose test result files"]'
#    cdp('DOM.setFileInputFiles', files=['/abs/path/probe.xml'], nodeId=<input nodeid>)
# 3. read staged state, fill the name input (native setter + input event),
#    click Upload, then confirm navigation to /runs/<id>
```

React-controlled text input (run name) needs the native setter + `input`
event — a plain value assignment never reaches React state.

## Driving it (HTTP)

```bash
bash .agents/skills/verify-test-viewer/scripts/make-fixture.sh /tmp/probe.xml
bash .agents/skills/verify-test-viewer/scripts/upload-probe.sh /tmp/probe.xml "verify-probe"
# -> {"id":N,...,"totals":{"tests":4,"passed":2,"failed":1,"errors":0,"skipped":1}}
```

Pass conditions after any upload path: `GET /api/testruns/{id}` matches the
201 totals; the DB has 1 run, 1 suite, 4 case rows;
`scripts/cleanup-run.sh <id>` removes them again.

## Gotchas

- The modal is wired into the list page already — DESIGN.md §11 claims
  otherwise and is stale.
- Assert modal closure by **visibility** (`el.offsetWidth > 0 &&
  el.offsetHeight > 0`), not existence: MUI keeps the closed dialog
  mounted but hidden, so the selector still matches after close.
- `[role="status"]` matches the page footer ("Showing N–M of T runs")
  before the dialog's own summary in DOM order — scope the query to the
  dialog element.
- `DOM.getDocument` defaults to depth 1 and misses the portaled file
  input — call it with `depth=-1` before `DOM.querySelector`.
- CORS: drives must come from localhost:3000 or :3003 (browser), or curl
  (no origin).
- Every 400 (validation AND parse) shares one body shape — assert on
  `errors[0].message`, not the status code.
- Cleanup after success paths: the new run is real data in the shared DB.
