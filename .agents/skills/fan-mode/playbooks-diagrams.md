# fan-mode playbook diagrams

Mermaid `flowchart TD` renderings of every playbook in `playbooks/`. Each diagram captures the trigger, numbered steps, decision points, gates, delegations, and the reply contract.

## Index

- [authoring-a-skill](#authoring-a-skill)
- [autonomous-run](#autonomous-run)
- [autopilot-full](#autopilot-full)
- [autopilot-stack](#autopilot-stack)
- [babysit](#babysit)
- [board-cycle](#board-cycle)
- [bug-fix](#bug-fix)
- [code-review](#code-review)
- [eval](#eval)
- [feature](#feature)
- [hillclimb](#hillclimb)
- [investigation](#investigation)
- [multi-phase-plan](#multi-phase-plan)
- [opening-a-pr](#opening-a-pr)
- [orchestrate](#orchestrate)
- [pause-safely](#pause-safely)
- [perf-issue](#perf-issue)
- [prototype](#prototype)
- [refactoring](#refactoring)
- [research](#research)
- [runtime-forensics](#runtime-forensics)
- [session-pickup](#session-pickup)
- [shipping](#shipping)
- [trace-forensics](#trace-forensics)
- [visual-parity](#visual-parity)
- [worktree-cleanup](#worktree-cleanup)

## authoring-a-skill

Fires when creating or modifying a SKILL.md: author lean, validate, then open a PR.

```mermaid
flowchart TD
    T["Trigger: author or modify a skill"] --> P["Apply voice rules: delete ruthlessly, imperative steps, point at structure"]
    P --> S1["1. Write SKILL.md per agentskills.io format"]
    S1 --> S1a["YAML frontmatter: name + trigger-rich description"]
    S1a --> S1b["Place in .agents/skills or ~/.agents/skills and link for CLIs"]
    S1b --> S2["2. Validate: frontmatter, files, links resolve"]
    S2 --> S3{"3. Structural?"}
    S3 -- "Yes" --> S3a["Write test cases"]
    S3 -- "No, subjective" --> S4
    S3a --> S4["4. Run Opening a PR"]
    S4 --> R["Reply: summary, design decisions, validation notes"]
    OP["Delegation: Opening a PR"] -.- S4
    ENC["encode-lessons-in-structure, technical-writing"] -.- S1
```

## autonomous-run

Fires when one task must be driven to a defined exit condition without stopping: define the predicate, iterate, verify, commit.

```mermaid
flowchart TD
    T["Trigger: autonomous drive to done"] --> S1["1. State checkable exit predicate"]
    S1 --> S2["2. Pick wake mechanism: watcher subagent or heartbeat"]
    S2 --> S3["3. Iterate: smallest evidenced change, verify vs predicate"]
    S3 --> C{"Commit advanced predicate?"}
    C -- "Yes" --> CK["Commit"]
    C -- "No" --> RV["Discard or revert"]
    CK --> DISC{"Mid-run discovery?"}
    RV --> DISC
    DISC -- "Yes" --> FIX["Fix it yourself in its own PR, then return to predicate"]
    DISC -- "No" --> CP["5. Checkpoint row per iteration"]
    FIX --> CP
    CP --> STOP{"Predicate met?"}
    STOP -- "No" --> PL{"Plateau?"}
    PL -- "Yes" --> PIV["Pivot approach, keep going"]
    PIV --> S3
    PL -- "No" --> S3
    STOP -- "Yes, or genuine dead end" --> R["Reply: exit condition, iterations, landed, discarded, final state"]
    SW["Delegations: show-me-your-work, sequence-verifiable-units"] -.- CP
```

## autopilot-full

Fires for full-autonomy PR queues: one owner per PR runs build-to-merge; the root keeps swarm verdicts, countersigns, and audits.

```mermaid
flowchart TD
    T["Trigger: full autopilot queue"] --> S1["1. Mark operator items, hold state-then-wait"]
    S1 --> S2["2. Spawn one owner per PR with full lifecycle"]
    S2 --> S2a["Early trail, ready PR, rebase, babysit loop"]
    S2a --> S2b{"Gated repository?"}
    S2b -- "Yes" --> GT["Follow Opening a PR gated publish"] --> S3
    S2b -- "No" --> S3["3. Run owners in parallel, never stack"]
    S3 --> SCR["Owner reports code-ready head SHA"]
    SCR --> S4["4. Swarm-verify round at that SHA"]
    S4 --> V{"Clean verdict?"}
    V -- "No, findings in scope" --> FF["Send one fix-forward to owner"] --> SCR
    V -- "Third FAIL at distinct head" --> STOP3["Stop owner, file follow-ups, report"] --> R
    V -- "Yes, PASS or PASS+NOTES" --> S5["5. Merge-prep rebase, CI green, patch-id holds"]
    S5 --> MG{"merge-gate clean?"}
    MG -- "Yes" --> M["Owner squash-merges, fresh owner takes next item"] --> S6
    MG -- "No, merge queue" --> OG["Stop at merge-ready, report operator gate"] --> R
    S6["6. Root layer: hourly audit tick, countersigns, stuck-lane replacement"]
    S6 --> HOLD{"Operator stop?"}
    HOLD -- "Yes" --> SD["Stand down instantly, zero-writes"] --> R
    HOLD -- "No" --> S3
    M --> S6
    R["Reply: queue, owners, verdicts, merges, countersigns, gates, trails"]
    DEL["Delegations: swarm, babysit, deslop, no-comments, show-me-your-work, prove-it-works"] -.- S4
```

## autopilot-stack

Fires when work is sequenced or landing needs operator review: build and verify with full autonomy, then hand over one linear stack.

```mermaid
flowchart TD
    T["Trigger: stacked autopilot, operator reviews"] --> CH{"Choosing the autopilot"}
    CH -- "Independent PRs, landing granted" --> AF["Use Autopilot-full"]
    CH -- "Sequenced or review-gated" --> S1["1. Run owner loop unchanged"]
    S1 --> S1a["Owner: build, ready PR, self-proof, slop-strip, babysit"]
    S1a --> SR["Owner reports STACK-READY head SHA"]
    SR --> S4["4. Root verifies each round per Autopilot-full step 4"]
    S4 --> V{"Clean verdict?"}
    V -- "No" --> FF["Fix-forward to owner"] --> SR
    V -- "Yes" --> S5["5. Append PR to linear base-branch stack"]
    S5 --> S6["6. Root is sole topology writer: rebase child onto parent, set PR base"]
    S6 --> S7["7. Absorb trunk drift at root, re-verify what moved"]
    S2["2. Audit tick every hour via loop facility"] -.-> S1
    S3["3. Hold operator gates, zero-writes on stop"] -.-> S1
    S7 --> R["Reply: verified stack order, heads, verdicts, trails"]
    DEL["Delegations: Autopilot-full steps, opening-a-pr, babysit"] -.- S4
```

## babysit

Fires on babysit / get-it-green / merge-ready requests: declare a mode, clear the merge frontier one PR at a time, stop at the human's line.

```mermaid
flowchart TD
    T["Trigger: babysit this, get it green"] --> S1["1. Declare mode and resolve forge"]
    S1 --> M{"Mode"}
    M -- "drive" --> LOOP["Run loop to merge-ready"]
    M -- "background" --> LOOP["Triage without blocking"]
    M -- "threads-only" --> LOOP["Answer review comments only"]
    M -- "check or docs-only PR" --> ONCE["One status pass, report"]
    LOOP --> S2["2. Work the lowest unmerged PR only"]
    S2 --> S5["5. Order: conflicts, then threads, then CI, batched in one wave"]
    S5 --> CONF{"Conflict?"}
    CONF -- "Yes" --> REP["Report rebase need, stop"] --> R
    CONF -- "No" --> S6["6. Trust forge verdict via watcher"]
    S6 --> RDY{"Forge-ready?"}
    RDY -- "No, CI fail" --> S7["7. Classify: flake gets one retry, stale base needs rebase, diff failure gets a commit"] --> S6
    RDY -- "No, bot findings" --> S8["8. Triage bot threads skeptically, fix red-first or disprove"] --> S6
    RDY -- "Yes" --> DOC{"Documentation-impact current? Independent review required and current?"}
    DOC -- "No" --> DFIX["Run author pass and review, repair, refresh"] --> RDY
    DOC -- "Yes" --> MR["Report merge-ready"]
    MR --> MERGEQ{"User asked to merge?"}
    MERGEQ -- "No" --> S9["9. Stop at the human's line"]
    MERGEQ -- "Yes" --> SHIP["Route to Shipping"]
    S9 --> R["Reply: mode, frontier state, verdicts, fixed vs dismissed, pending"]
    TOPO["4. Never mutate stack topology"] -.-> S2
    ONE["3. One babysitter per stack"] -.-> T
    SHIPD["Delegation: playbooks/shipping.md"] -.- SHIP
```

## board-cycle

Fires when the user names a board or asks for a cycle: drain open PRs, fan workers over ready tickets against a release branch.

```mermaid
flowchart TD
    T["Trigger: run a board cycle, drain tickets"] --> SCOPE{"Scope narrowing needed?"}
    SCOPE -- "Yes" --> PARK["Park excluded tickets in parked/ subdir"]
    SCOPE -- "No" --> D1["1. Drain: list open PRs vs release branch"]
    PARK --> D1
    D1 --> CR["Code review each PR"] --> SH["Verify and merge per Shipping"] --> SET["Set board state on merge"]
    SET --> F2["2. Fan: select ready tickets via board CLI"]
    F2 --> ROUTE["Route each ticket to its matched playbook"]
    ROUTE --> W["Workers: one per ticket, own worktree, brief names SKILL.md path"]
    W --> PR["Open PR vs release branch per Opening a PR"]
    PR --> MERGED{"Wave done?"}
    MERGED -- "No" --> W
    MERGED -- "Yes" --> CUT["Merge wave PRs, cut next wave from refreshed release branch"]
    CUT --> MORE{"More ready tickets?"}
    MORE -- "Yes" --> F2
    MORE -- "No" --> R["Reply: done predicate counted, merges, open PRs, blocked, follow-ups"]
    ORCHQ{"Outgrew session?"} -- "Yes" --> ORCH["Name Orchestrate as next step"] -.-> R
    DEL["Delegations: code-review, shipping, opening-a-pr, ticket playbooks"] -.- ROUTE
```

## bug-fix

Fires on a bug report: reproduce, binary-search the cause, delegate the fix, verify on the same surface.

```mermaid
flowchart TD
    T["Trigger: bug report"] --> S1["1. Reproduce on matching surface via control skill"]
    S1 --> REP{"Reproduces?"}
    REP -- "No" --> SYN["Synthesize trigger, tighten, instrument until it fires"]
    SYN --> S2
    REP -- "Yes" --> S2["2. Binary-search cause, form hypotheses, eliminate"]
    S2 --> SUBQ{"Subsystem too large?"}
    SUBQ -- "Yes" --> SUB["Spawn one explainer subagent"] --> S2
    SUBQ -- "No" --> MECH{"Mechanism confirmed by runtime evidence?"}
    MECH -- "No" --> S2
    MECH -- "Yes" --> S3["3. Plan fix"]
    S3 --> XQ{"Crosses function boundary?"}
    XQ -- "Yes" --> ARCH["Run architect first"] --> DEL
    XQ -- "Trivial visible diff" --> INL["Implement inline"]
    XQ -- "No" --> DEL["Create worker card with scope"]
    INL --> S4
    DEL --> S4["4. Verify: original repro passes on same surface"]
    S4 --> PASS{"Pass or inconclusive?"}
    PASS -- "Inconclusive or wrong surface" --> FLAG["Flag it, not a pass"] --> S2
    PASS -- "Pass" --> S5["5. Stage failing repro commit before fix commit"]
    S5 --> S6["6. Run Opening a PR"]
    S6 --> R["Reply: broken, root cause, fix, verification, repro output verbatim"]
    TDD["poteto-tdd, sequence-verifiable-units"] -.- S5
```

## code-review

Fires when reviewing someone else's PR or diff: judge against intent, apply design lenses, report findings without editing.

```mermaid
flowchart TD
    T["Trigger: review someone else's change"] --> S1["1. Diff head vs merge base, state intent in one sentence"]
    S1 --> IQ{"Intent unclear?"}
    IQ -- "Yes" --> F0["Intent clarity is itself a finding"]
    IQ -- "No" --> S2["2. Read whole changed files and callers"]
    F0 --> S2
    S2 --> XQ{"Change across modules?"}
    XQ -- "Yes" --> HOW["Run how skill first"] --> S3
    XQ -- "No" --> S3["3. Check vocabulary and concepts"]
    S3 --> S4["4. Check boundaries and dependency direction"]
    S4 --> S5["5. Check shared code against other callers"]
    S5 --> S6["6. Check test quality: behavior mapped to failing test"]
    S6 --> S7["7. Trace correctness, then structural lens"]
    S7 --> LQ{"Large or contested?"}
    LQ -- "Yes" --> INT["Run interrogate multi-model pass"] --> S8
    LQ -- "No" --> S8["8. Apply restraint, drop leave-it findings"]
    S8 --> S9["9. Write findings: severity, location, evidence, fix direction"]
    S9 --> POSTQ{"User asked to post?"}
    POSTQ -- "Yes" --> POST["Post to PR"]
    POSTQ -- "No" --> R
    POST --> R["Reply: intent, verdict, findings by severity, clean checks"]
    LEN["review-lens.md + principle skills"] -.- S3
```

## eval

Fires when comparing variants: design a blinded experiment, spawn candidates and a judge, verify from transcripts, synthesize.

```mermaid
flowchart TD
    T["Trigger: eval / compare variants"] --> NN["Hold non-negotiables: no leakage words, sanitized names, blind judge"]
    NN --> S1["1. Frame: variant, success behavior, 3-6 criterion rubric"]
    S1 --> CALQ{"Judge calibrated?"}
    CALQ -- "Yes" --> S2
    CALQ -- "No" --> UN["Label verdict uncalibrated"] --> S2
    S2["2. Set up per-candidate sanitized working dirs"]
    S2 --> S3["3. Author one organic prompt"]
    S3 --> S4["4. Spawn N parallel candidates per arena Phase B"]
    S4 --> S5["5. Spawn one blinded judge per arena Phase C"]
    S5 --> S6["6. Verify chain from local transcripts, not self-report"]
    S6 --> S7["7. Read every output end to end, compare to judge"]
    S7 --> AGREE{"Judge agrees with your read?"}
    AGREE -- "No" --> BIAS["Model biased or rubric ambiguous"] --> SYN
    AGREE -- "Yes" --> SYN["Synthesize: measured, partial, or unmeasured per dimension"]
    SYN --> R["Reply: variant, rubric, notes, verdict, synthesis, promotion recommendation"]
    ARENA["Delegations: arena skill Phases B and C"] -.- S4
```

## feature

Fires on a feature build: how, architect, throughput checkpoint, delegate implementation, verify on the real surface.

```mermaid
flowchart TD
    T["Trigger: build a feature"] --> S1["1. how over affected subsystem"]
    S1 --> S2{"Crosses function boundary or many shapes?"}
    S2 -- "Yes" --> ARCH["2. architect for parallel design exploration"] --> S3
    S2 -- "No, self-contained" --> SKIP["Record skipped reason"] --> S3
    S3["3. Write throughput checkpoint: blocking steps, workstreams, shared state, decomposition"]
    S3 --> SHAPEQ{"Multiple valid shapes?"}
    SHAPEQ -- "Yes, mandatory" --> ARENA["Delegate via arena skill"] --> S5
    SHAPEQ -- "No" --> S4["4. Create worker card with scope and acceptance criteria"]
    S4 --> S5["5. Verify on matching surface, prove-it-works"]
    ARENA --> S5
    S5 --> PASS{"Real pass?"}
    PASS -- "Inconclusive or wrong surface" --> FLAG["Flag it"] --> S5
    PASS -- "Pass" --> S6["6. Rebase into small ordered commits, sequence-verifiable-units"]
    S6 --> CONQ{"Design contested?"}
    CONQ -- "Yes" --> INT["7. interrogate before shipping"] --> S8
    CONQ -- "No" --> S8["8. Run Opening a PR"]
    S8 --> R["Reply: built, choices, checkpoint, open decisions"]
    DEL["Delegations: how, architect, arena, worker cards, interrogate"] -.- S4
```

## hillclimb

Fires for sustained improvement of one metric: freeze a harness, one change per measurement, keep or revert, push past plateaus.

```mermaid
flowchart TD
    T["Trigger: iterate one metric to a target"] --> S1["1. Ground workload via how, fix metric and stop predicate"]
    S1 --> REPROQ{"Case reproduces complaint?"}
    REPROQ -- "No" --> FR["Fix the repro instead of hillclimbing"] --> R
    REPROQ -- "Yes" --> S2["2. Build harness, prove sensitivity, vet, freeze; record baseline"]
    S2 --> S3["3. Open decision.tsv per show-me-your-work"]
    S3 --> S4["4. Ground hypothesis in architecture, order by perf mantras"]
    S4 --> S5["5. Create worker card, review diff"]
    S5 --> MEAS["Measure before and after, run regression gate"]
    MEAS --> KEEP{"Past noise and gate green?"}
    KEEP -- "Yes" --> ACC["Accept, one commit, log kept"] --> ITER
    KEEP -- "No" --> REV["Revert in full, log reverted"] --> ITER
    ITER{"Predicate met or ideas marginal?"}
    ITER -- "No" --> PLQ{"Plateau or reject streak?"}
    PLQ -- "Yes" --> S6["6. Pivot category, combine near-misses, go radical"] --> S4
    PLQ -- "No" --> S4
    ITER -- "Yes" --> S8["8. Run Opening a PR with stacked accepted commits"]
    S8 --> R["Reply: metric, baseline to final, kept vs reverted, decision.tsv, next idea"]
    UNATTQ{"Unattended?"} -- "Yes" --> AU["Borrow wake from Autonomous run only"] -.-> S5
```

## investigation

Fires on read-only questions about code: route to research, how, or why; produce a cited explanation, no PR.

```mermaid
flowchart TD
    T["Trigger: read-only code question"] --> RQ{"Question type"}
    RQ -- "External, domain, dependency" --> RES["Continue in Research playbook"] --> OUT
    RQ -- "Current code behavior" --> HOW["Route through how skill"] --> OUT
    RQ -- "Motivation" --> WHY["Also route through why skill"] --> OUT
    OUT["3. Produce how-shaped output or recommendation with tradeoffs table"]
    OUT --> UNS["4. Apply unslop"]
    UNS --> R["Reply: investigation output, real judgment on are-we-sure, push back on wrong premise"]
    CP["2. Throughput checkpoint: n/a, read-only"] -.-> OUT
    PREQ{"Precedes a code change?"} -- "Yes" --> BACK["Hand back, re-route to Bug fix or Feature"] -.-> R
```

## multi-phase-plan

Fires for changes too big for one PR: author a checklist plan an owner runs box by box; do not implement.

```mermaid
flowchart TD
    T["Trigger: multi-PR change needs a plan"] --> S1{"One or two files, obvious approach?"}
    S1 -- "Yes" --> SKIP["Skip the plan, say so and stop"] --> R
    S1 -- "No" --> S2["2. Settle open questions by prototype, keep evidence for Appendix A"]
    S2 --> OQ{"Product or preference call no run can settle?"}
    OQ -- "Yes" --> ASK["Ask operator with options, never-block-on-the-human"] --> S3
    OQ -- "No" --> S3["3. Explore via worker cards, file pointers only"]
    S3 --> S4["4. Fill plan skeleton: one section per PR, name execution playbook"]
    S4 --> PICK{"Standing program?"}
    PICK -- "Yes" --> ORC["Name orchestrate"] --> S5
    PICK -- "Autopilot choice" --> AP["Pick autopilot-full vs autopilot-stack"] --> S5
    S5["5. Write under technical-writing, then unslop, how-to mode"]
    S5 --> S6["6. Run check-plan.mjs, fix every line it prints"]
    S6 --> NODEQ{"node on PATH?"}
    NODEQ -- "No" --> NR["Say script did not run, plan unchecked"] --> S7
    NODEQ -- "Yes" --> S7["7. Hand back: post plan path and script output, stop"]
    NR --> S7
    S7 --> R["Reply: plan path, PR ids and dependencies, prototypes proved and unproven, script output"]
    VER["Verification rule: unit, live, and perf boxes all checked; live block mandatory, ten lanes, regression lane vs trunk"] -.-> S4
```

## opening-a-pr

Fires whenever a matched playbook produces a PR: worktree, commits, PR body, forge and gate rules, readiness.

```mermaid
flowchart TD
    T["Trigger: playbook produces a PR"] --> WT["Worktree: git worktree off main, never commit to main"]
    WT --> WTQ{"Worktree add fails?"}
    WTQ -- "Clean checkout" --> BR["Branch off main there"]
    WTQ -- "Otherwise" --> ST["Stop and report failure"] --> R
    BR --> CO["Commits: deslop, no-comments, rebase into small ordered commits"]
    CO --> TI["Titles: Conventional Commits type(scope): subject"]
    TI --> BD["Body: Why, What changed, Scope, Tradeoffs, Blast Radius, Verification"]
    BD --> GATEQ{"Repository gated?"}
    GATEQ -- "Yes" --> GP["Gated publish: axi run with intent file, never git push, snapshots to wip ref"]
    GATEQ -- "No" --> FR["Forge: origin if usable, else gh, never gt"]
    GP --> ATT["Attachments via forge, verify URLs return 200"]
    FR --> ATT
    ATT --> RDY{"Draft PR opened?"}
    RDY -- "Yes" --> MK["Mark ready"] --> BB
    RDY -- "No" --> BB["Open ready, never draft"]
    BB --> FIN["Finalize body last from final diff, check every claim"]
    FIN --> NBS["No babysit: post URL, keep building"]
    NBS --> OWNQ{"Autopilot owner?"}
    OWNQ -- "Yes" --> OWNB["Owner runs its own babysit loop to merge-ready"]
    OWNQ -- "No" --> R["Reply: PR URL, return to parent"]
```

## orchestrate

Fires for a whole standing program: coordinator owns briefs and the queue, never code; workers verify and land continuously.

```mermaid
flowchart TD
    T["Trigger: work outlives any single agent"] --> S1["1. Frame: countable done predicate, tracks, budget"]
    S1 --> ONEQ{"One agent fits the budget?"}
    ONEQ -- "Yes" --> AR["Run Autonomous run instead"] --> R
    ONEQ -- "No" --> S2["2. Install runtime: orch init, standing orders, frontier seed"]
    S2 --> S3["3. Pilot one unit through the whole path, falsify the contract"]
    S3 --> S4["4. Scale: rolling window of workers to in-flight cap"]
    S4 --> S5["5. Drain queue at four batch points"]
    S5 --> CLS["Classify events: landed, needs-verify, failed, zombie, noise"]
    CLS --> ACK["Ack per event, spawn next wave in one message"]
    ACK --> S6["6. Land continuously, keep frontier green, one stacker per stack"]
    S6 --> BUDQ{"About 70 percent of budget?"}
    BUDQ -- "Yes" --> LAND["Stop spawning, land what is verified"]
    BUDQ -- "No" --> S4
    LAND --> S7["7. Close: reconcile every child, confirm predicate, audit trail, encode lessons"]
    S7 --> R["Reply: orch status three lines, full contract at checkpoints and close"]
    ROLES["Roles: coordinator local, sub-coordinator per track past threshold, workers in isolated worktrees"] -.-> S4
    BRIEF["Brief is the product: GOAL through REPORT, standing orders verbatim"] -.-> S3
    STSAFE["Stack safety: computed frontier, serialized stacker, babysitters scoped to a generation"] -.-> S6
```

## pause-safely

Fires only on an explicit pause request: stop at a boundary, make work durable, leave a resumable checkpoint.

```mermaid
flowchart TD
    T["Trigger: explicit pause request"] --> EXQ{"User said keep going?"}
    EXQ -- "Yes" --> NO["Do not pause"] --> R
    EXQ -- "No" --> S1["1. Stop at safe boundary, finish or back out of atomic step, cancel subagents"]
    S1 --> S2["2. Take no irreversible action: no new PR or push"]
    S2 --> S3["3. Make work durable: retain orch receipts, commit wip: commit"]
    S3 --> GITQ{"git commit fails?"}
    GITQ -- "Yes" --> TWO["Save patch and untracked tarball outside checkout, record paths"]
    GITQ -- "No" --> S4
    TWO --> S4["4. Write resume note off-context: intent, state, next steps, orch state, delegation state"]
    S4 --> R["Reply: loop position, on-disk vs in-head, commits, first action on resume"]
```

## perf-issue

Fires on a performance bug: baseline trace, mantras in order, fix from evidence, cite the measurement.

```mermaid
flowchart TD
    T["Trigger: perf bug, one-off fix"] --> SUSQ{"Sustained metric improvement?"}
    SUSQ -- "Yes" --> HC["Use Hillclimb playbook"] --> R
    SUSQ -- "No" --> S1["1. Capture baseline trace via control skill, vet with benchmark-checklist"]
    HC --> R
    S1 --> S2["2. Ground hypotheses via how, try mantras cheapest first"]
    S2 --> MT{"Mantra meets target?"}
    MT -- "No" --> NXT["Next mantra: delete, cache, less, later, offscreen, concurrent, cheaper"] --> MT
    MT -- "Yes" --> STOP["Stop"]
    STOP --> S3["3. Plan fix from trace"]
    S3 --> XQ{"Crosses function boundary?"}
    XQ -- "Yes" --> ARCH["architect first"] --> DEL
    XQ -- "No" --> DEL["Create worker card, review diff"]
    DEL --> POST["Capture post-fix trace"]
    POST --> S4["4. Parse and compare artifacts"]
    S4 --> PASS{"Conclusive on right surface?"}
    PASS -- "No" --> FLAG["Flag it, not a pass"] --> S4
    PASS -- "Yes" --> S5["5. Cite the measurement in the PR"]
    S5 --> S6["6. Run Opening a PR"]
    S6 --> R["Reply: baseline, post-fix, delta, artifact path"]
```

## prototype

Fires when a design decision needs cheap evidence: build throwaway variants behind a switcher, observe, recommend.

```mermaid
flowchart TD
    T["Trigger: design decision to make cheaply"] --> S1["1. Scope the decision and disproof observation"]
    S1 --> DECQ{"A real decision exists?"}
    DECQ -- "No" --> FEAT["Route to Feature"] --> R
    DECQ -- "Yes" --> S2Q{"Design space open?"}
    S2Q -- "Yes" --> S2["Gather references, moodboard, let user pick directions"]
    S2Q -- "Set" --> S3
    S2 --> S3["3. Build throwaway in isolated scratch dir"]
    S3 --> CMPQ{"Comparing alternatives?"}
    CMPQ -- "Yes" --> S4["Build variants behind one switcher, labeled"] --> S5
    CMPQ -- "No" --> S5["5. Verify on matching surface: screenshot or observe timing"]
    S5 --> S6["6. Present alternatives, tradeoffs, recommendation"]
    S6 --> HAND["Hand chosen direction to Feature or architect"]
    HAND --> R["Reply: variants, evidence, tradeoffs, recommendation, scratch path, throwaway stated"]
    EXH["exhaust-the-design-space principle"] -.- S4
```

## refactoring

Fires on structure changes that must preserve behavior: pin the contract, subtract first, move in green steps, prove equivalence.

```mermaid
flowchart TD
    T["Trigger: change structure, keep behavior"] --> PREQ{"Reveals missing feature or real bug?"}
    PREQ -- "Yes" --> SPLIT["Split it out, ship structural change first against the pin"] --> S1
    PREQ -- "No" --> S1["1. Pin contract: how skill, characterization test before moving"]
    SPLIT --> S1
    S1 --> BIGQ{"Large or cross-cutting?"}
    BIGQ -- "Yes" --> FIG["Use figure-it-out skill"] --> R
    BIGQ -- "No" --> S2["2. Name missing structure per model-the-domain"]
    S2 --> S3["3. Name target shape; architect if it crosses a boundary"]
    S3 --> S4["4. Subtract before adding: delete dead code and wrappers"]
    S4 --> S5["5. Small behavior-preserving steps, pin green, migrate callers then delete old API"]
    S5 --> S6["6. Prove behavior unchanged on real artifact, equivalence check"]
    S6 --> EQ{"Equivalence holds?"}
    EQ -- "No" --> S5
    EQ -- "Yes" --> S7["7. Confirm reduced reader load, else revert"]
    S7 --> S8["8. Ordered commits, then Opening a PR"]
    S8 --> R["Reply: structure changed, pin, equivalence proof, reader-load delta, no new behavior"]
    GNX{"GitNexus index present?"} -- "Yes" --> NX["gitnexus impact and context, still spot-check files"] -.-> S5
```

## research

Fires on external, domain, or dependency questions that inform a decision: frame, inspect primary sources, challenge, stop.

```mermaid
flowchart TD
    T["Trigger: external or dependency research"] --> ONEQ{"Single lookup?"}
    ONEQ -- "Yes" --> ANS["Answer directly"] --> R
    ONEQ -- "No" --> S1["1. Frame: question, freshness, evidence, stop point"]
    S1 --> DOMQ{"Independent domains?"}
    DOMQ -- "Yes, separate readers help" --> SW["Split via swarm skill"] --> S2
    DOMQ -- "No" --> S2["2. Inspect primary sources, check version, date, cite each claim"]
    SW --> S2
    S2 --> S3["3. Challenge: seek disconfirming evidence, preserve contradictions"]
    S3 --> S4["4. Reconcile and stop when evidence answers the decision"]
    S4 --> S5["5. Write for the decision: answer, sources, tradeoffs, uncertainties, unslop"]
    S5 --> SAVEQ{"Later work needs it?"}
    SAVEQ -- "Yes" --> SAVE["Save cited brief in docs/research or requested path"]
    SAVEQ -- "No" --> R
    SAVE --> R["Reply: decision, evidence, limits, brief path"]
```

## runtime-forensics

Fires when a live process needs diagnosis: capture the signal, reduce to the smoking gun, prove the mechanism, map to source.

```mermaid
flowchart TD
    T["Trigger: diagnose live process"] --> S1["1. Capture live signal via control skill: profile, heap, or CDP trace"]
    S1 --> S2["2. Reduce artifact to smoking gun"]
    S2 --> BIGQ{"Artifact large?"}
    BIGQ -- "Yes" --> SUB["Parse in subagent, keep reduced finding"] --> S3
    BIGQ -- "No" --> S3["3. Prove mechanism via CDP eval or hotfix on live code"]
    S3 --> PROQ{"Hypothesis confirmed?"}
    PROQ -- "No" --> S1
    PROQ -- "Yes" --> S4["4. Map finding to file, symbol, line"]
    S4 --> S5["5. Throughput checkpoint: n/a, read-only forensics"]
    S5 --> ROUTE{"Fix requested or cause known?"}
    ROUTE -- "Route on" --> NX["Hand to Bug fix or Perf issue"]
    ROUTE -- "Stop" --> R
    NX --> R["Reply: signal, reduced finding, proof, source location, artifact paths, no fix"]
```

## session-pickup

Fires when resuming a prior agent's trail: read the trail, reconstruct state, route the remainder, verify inherited claims.

```mermaid
flowchart TD
    T["Trigger: resume prior session"] --> S1["1. Locate prior trail: session store, cloud URL, or branch"]
    S1 --> BIGQ{"Transcript long?"}
    BIGQ -- "Yes" --> SUB["Parse in subagent, keep reduced timeline"] --> S2
    BIGQ -- "No" --> S2["2. Reconstruct state: branch, landed work, todos, delegation state, orch receipts"]
    S2 --> S3["3. Diff done vs pending, name resume point, never redo completed work"]
    S3 --> S4["4. Route remaining work to matched playbook, pick verdict"]
    S4 --> S5["5. Verify inherited claims on real artifact, prove-it-works"]
    S5 --> R["Reply: where prior stopped, inherited vs redone, resume point, outcome"]
    ROUT["Routed playbook owns the rest from here"] -.-> S4
```

## shipping

Fires on an explicit merge or land request after babysit: verify each PR independently, land only the contiguous verified run from the bottom.

```mermaid
flowchart TD
    T["Trigger: merge, land, or ship request"] --> S1["1. Resolve forge, spawn one trail reviewer per PR"]
    S1 --> VERD["Post four-line verdict block with head SHA and patch-id"]
    VERD --> S2["2. Walk up from lowest unmerged PR, find contiguous verified run"]
    S2 --> S3["3. Re-check each verdict: patch-id match, docs result current"]
    S3 --> IDQ{"Patch-id matches or only noise differs?"}
    IDQ -- "Yes" --> KEEP["Keep code verdict, rerun mergeability and CI"]
    IDQ -- "No" --> REVER["Re-verify the changed patch"] --> S2
    KEEP --> S4["4. Prepare only the bottom PR: rebase onto trunk tip, retarget"]
    S4 --> S5["5. Land one at a time via merge-gate with all gates held"]
    S5 --> GQ{"merge-gate passes?"}
    GQ -- "Exit 10, gate failed" --> FIX["Fix or report each failed gate"] --> S4
    GQ -- "Exit 8, review findings" --> BB["Back to Babysit step 8"] --> R
    GQ -- "Exit 11, queued" --> S8["8. Watch frontier under loop until mergedAt or hard fail"]
    GQ -- "Merged" --> S7
    S8 --> S7["7. Recompute: confirm SHA, drop merged PR, inspect new bottom"]
    S7 --> MORE{"More verified PRs below ceiling?"}
    MORE -- "Yes" --> S3
    MORE -- "No" --> S9["9. Stop at ceiling, report next unverified PR"]
    S9 --> R["Reply: verified run and ceiling, verdicts, what landed, next gap"]
    AUTO["Never read autoMergeRequest as stack readiness; never arm GitHub auto-merge"] -.-> S5
```

## trace-forensics

Fires when a captured artifact needs diagnosis: load, shape into sqlite, narrow to the cause, attribute to source.

```mermaid
flowchart TD
    T["Trigger: existing trace or heap artifact"] --> S1["1. Identify format, load with the right tool"]
    S1 --> BIGQ{"Artifact large?"}
    BIGQ -- "Yes" --> SUB["Parse in subagent, keep reduced finding"] --> S2
    BIGQ -- "No" --> S2["2. Transform into queryable form: sqlite rows"]
    S2 --> S3["3. Narrow to cause: hot frames, retainer chain, stuck thread"]
    S3 --> S4["4. Attribute to file, symbol, line via artifact symbols"]
    S4 --> MAPQ{"Source mapping present?"}
    MAPQ -- "No" --> SAY["Say plainly the artifact lacks symbols"]
    MAPQ -- "Yes" --> S5
    SAY --> S5["5. Confirm against paired capture when one exists"]
    S5 --> PAIRQ{"Paired capture?"}
    PAIRQ -- "No" --> HYP["Mark as strongest hypothesis, not confirmed"] --> S6
    PAIRQ -- "Yes" --> S6["6. Hand back cited diagnosis, route to Bug fix or Perf issue"]
    HYP --> S6
    S6 --> R["Reply: artifact and format, reduced finding, source location, paths, paired-confirmation status"]
```

## visual-parity

Fires on pixel-exact migrations: freeze the baseline harness first, migrate one component at a time, image-diff to zero.

```mermaid
flowchart TD
    T["Trigger: pixel-exact migration or match"] --> S1["1. Establish baseline regression harness before any migration"]
    S1 --> BLQ{"Baseline exists?"}
    BLQ -- "No" --> BLOCK["Blocking prerequisite, build it first"] --> S1
    BLQ -- "Yes" --> S2["2. Hold anti-shortcuts: no harness edits, no baseline tampering"]
    S2 --> WRONGQ{"Baseline looks wrong?"}
    WRONGQ -- "Yes" --> ASK["Stop and ask, never edit it"] --> R
    WRONGQ -- "No" --> S3["3. Migrate one component at a time, shared primitives first"]
    S3 --> S4["4. Image-diff each component on matching surface"]
    S4 --> DIFFQ{"Diff zero?"}
    DIFFQ -- "No" --> INV["Investigate pixel delta, loop per component"] --> S4
    DIFFQ -- "Yes" --> S5["5. Run Opening a PR per component or safe batch"]
    S5 --> R["Reply: components migrated, diff results, harness location, what is left"]
    SEP["separate-before-serializing-shared-state, one owner per worktree"] -.-> S3
```

## worktree-cleanup

Fires when disk needs reclaiming: audit worktrees, cross-check chats, pause on uncommitted work, prune, then hit simulators and caches.

```mermaid
flowchart TD
    T["Trigger: reclaim disk from worktrees and simulators"] --> S1["1. Snapshot df, run worktree-audit.sh, classify into buckets"]
    S1 --> S2["2. Bucket is advice: cross-check pinned and active chats, pinned set wins"]
    S2 --> S3["3. Verify usage: fan subagents to read transcripts for doubted rows"]
    S3 --> S4{"Bucket"}
    S4 -- "clean, merged, not in use" --> DEL["Proceed to prune"]
    S4 -- "wip: N tracked edits" --> PAUSE["Show diff, get a human decision first"] --> DEL2
    S4 -- "in use by a chat" --> HOLD["Hold back"]
    S4 -- "scratch: N untracked" --> NAME["Name the files, safe to drop"] --> DEL
    PAUSE --> DELQ{"Approved?"}
    DELQ -- "No" --> HOLD
    DELQ -- "Yes" --> DEL2["5. Prune: git worktree remove --force, rm -rf leftovers, prune, confirm df"]
    DEL --> DEL2
    DEL2 --> S6["6. Reclaim more: simulators, runtimes, DerivedData, editor caches, package caches"]
    S6 --> R["Reply: df before and after, pruned list, one-line reason for each held back"]
    SAFE["Deletion is irreversible, every step guards against deleting work in use"] -.-> S2
```
