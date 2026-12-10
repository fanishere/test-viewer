# Evidence: frontend/ move verification — 2026-12-09

User moved the Next.js app into `frontend/`. Staged renames were clean;
unstaged working-tree edits had broken it (see Findings). After revert +
completion of the move:

## Static

- `npm test` (frontend/): 5 files, 30 tests passed.
- `npm run lint`: clean. `npm run build`: routes `/`, `/runs/[id]` built.
- `frontend/node_modules` installed (was missing; scripts had been pointed
  at `../node_modules/.bin` as a workaround).

## Live stack (doctor exit 0)

- db healthy, /health ok, /api/testruns total=47, web :3003 serving.
- Dev server started from `frontend/` (old pre-move server on 3003 was a
  zombie returning 500s — killed by PID).

## Browser (DOM assertions, cache disabled — see lesson)

- List `/`: h1 "All test runs"; footer "Showing 1–10 of 47 runs"; 10 cards;
  pagination Previous/1-5/Next.
- Detail `/runs/1`: h1 "Test results"; back link href="/"; stat cards
  [14 Total, 10 Passed, 2 Failed, 1 Errors, 1 Skipped] (canonical run 1);
  17 `button[aria-expanded]` (suites+cases); search input present;
  "Expand all" present; client fetch GET :8000/api/testruns/1 → 200.
- Bad id `/runs/abc`: "Test run not found" panel.
- Upload modal: opens ("Upload test run" h2), Cancel closes.
- `public/` moved to `frontend/public/`; /vercel.svg serves 200.

## Findings (what the move had broken)

1. Imports rewritten `@/app/*` → `@/frontend/app/*` — double prefix under
   the `"@/*": ["./*"]` alias based in frontend/; broke vitest + would
   break build. Reverted via `git checkout -- frontend/`.
2. Back links rewritten `href="/"` → `href="/public"` (nonexistent route).
   Reverted with the same checkout.
3. CSS `composes ... from "./X.module.css"` lost `./` prefix. Reverted.
4. `public/` left at repo root — moved with `git mv`.
5. Root-anchored `.gitignore` entries didn't cover `frontend/node_modules`
   and `frontend/.next/` — added.

## Lesson (also patched into SKILL.md)

After the app dir moves or a dev server is replaced on the same port,
cache-enabled hard loads can stall on the SSR skeleton with ZERO console
errors (browser replays stale Turbopack chunks). `Network.setCacheDisabled`
or `Network.clearBrowserCache` + reload distinguishes this from a real
regression.
