# Evidence: upload feature proof — 2026-12-09

End-to-end run of this skill's own instructions against the live stack
(db+api containers up 3h/8h, dev server :3003, seeded 47 runs). One mapped
feature driven: upload (UI modal path), plus its API/DB side effects.

## Doctor (read-only preflight)

```
ok   db    test-viewer-db healthy
ok   api   :8000 /health
ok   api   /api/testruns answers (total=47)
ok   web   :3003 serves the list page
exit 0
```

## List page (populated state)

- h1 "All test runs"; 10 run cards; footer "Showing 1–10 of 47 runs".
- Card 1: badge "✕ FAILED", link `/runs/1`, bar aria-label
  "10 passed, 2 failed, 1 errors, 1 skipped" — matches seed run 1 totals.

## Upload modal → CDP file staging → submit

- Button "Upload results" opens `[aria-labelledby="upload-title"]` with
  h2 "Upload test run", footer "No files selected", Upload disabled.
- Fixture probe.xml (4 cases: 2 pass / 1 fail / 1 skip) staged via CDP
  `DOM.setFileInputFiles` on `input[aria-label="Choose test result files"]`:
  row "probe.xml" + "✓ Ready · 1 KB", summary "1 ready", Upload enabled.
- Run name set through the native value setter + `input` event:
  "verify-probe-1209" (plain value assignment does not reach React state).
- Submit → navigation to **/runs/48**.

## New run detail page (client-fetched assertions)

- h1 "Test results"; subtitle "verify-probe-1209 · received Dec 9, 2026,
  11:50 PM" — the typed name won over `testsuites@name`.
- Verdict "✕ Run failed: 1 of 4 tests"; stat cards
  [4 Total tests, 2 Passed, 1 Failed, 0 Errors, 1 Skipped] — matches the
  fixture, aggregates recomputed from rows (fixture declares no counts).
- Default-open rule: suite open (`aria-expanded=true`, badges
  ["1 failed","1 skipped","2 passed"] — zero-count badges omitted);
  failsLoudly row auto-opened, passes/skips closed.
- Expanded body: problem box "Failure: AssertionError / expected 2 but was
  1", trace "assert 2 == 1"; skipped row time renders "—".

## Side effects

- DB (`test-viewer-db`): run=1, suite=1, case=4 rows for id 48.
- `GET /api/testruns?per_page=1`: head run 48 "verify-probe-1209", totals
  {4,2,1,0,1}, total now 48.
- `GET /api/testruns/48`: result lowercase ("failed"/"skipped");
  failure = single object {type, message, trace}; skipped case has
  `failure: null` + skip object {message: "not today"}; durations ≤ 3
  decimals.

## Gotchas found during this proof (fed back into the map)

- `document.querySelector('[aria-labelledby="upload-title"]')` still
  matches after close: MUI keeps the closed modal mounted but
  `visible: false`. Assert closure by visibility (offsetWidth/Height > 0),
  not existence.
- `[role="status"]` matches the page footer ("Showing ...") before the
  dialog's own summary — scope role=status queries inside the dialog.
- `DOM.getDocument` defaults to depth 1 and misses the portaled input;
  pass `depth=-1`.

## Cleanup

Probe run 48 deleted via `scripts/cleanup-run.sh 48` (children first;
FK has no cascade). Post-cleanup: list total back to 47, run 48 → 404.
Evidence dir untouched by teardown.
