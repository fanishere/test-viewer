# Feature: run detail (suites, cases, filters)

`/runs/{id}` shows one run's header, proportion bar, five stat-filter
cards, and its suites with expandable case rows. Data:
`GET /api/testruns/{id}` (same header as list, suites array instead of
count).

## Sub-features and states

- **Loading** — skeleton (`aria-busy`). Reach: hard-refresh. Pass: skeleton
  then content.
- **Populated** — run 1 "main #1482" is the canonical mixed run: verdict
  "✕ Run failed: 3 of 14 tests", stats 14/10/2/1/1, 4 suite cards.
- **All-passed run** — run 2 "main #1481": verdict "✓ Run passed: 14 of 14
  tests", no Failure boxes open by default.
- **404 (missing run)** — "Test run not found" panel with back link.
  Reach: `/runs/999999`. Pass: panel renders, no crash.
- **Bad id (non-numeric)** — same 404 panel, guarded before fetch.
  Reach: `/runs/abc`.
- **API error (non-404)** — "Couldn't load this test run." + Retry
  (`role=alert`). Reach: stop api container, load a valid run id.
- **Default-open rule** — suites containing failed/error cases auto-open,
  and every failed/error row auto-opens; skipped rows stay closed.
  Reach: load run 1. Pass: "com.shop.payment.RefundServiceTest" (contains
  the error) is `aria-expanded=true`; its ERROR row expanded with a
  Failure/Error box; SKIP row collapsed.
- **Stat filter cards** — buttons with `aria-pressed`. Reach: click
  "Failed". Pass: only failed rows remain, card shows `aria-pressed=true`,
  suites without failed cases disappear. Click "Total tests" to reset.
- **Search** — `input[aria-label="Search tests"]`, matches suite or test
  name (case-insensitive substring), opens all suites while typing.
  Pass: type "refund" → only matching suite remains; type "zzzz" →
  "No tests match this filter."; clear → restored.
- **Expand all / Collapse all** — every suite + row `aria-expanded`
  flips true / false.
- **Case row body** — expanded row shows: class line (suite name), problem
  box ("Failure: AssertionError", message, trace `<pre>`), "system-out" /
  "system-err" consoles ("N lines", collapsible, wrap toggle, Copy).
- **Long text** — trace with many lines renders in a scrollable `<pre>`.
  Reach: any failed case in the seed (traces carry stack frames).
- **Zero-duration cases** — `formatSeconds(null)` renders "—". Reach:
  upload a fixture whose cases carry no `time` attribute (the fixture
  generator's skipped case has none) and open its row. Pass: "—" in the
  time column.

## How to get to it (user POV)

List page → click a run's name link (`/runs/{id}`).

## Driving it (browser)

```js
goto_url('http://localhost:3003/runs/1')
js(`(() => ({
  verdict: document.querySelector('header div:nth-child(2)')?.textContent,
  statCards: [...document.querySelectorAll('button[aria-pressed]')].map(b => b.textContent),
  suites: [...document.querySelectorAll('section > button[aria-expanded]')].map(b =>
    b.getAttribute('aria-expanded') + ' ' + b.textContent.slice(0, 60)),
}))()`)
```

Filter drive:

```js
// click the "Failed" stat card (2nd button with aria-pressed)
js(`(() => { const b=[...document.querySelectorAll('button[aria-pressed]')][2]; b.click(); return b.textContent; })()`)
```

## Driving it (HTTP)

```bash
curl -s http://localhost:8000/api/testruns/1 | python3 -m json.tool | head -40
curl -s http://localhost:8000/api/testruns/999999   # {"detail":"test run not found"}
```

Pass conditions: suite `duration_seconds` rounded ≤ 3 decimals; case
`result` lowercase; failed case carries one `failure` object; skipped case
carries `skip` and `failure: null`.

## Gotchas

- The SSR HTML contains only the skeleton — every assertion must run after
  the client fetch resolves (wait for the h1 "Test results").
- Suite/case toggles are plain buttons (`aria-expanded`), no names —
  identify them by their text content, not by index alone (index shifts
  with filters).
- Log consoles start collapsed; open via their toggle button
  (`aria-expanded`) before asserting line contents.
