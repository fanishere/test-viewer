# Feature: runs list + pagination

`/` renders every ingested run, newest received first, 10 per page, with
page state in the URL. Data: `GET /api/testruns?page=N&per_page=10`
(envelope `{runs, page, per_page, total}`).

## Sub-features and states

- **Loading** — skeleton cards (`aria-busy="true"`, one per expected row).
  Reach: hard-refresh `/`. Pass: skeleton present, then real cards.
- **Populated (seeded default: 47 runs)** — cards with badge, name link,
  bar, stats, host. Pass: 10 `li` cards, footer
  "Showing 1–10 of 47 runs".
- **Badge verdict** — "✕ FAILED" iff `failed + errors > 0`, else
  "✓ PASSED" (`frontend/lib/format.ts isFailed`). Reach: compare card 1
  ("main #1482": 2 failed + 1 error → ✕ FAILED) vs card 2 ("main #1481":
  all passed → ✓ PASSED). Pass: badges match the totals shown.
- **Zero runs** — "No test runs yet" state box. Reach: not reachable
  without wiping data (re-seed replaces, never empties). Gap: verify only
  via component test `TestRunOverviewList.test.tsx`.
- **API error** — "Couldn't load test runs." + Retry button
  (`role=alert`). Reach: stop the api container, load `/`, start it again.
  Pass: alert box appears; Retry recovers once API is back.
- **Page state in URL** — `/?page=N`; page 1 canonicalized to `/`.
- **page param lenient** — missing/non-numeric/`< 1` → page 1; past-the-end
  clamps to the last page (server-side). Reach:
  `curl 'http://localhost:8000/api/testruns?page=999'` → `page` field
  clamped, still 200.
- **per_page strict** — 1..100 enforced, else 422.
  `curl 'http://localhost:8000/api/testruns?per_page=0'` → 422;
  `per_page=101` → 422.

## How to get to it (user POV)

Open the app root. That is the list.

## Driving it (browser)

```js
// in the browser tool (session on 3000/3003)
goto_url('http://localhost:3003/')
js(`(() => ({
  h1: document.querySelector('h1')?.textContent,
  cards: document.querySelectorAll('ul li').length,
  showing: document.querySelector('[role="status"]')?.textContent,
  bar: document.querySelector('[role="img"]')?.getAttribute('aria-label'),
}))()`)
// click Next, then confirm the URL and the "Showing" range moved
```

## Driving it (HTTP)

```bash
curl -s 'http://localhost:8000/api/testruns?page=2&per_page=10'
```

Pass conditions: page 2's first run is "main #1472" (seed order), envelope
`total` stays 47.

## Gotchas

- SSR includes the headings ("All test runs", "Upload results") but the
  run cards are client-fetched — assert cards after load, not in raw HTML.
- `[role="status"]` is not unique on this page: the upload dialog (even
  closed, MUI keeps it mounted) and the footer range both carry it. Scope
  to the footer (`[class*="footer"] [role="status"]`) or filter by text.
- Ordering is `received_at DESC, id DESC`; seed timestamps collide-proof
  via id. Do not assert a specific order after live uploads shift ids.
- staleTime is 30s: a refetch after an upload needs the React Query
  invalidation the modal performs (upload flow), or a page reload.
