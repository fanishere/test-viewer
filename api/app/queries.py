"""Read-side queries for the GET /api/testruns endpoints (SHU-152).

Response shapes follow SHU-153 §3 (settled in design review 2026-12-09;
authoritative — it supersedes the envelope sketched in SHU-152's body):

- list: flat ``{runs, page, per_page, total}`` envelope, ordered
  ``received_at DESC, id DESC``;
- per-run header: ``{id, name, received_at, totals, suites, duration_s,
  host}`` — detail reuses the same header and swaps the suite *count*
  for the suite *array*.

Totals, suite counts, and hosts are recomputed from stored rows — the
reporter's XML count attributes are never trusted (they were not stored
in the first place).

Durations: every rolled-up duration is a sum over case rows, never the
stored suite@time rollup. A case contributes its interval
(``end_at - start_at``) when present, else its stored ``duration_s``:
the ingest parser derives intervals from cumulative case durations, so
the two agree whenever a suite has a timestamp, and the fallback keeps
reported per-test times when it does not. NULL propagates — a suite
whose cases are all untimed is NULL, and so is a run with no timed
cases.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import bindparam, text
from sqlmodel import Session

# Per-case effective duration: interval when present, else stored @time.
_CASE_DURATION = "COALESCE(EXTRACT(EPOCH FROM (c.end_at - c.start_at)), c.duration_s)"

# One row per run: header fields plus everything the header aggregates.
_HEADER_SELECT = f"""
    SELECT r.id,
           r.name,
           r.received_at,
           COUNT(c.id)                                     AS tests,
           COUNT(c.id) FILTER (WHERE c.result = 'PASSED')  AS passed,
           COUNT(c.id) FILTER (WHERE c.result = 'FAILED')  AS failed,
           COUNT(c.id) FILTER (WHERE c.result = 'ERROR')   AS errors,
           COUNT(c.id) FILTER (WHERE c.result = 'SKIPPED') AS skipped,
           COUNT(DISTINCT s.id)                            AS suites,
           SUM({_CASE_DURATION})                           AS duration_s,
           (ARRAY_AGG(s.host ORDER BY s.id)
               FILTER (WHERE s.host IS NOT NULL))[1]       AS host
    FROM test_run r
    LEFT JOIN test_suite_run s ON s.testrun_id = r.id
    LEFT JOIN test_case_run c ON c.testsuite_run_id = s.id
"""

_SUITES_SELECT = f"""
    SELECT s.id, s.name, SUM({_CASE_DURATION}) AS duration
    FROM test_suite_run s
    LEFT JOIN test_case_run c ON c.testsuite_run_id = s.id
    WHERE s.testrun_id = :run_id
    GROUP BY s.id, s.name
    ORDER BY s.id
"""

_CASES_SELECT = f"""
    SELECT c.id, c.testsuite_run_id, c.name, c.result,
           {_CASE_DURATION} AS duration,
           c.failures, c.skip, c.system_out, c.system_err
    FROM test_case_run c
    WHERE c.testsuite_run_id IN :suite_ids
    ORDER BY c.id
"""


def iso_z(value: datetime) -> str:
    """UTC ISO-8601 with a literal Z, e.g. 2026-12-08T12:02:00Z."""
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_page(raw: str | None) -> int:
    """SHU-153 §3: missing/non-numeric page means 1; numeric values are
    clamped by the caller once the page count is known."""
    try:
        value = int(raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 1
    return value if value >= 1 else 1


def _secs(value) -> float | None:
    """Render durations at millisecond precision — raw float sums would
    leak artifacts like 33.373000000000005 into responses."""
    return round(float(value), 3) if value is not None else None


def _header(row) -> dict:
    m = row._mapping
    return {
        "id": m["id"],
        "name": m["name"],
        "received_at": iso_z(m["received_at"]),
        "totals": {
            "tests": m["tests"],
            "passed": m["passed"],
            "failed": m["failed"],
            "errors": m["errors"],
            "skipped": m["skipped"],
        },
        "suites": m["suites"],
        "duration_s": _secs(m["duration_s"]),
        "host": m["host"],
    }


def _failure(failures: list[dict]) -> dict | None:
    """First error-kind fault, else first failure-kind; None when the
    case has neither (passed/skipped cases carry no `failure` object)."""
    for kind in ("error", "failure"):
        found = next((f for f in failures if f.get("kind") == kind), None)
        if found is not None:
            return {
                "type": found.get("type"),
                "message": found.get("message"),
                "trace": found.get("trace"),
            }
    return None


def _skip(skip: dict | None) -> dict | None:
    """Skipped-case reason payload; mirrors the stored JSONB with a
    stable key set ({type, message, reason}) regardless of which keys
    the stored object carries. Null for non-skipped cases."""
    if skip is None:
        return None
    return {
        "type": skip.get("type"),
        "message": skip.get("message"),
        "reason": skip.get("reason"),
    }


def _test(row) -> dict:
    out = row.system_out or []
    err = row.system_err or []
    return {
        "id": row.id,
        "name": row.name,
        "result": row.result.lower(),
        "duration_seconds": _secs(row.duration),
        "failure": _failure(row.failures or []),
        "skip": _skip(row.skip),
        "system_out": "\n".join(out) if out else None,
        "system_err": "\n".join(err) if err else None,
    }


def list_test_runs(session: Session, page: str | None, per_page: int) -> dict:
    total: int = session.execute(text("SELECT count(*) FROM test_run")).scalar_one()
    total_pages = max(1, -(-total // per_page))
    current = min(_parse_page(page), total_pages)
    rows = session.execute(
        text(
            _HEADER_SELECT
            + " GROUP BY r.id, r.name, r.received_at"
            + " ORDER BY r.received_at DESC, r.id DESC LIMIT :limit OFFSET :offset"
        ),
        {"limit": per_page, "offset": (current - 1) * per_page},
    ).all()
    return {
        "runs": [_header(row) for row in rows],
        "page": current,
        "per_page": per_page,
        "total": total,
    }


def get_test_run(session: Session, run_id: int) -> dict | None:
    row = session.execute(
        text(_HEADER_SELECT + " WHERE r.id = :run_id GROUP BY r.id, r.name, r.received_at"),
        {"run_id": run_id},
    ).first()
    if row is None:
        return None
    body = _header(row)
    suite_rows = session.execute(text(_SUITES_SELECT), {"run_id": run_id}).all()
    cases_by_suite: dict[int, list[dict]] = {}
    if suite_rows:
        case_rows = session.execute(
            text(_CASES_SELECT).bindparams(
                bindparam("suite_ids", expanding=True)
            ),
            {"suite_ids": [s.id for s in suite_rows]},
        ).all()
        for case_row in case_rows:
            cases_by_suite.setdefault(case_row.testsuite_run_id, []).append(_test(case_row))
    body["suites"] = [
        {
            "id": s.id,
            "name": s.name,
            "duration_seconds": _secs(s.duration),
            "tests": cases_by_suite.get(s.id, []),
        }
        for s in suite_rows
    ]
    return body
