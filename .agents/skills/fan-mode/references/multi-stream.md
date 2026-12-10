# Multiple workstreams under fan mode

Depth for running two or more parallel workstreams with the kanban workers. Read when the user asks to scale beyond one task at a time, run concurrent agents, or target a non-trunk base branch.

## What a workstream needs before it can run in parallel

The constraint is shared state, not agent count. Give every stream its own workspace: `--workspace worktree --branch <name>` on the card, or `worktree:<path>` when you cut the worktree yourself. One writer per worktree, per principle-separate-before-serializing-shared-state. If two cards cannot be given disjoint paths, sequence them instead of parallelizing.

- A worktree holding unpushed work goes under `.worktrees/<slug>` in the main checkout; append `.worktrees/` to `$(git rev-parse --git-common-dir)/info/exclude` when the repo does not ignore it.
- Each card body names the paths its worker owns exclusively and the paths it must not touch (the sibling's paths), because sibling workers cannot see each other.
- A dependency between streams is a context relay, not just ordering. Link the downstream card with `--parent <upstream-id>`; the parent's completion summary and metadata land in the downstream worker's context automatically.

## Stack means PR chain, not repo

"One babysitter per stack" keys on a chain of PRs based on each other's branches. Two independent feature branches in the same repo, both targeting the same base, are two single-PR stacks and get two babysit loops. Do not collapse them because they share a repo or a target branch.

Same-target streams still interact through merge order. The second PR to land may conflict after the first moves the base. Handle it with the existing rules, not by unifying babysitters. The conflict is reported, not resolved; rebases and restacks are serialized machine-wide, so conflicting streams take turns, one restack at a time.

Two lead sessions, one per stream, beat one juggler when the streams are fully independent (different repos or disjoint areas). One lead with two workers is simpler when either stream depends on the other.

The Orchestrate playbook machinery (store, units, inbox, sub-coordinators) starts at roughly ten in-flight children. Two or three streams need none of it; a lead with per-stream cards covers it.

## Targeting a release branch instead of trunk

Branch from the release branch and point the PR at it; nothing else in the build, babysit, or merge flow changes.

```sh
git fetch origin
git worktree add .worktrees/<slug> -b <slug> origin/<release-branch>
# land with:
gh pr create --base <release-branch> --head <slug>
```

Name the release branch explicitly in every card body. A worker that guesses the base will target the repo default branch.

## Card shape for end-to-end streams

A card that carries a task from build to merge-ready contains, at minimum, the worktree path (its `worktree:` workspace or a named path) and its exclusive scope, the base branch for both branching and the PR, the verify step for the real surface, the babysit instruction with the watcher command and its mode, and the report shape (PR link, watcher verdict, fixes vs dismissals, pending). Forbid rebase, force-push, and merge in the card body; conflicts and merges route back to the lead. When the repo has a verification skill, name it in the verify step; when it has none, name the manual check instead of letting the worker settle for "it compiles".
