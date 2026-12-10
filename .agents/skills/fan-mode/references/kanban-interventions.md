# Running the board from the lead seat

Depth for fan-mode's kanban delegation. Read when a card is not simply running or done: an unrecognized event in `tail`/`watch`, a blocked card that keeps re-blocking, a review verdict, or a fan-out that will not dispatch.

## Dispatcher events and your move

| Event | Meaning | Your move |
|---|---|---|
| `spawned` / `worker_registered` / `heartbeat` | Normal liveness. | None. |
| `crashed` | Worker died before its claim TTL; `last_failure_error` carries its output tail. | Read `hermes kanban log <id>`. Requeues while failure budget remains. |
| `timed_out` | `--max-runtime` exceeded; worker killed and requeued. | Narrow the card or raise the cap; inspect the workspace for partial work first. |
| `stale` | Over the stale timeout (default 4h) with no heartbeat in the last hour; requeued, not a worker fault. | Split the card; long-running workers must call `kanban_heartbeat` hourly. |
| `reclaimed` | Claim expired (automatic) or was taken back (operator). Automatic reclaims tick the failure counter; an operator `hermes kanban reclaim` resets it. | Prefer reclaiming yourself over waiting for the TTL. |
| `reconciled` | Running card with broken claim bookkeeping; dispatcher requeued it. | None. |
| `respawn_guarded` | Spawn refused this tick only: `infrastructure_cooldown`, `rate_limit_cooldown`, `blocker_auth`, `recent_success`, `active_pr`. | Wait for the next tick; only `blocker_auth` needs credential work. |
| `spawn_failed` | The spawn itself failed (PATH, workspace unmountable). | Fix the environment; retry is automatic. |
| `skipped_nonspawnable` | Assignee profile does not exist. | Create the profile or `hermes kanban reassign`. |
| `protocol_violation` | Worker exited without a terminal call (`kanban_complete`, `kanban_request_review`, `kanban_block`). Bounded retries, then `gave_up`. | Read `last_failure_error`; the usual cause is a card whose done-condition the worker could not satisfy. |
| `gave_up` | Circuit breaker fired after consecutive failures; card auto-blocked. | Your verdict: narrow the scope into a child card, `reassign`, or drop it. |
| `gave_up` with `terminal_provider: true` (worker exited 78) | The provider rejected the assignee profile's credential or model — the card is fine, the profile is not. Sticky: it will not retry on its own regardless of the failure limit. | Fix the profile (sync its credential lines and `model.default`/`provider` from the lead home), then `hermes kanban unblock <id>`. Do not rewrite the card. |

## Crash-at-bind (crashed instantly, twice)

A worker that dies seconds after `spawned` with `Kanban owner refused: Kanban execution unknown` never ran its card: the session failed at bind, so the card body and workspace are irrelevant. The signature is the same short exit-1 tail on every attempt while sibling cards on the default model run fine — which rules out the card and points at spawn config.

- Diagnose from the profile, not the board: tail the assignee profile's `logs/managed-worker.log` and `logs/agent.log` for the failing run. A provider line there (an auxiliary-client fallback engaging for a cross-provider model pin is the known trigger) pins the cause to profile config; the board's `last_failure_error` shows only the refused session.
- Fix with `hermes kanban set-model <id> <model> --provider <provider>` aimed at a model the profile's main client serves natively (`set-model` on a blocked card applies on next dispatch — no new card needed), then `unblock` once. Editing the card body is wasted motion because the old body never executed.
- Verify a candidate pin before re-dispatching: an OpenRouter catalog listing (the keyless `/api/v1/models` endpoint) proves nothing about what a profile can run — auth lives in the profile's `.env`, and a commented-out key is no key. List models via the profile's own configured provider, or read the profile's `.env` for which provider credential is live.
- Do not blind-retry past two identical binds: each re-dispatch burns failure budget re-running the same dead spawn. Third identical crash means change the pin or the profile, not the card.

## Orphaned running claims (board says running, no worker exists)

A worker killed by SIGINT mid-provider-call (exit 130, log tail shows `Operation interrupted: waiting for model response`) dies holding a live claim: `show` reports `running` indefinitely, `runs` shows the run as `(running)` with a dead pid and a growing elapsed, and no `kanban-worker` process exists. The dispatcher never requeues it, because from its side the unexpired claim is still held — the `crashed` path only fires on deaths it observes.

- Confirm the signature before acting: `hermes kanban runs <id>` for a `(running)` run whose pid is gone, then `ps` for the worker process. A live process with recent output is a slow card, not an orphan — leave it alone.
- Take the card back with an operator `hermes kanban reclaim <id>` (it resets the failure counter, unlike the automatic reclaim) and `hermes kanban dispatch` to spawn a fresh run. An interrupt during a model response is a transport drop, not a verdict on the card: the body and workspace are fine, and the re-run executes the same body from its start. Read-only cards (review, test) simply redo the work; for write cards, apply the salvage rules in SKILL.md before re-dispatch.

## Blocked cards and the loop breaker

- Block kinds: `dependency` parks in `todo` and auto-resumes when the parent completes; `needs_input`, `capability`, and `transient` surface to a human. The human is you.
- Answer a `needs_input` block with `hermes kanban comment <id> "<answer>"` then `hermes kanban unblock <id>`.
- The loop breaker: block, unblock, re-block for the same cause twice (`BLOCK_RECURRENCE_LIMIT`, default 2) routes the card to `triage` instead of `blocked`, and the counter only resets on a successful `complete`. Resolve the cause instead of unblocking again.

## Fan-out deadlocks

- Passing `--workspace worktree:<path>` without `--branch` gets the card its own auto-allocated `wt/<card-id>` worktree on a fresh branch off main, even when the named path exists and holds the intended checkout. Harmless for read-only review cards whose body names the real path to read; still bind cards that write with `--branch <branch-name>` alongside the path. Sweep auto-allocated `wt/<card-id>` worktrees with `git worktree remove --force` at ticket close; one accumulates per card.
- Never link a support card as a child of the parent it rescues. A worker blocked on `t_parent` that creates a rescue card and runs `link t_parent t_rescue` gates the rescue behind the blocked parent, so neither ever runs. Reference the parent id in the rescue card's body instead; `hermes kanban unlink <parent> <child>` releases a card already parked this way.
- A child created under an open parent parks in `todo` with `gated: true` and promotes when the parent completes. That is the dependency gate working, not a stuck card.
- Two siblings whose branches collide on merge get a reconciliation card on a third, neutral profile with both conflicted cards as parents, so both completion summaries land in the reconciler's context.

## Review flow

- The implementer finishes with `kanban_request_review` (status `review`, not blocked). The reviewer verdict `kanban_request_changes` returns the card to its implementer; `hermes kanban reopen-review` sends review tasks back for changes.
- Route a reviewer at request time: `hermes kanban request-review <id> --reviewer <profile> --summary "<what was done and how verified>"`. The summary is the reviewer's first read; a vague one produces a vague review.
- `review_dispatch: true` (config default) spawns the reviewer with the bundled sdlp-review skill; a human-only review board sets it false.
- A suite failure that also fails on base (a stale pin, a drifted fixture) is a discovered maintenance fact, not a finding against the branch: re-run it on base before accepting a worker's "pre-existing" — the claim is a hypothesis until pinned to the drifted input — then file it as its own ticket and name it the accepted residual wherever the suite result is reported, so no later round re-litigates it.

## Silent off-ramps

A worker that files its finding elsewhere (a Jira ticket, a new kanban card, a PR comment) and completes without blocking has routed the question to a place no one is watching. The no-questions contract makes a blocked card the question channel; when a worker self-resolves instead, the lead misses the decision entirely. Watch for it in the lead's own card-reading step: a completion summary that names a filed follow-up, a deferred fix, or a made-default decision is a question that arrived unstamped. Read the filed artifact, judge it, and either accept it as recorded or escalate to the operator — the worker cannot know which findings the lead would have wanted to decide.

## Test-execution verdicts and pre-scope-read deviations

A tester that reports deviations with a shared root cause outside the diff (framework or deployment behavior the branch merely inherited) is reporting a discovered environment fact, not a failed plan. Disposition it as a lead decision: judge reachability of the escape in the real topology before blocking a tested branch; when the escape requires conditions production does not present, file the follow-up and merge, naming the residual in the close-out. A deviation that names an actual code path of the diff is a fail — request changes with the failing details. Pre-read authored test plans for scenarios the lab cannot express as written (single-host topology converging every client on loopback, budgets that outlive the run, real-time windows that demand waits) and grant the tester labeled adaptation latitude in the card body, so the report shows an adapted result with the assumption named instead of a silently skipped scenario.
