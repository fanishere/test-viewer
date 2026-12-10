# Evidence: components/ + directory-based routing restructure — 2026-12-09

User asked to reorganize components and standardize to directory-based
routing. All `git mv`, history preserved.

## New layout

```
frontend/
  app/                      # routes only
    layout.tsx  globals.css  favicon.ico
    page.tsx                 # imports @/app/TestRunListPage
    TestRunListPage.tsx/.module.css/.test.tsx
    runs/[id]/page.tsx       # server shim
    runs/[id]/TestRunDetailPage.tsx/.module.css/.test.tsx
  components/
    AppProviders.tsx
    runs-list/    TestRunOverview(List), Pagination (+css, tests)
    run-detail/   SuiteCard, TestCaseRow, LogConsole, TestRunSummaryBar (+css)
    upload/       UploadModal (+css)
  lib/     api.ts format.ts status.ts
  test/    setup.ts
  theme.ts
```

## Static gates

- `tsc --noEmit`: clean. `npm test`: 5 files / 30 tests passed.
- `npm run lint`: clean. `npm run build`: `/` and `/runs/[id]` compile
  (PPR for the dynamic route).

## Live stack

- Doctor exit 0 (db healthy, /health, total=47, web :3003).
- Dev server from `frontend/`, port 3003 (3000 held by Docker).

## Browser (DOM assertions, cache disabled per SKILL.md lesson)

- List `/`: h1 "All test runs"; "Showing 1–10 of 47 runs"; 10 cards;
  pagination Previous/1–5/Next.
- Client-side nav card click → `/runs/1`: h1 "Test results"; back `/`;
  stats [14 Total, 10 Passed, 2 Failed, 1 Errors, 1 Skipped]; 17
  suite/case toggles. Back link returns to `/` (h1 list).
- Upload modal: opens (h2 "Upload test run", footer "No files
  selected"), Cancel closes.
- Upload user path: fixture staged via CDP setFileInputFiles →
  "1 ready" → name `restructure-probe` via native setter → Upload →
  navigated to `/runs/50`; visible h1 "Test results" (hidden router
  clone filtered via offsetParent); subtitle `restructure-probe ·
  received Dec 10, 2026, 1:03 AM`; stats [4/2/1/0/1] = fixture.
- Side effects: DB row id=50 `restructure-probe`; list total 48 with
  head run 50. Cleanup `cleanup-run.sh 50` → total 47.
- Bad id `/runs/abc`: "Test run not found" panel.

## Path reference updates

DESIGN.md (`frontend/lib/api.ts`, `frontend/theme.ts`), verify skill
SKILL.md + features/runs-list.md, globals.css comment.

## Pitfall encountered

First import rewrite dropped the feature subdirectory segment
(`@/components/SuiteCard` instead of `@/components/run-detail/SuiteCard`)
— caught by `tsc --noEmit`, fixed before tests/build.
