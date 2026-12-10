# Feature map — test-viewer

Verification source for the app's user-facing features. One file per
feature; each answers what it is, how to reach it as a user, how to drive
it, and what proves it worked. A proof that drives one convenient entry
point is incomplete when this map lists others.

Before each drive: run `bash .agents/skills/verify-test-viewer/scripts/doctor.sh`
(exit 0 = stack ready). After each upload-style drive: clean the probe run
(`scripts/cleanup-run.sh <id>`) or disclose the leftover id.

| Feature | File | Surface |
|---|---|---|
| Runs list + pagination | [runs-list.md](runs-list.md) | UI (`/`) + HTTP list endpoint |
| Run detail (suites, cases, filters) | [run-detail.md](run-detail.md) | UI (`/runs/{id}`) + HTTP detail endpoint |
| Upload test run | [upload.md](upload.md) | UI modal + `POST /api/testruns/` |
| Read API contract | [read-api.md](read-api.md) | HTTP only (no UI beyond the two pages) |

## State coverage convention

Each feature file lists the states its elements can take (empty, loading,
error, populated, partial data, overflow, zero/one/many items, long text)
with a way to reach each and an observable pass condition. Checked states
carry their evidence date; unchecked ones are explicit gaps. Skip states
the feature cannot have.
