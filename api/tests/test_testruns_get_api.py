"""Endpoint tests for the GET /api/testruns endpoints (SHU-152).

Contract per SHU-153 §3 (authoritative, settled in design review
2026-12-09): flat envelope {runs[], page, per_page, total}; per-run
{id, name?, received_at, totals{tests,passed,failed,errors,skipped},
suites, duration_s?, host?}; totals/suites recomputed from stored rows;
host = first non-null suite host; duration_s = SUM(end_at - start_at)
over case intervals rolled up, NULL when every suite is NULL; order
received_at DESC, id DESC; page clamped to 1..totalPages with
missing/non-numeric → 1. Detail adds suites[] (array, ordered by id)
with lowercase results and failure{type,message,trace}|null per test.

Run against the local dockerized Postgres on :5500 (same convention as
test_testruns_api.py). Fixtures TRUNCATE the three tables and insert per
test, per the ticket.
"""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text
from sqlmodel import Session

from app import db
from app.models import TestCaseRun, TestRun, TestSuiteRun

UTC = timezone.utc

RUN_KEYS = {"id", "name", "received_at", "totals", "suites", "duration_s", "host"}
TOTALS_KEYS = {"tests", "passed", "failed", "errors", "skipped"}


def dt(*args) -> datetime:
    return datetime(*args, tzinfo=UTC)


def truncate(session: Session) -> None:
    session.execute(text("TRUNCATE TABLE test_case_run, test_suite_run, test_run"))
    session.commit()


@pytest.fixture()
def empty_db():
    with Session(db.engine) as session:
        truncate(session)


def case(name, result, duration_s=None, *, failures=None, skip=None,
         system_out=None, system_err=None):
    return {
        "name": name,
        "result": result,
        "duration_s": duration_s,
        "failures": failures,
        "skip": skip,
        "system_out": system_out,
        "system_err": system_err,
    }


def add_run(session: Session, *, name, received_at, suites) -> int:
    """Insert one run with its suites/cases; case start/end are derived
    exactly like the parser does: sequential from the suite start, with a
    NULL duration leaving NULL timestamps (a NULL case interval)."""
    run = TestRun(name=name, received_at=received_at)
    session.add(run)
    session.flush()
    assert run.id is not None
    for spec in suites:
        cases = spec["cases"]
        total = sum(c["duration_s"] or 0 for c in cases)
        suite = TestSuiteRun(
            name=spec["name"],
            testrun_id=run.id,
            host=spec.get("host"),
            start_at=received_at,
            end_at=received_at + timedelta(seconds=total),
            duration_s=total,
        )
        session.add(suite)
        session.flush()
        assert suite.id is not None
        elapsed = 0.0
        for c in cases:
            d = c["duration_s"]
            start = received_at + timedelta(seconds=elapsed) if d is not None else None
            end = received_at + timedelta(seconds=elapsed + d) if d is not None else None
            session.add(
                TestCaseRun(
                    name=c["name"],
                    classname=None,
                    duration_s=d,
                    start_at=start,
                    end_at=end,
                    result=c["result"],
                    testsuite_run_id=suite.id,
                    failures=c["failures"] or [],
                    skip=c["skip"],
                    system_out=c["system_out"] or [],
                    system_err=c["system_err"] or [],
                )
            )
            elapsed += d or 0
    session.commit()
    return run.id


# One run with every interesting shape: two suites (host on the first
# only), 2 passed + 1 failed + 1 error + 1 skipped, a NULL-interval case,
# failure payloads, system-out/err arrays.
ALPHA = dict(
    name="alpha",
    received_at=dt(2026, 12, 1, 10, 0),
    suites=[
        {
            "name": "auth.api",
            "host": "host-a",
            "cases": [
                case("p1", "PASSED", 1.0),
                case(
                    "f1",
                    "FAILED",
                    2.0,
                    failures=[
                        {
                            "kind": "failure",
                            "type": "AssertionError",
                            "message": "boom",
                            "trace": "line1\nline2",
                        }
                    ],
                    system_out=["out-a", "out-b"],
                ),
            ],
        },
        {
            "name": "store.db",
            "host": None,
            "cases": [
                case(
                    "e1",
                    "ERROR",
                    0.5,
                    failures=[
                        {
                            "kind": "error",
                            "type": "ConnError",
                            "message": "no conn",
                            "trace": "trace-e",
                        }
                    ],
                ),
                case("k1", "SKIPPED", None, skip={"type": "skip", "message": "later", "reason": "because"}),
                case("p2", "PASSED", 1.5, system_err=["err-one"]),
            ],
        },
    ],
)
# Unnamed run, distinct host.
BETA = dict(
    name=None,
    received_at=dt(2026, 12, 2, 10, 0),
    suites=[{"name": "solo", "host": "host-b", "cases": [case("only", "PASSED", 0.25)]}],
)
# Same received_at as beta (id tiebreak), skipped-only, no host, no intervals.
GAMMA = dict(
    name="gamma",
    received_at=dt(2026, 12, 2, 10, 0),
    suites=[
        {
            "name": "skips",
            "host": None,
            "cases": [case("s1", "SKIPPED", None), case("s2", "SKIPPED", None)],
        }
    ],
)


def seed_core(session: Session) -> dict[str, int]:
    ids = {}
    for key, spec in (("alpha", ALPHA), ("beta", BETA), ("gamma", GAMMA)):
        ids[key] = add_run(session, **spec)
    return ids


@pytest.fixture()
def seeded_list():
    """25 runs total: alpha/beta/gamma plus 22 older single-case fillers."""
    with Session(db.engine) as session:
        truncate(session)
        ids = seed_core(session)
        for i in range(22):
            add_run(
                session,
                name=f"fill-{i:02d}",
                received_at=dt(2026, 11, 1, 0, i),
                suites=[{"name": f"unit-{i}", "host": None,
                         "cases": [case("t", "PASSED", 0.1)]}],
            )
    yield ids


@pytest.fixture()
def seeded_detail():
    with Session(db.engine) as session:
        truncate(session)
        ids = seed_core(session)
        ids["bare"] = add_run(
            session, name="bare", received_at=dt(2026, 12, 3, 9, 0), suites=[]
        )
    yield ids


# ---------------------------------------------------------------------------
# GET /api/testruns — list


def test_list_empty_envelope(client, empty_db):
    r = client.get("/api/testruns")
    assert r.status_code == 200
    assert r.json() == {"runs": [], "page": 1, "per_page": 10, "total": 0}


def test_list_empty_clamps_page_to_one(client, empty_db):
    r = client.get("/api/testruns", params={"page": 7})
    assert r.status_code == 200
    assert r.json()["page"] == 1


def test_list_newest_first_with_id_tiebreak(client, seeded_list):
    r = client.get("/api/testruns", params={"page": 1, "per_page": 3})
    assert r.status_code == 200
    # gamma and beta share received_at; the later-inserted (higher id) wins.
    assert [row["name"] for row in r.json()["runs"]] == ["gamma", None, "alpha"]


def test_list_page_math_on_seeded_set(client, seeded_list):
    r = client.get("/api/testruns", params={"page": 3, "per_page": 10})
    body = r.json()
    assert set(body) == {"runs", "page", "per_page", "total"}  # flat envelope
    assert (body["page"], body["per_page"], body["total"]) == (3, 10, 25)
    assert len(body["runs"]) == 5  # rows 21..25
    # fills are inserted oldest-first, so descending order gives page 3
    # fill-04 → fill-00
    assert body["runs"][0]["name"] == "fill-04"
    assert body["runs"][-1]["name"] == "fill-00"


def test_list_defaults_applied(client, seeded_list):
    body = client.get("/api/testruns").json()
    assert body["page"] == 1
    assert body["per_page"] == 10
    assert len(body["runs"]) == 10


def test_list_page_clamped_to_last_page(client, seeded_list):
    body = client.get("/api/testruns", params={"page": 999}).json()
    assert body["page"] == 3  # ceil(25/10)
    assert len(body["runs"]) == 5


def test_list_page_missing_non_numeric_or_out_of_range_low(client, seeded_list):
    for bad in ("abc", "1.5", "0", "-3", ""):
        body = client.get("/api/testruns", params={"page": bad}).json()
        assert body["page"] == 1, bad


def test_list_per_page_bounds_422(client, seeded_list):
    for bad in ("0", "101", "abc", ""):
        r = client.get("/api/testruns", params={"per_page": bad})
        assert r.status_code == 422, bad
    for ok in ("1", "100"):
        r = client.get("/api/testruns", params={"per_page": ok})
        assert r.status_code == 200, ok


def test_list_both_slash_spellings(client, seeded_list):
    a = client.get("/api/testruns", params={"per_page": 5}).json()
    b = client.get("/api/testruns/", params={"per_page": 5}).json()
    assert a == b


def test_list_row_shape_and_recomputed_values(client, seeded_list):
    body = client.get("/api/testruns", params={"per_page": 3}).json()
    gamma, beta, alpha = body["runs"]
    for row in (gamma, beta, alpha):
        assert set(row) == RUN_KEYS
        assert set(row["totals"]) == TOTALS_KEYS
    assert alpha["received_at"] == "2026-12-01T10:00:00Z"
    assert alpha["totals"] == {"tests": 5, "passed": 2, "failed": 1, "errors": 1, "skipped": 1}
    assert alpha["suites"] == 2
    assert alpha["host"] == "host-a"  # first non-null suite host
    # duration rolls up case intervals: 1.0 + 2.0 + 0.5 + 1.5; the NULL
    # interval of the skipped case contributes nothing.
    assert alpha["duration_s"] == pytest.approx(5.0)
    assert beta["name"] is None
    assert beta["host"] == "host-b"
    assert beta["duration_s"] == pytest.approx(0.25)
    assert gamma["host"] is None
    assert gamma["duration_s"] is None  # every suite NULL → NULL


def test_list_skipped_only_run_derives_passed(client, seeded_list):
    """Verdict rule: verdict is derived client-side as failed+errors>0 →
    FAILED (per SHU-153 §3), so a skipped-only run must show zeros that
    make it read PASSED."""
    gamma = client.get("/api/testruns", params={"per_page": 1}).json()["runs"][0]
    assert gamma["totals"]["failed"] == 0
    assert gamma["totals"]["errors"] == 0
    assert gamma["totals"]["skipped"] == 2
    assert gamma["totals"]["tests"] == 2


# ---------------------------------------------------------------------------
# GET /api/testruns/{id} — detail


def test_detail_404(client, seeded_detail):
    r = client.get("/api/testruns/999999")
    assert r.status_code == 404
    assert r.json() == {"detail": "test run not found"}


def test_detail_golden_shape(client, seeded_detail):
    r = client.get(f"/api/testruns/{seeded_detail['alpha']}")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == RUN_KEYS  # header: same fields as a list row
    assert body["name"] == "alpha"
    assert body["received_at"] == "2026-12-01T10:00:00Z"
    assert body["totals"] == {"tests": 5, "passed": 2, "failed": 1, "errors": 1, "skipped": 1}
    t = body["totals"]
    assert t["passed"] + t["failed"] + t["errors"] + t["skipped"] == t["tests"]
    assert body["host"] == "host-a"
    assert body["duration_s"] == pytest.approx(5.0)

    suites = body["suites"]
    assert isinstance(suites, list) and len(suites) == 2
    assert [s["id"] for s in suites] == sorted(s["id"] for s in suites)  # ordered by id
    assert [s["name"] for s in suites] == ["auth.api", "store.db"]
    assert set(suites[0]) == {"id", "name", "duration_seconds", "tests"}
    assert suites[0]["duration_seconds"] == pytest.approx(3.0)  # 1.0 + 2.0
    assert suites[1]["duration_seconds"] == pytest.approx(2.0)  # 0.5 + 1.5

    tests = suites[0]["tests"]
    assert [c["name"] for c in tests] == ["p1", "f1"]
    assert set(tests[0]) == {"id", "name", "result", "duration_seconds",
                             "failure", "skip", "system_out", "system_err"}
    assert tests[0]["result"] == "passed"  # lowercase
    assert tests[0]["failure"] is None
    assert tests[0]["skip"] is None
    assert tests[0]["system_out"] is None
    assert tests[0]["system_err"] is None
    f1 = tests[1]
    assert f1["result"] == "failed"
    assert f1["duration_seconds"] == pytest.approx(2.0)
    assert f1["failure"] == {"type": "AssertionError", "message": "boom", "trace": "line1\nline2"}
    assert f1["system_out"] == "out-a\nout-b"  # array joined with newlines
    assert f1["system_err"] is None

    tests2 = suites[1]["tests"]
    assert [c["name"] for c in tests2] == ["e1", "k1", "p2"]
    assert tests2[0]["result"] == "error"
    assert tests2[0]["failure"] == {"type": "ConnError", "message": "no conn", "trace": "trace-e"}
    assert tests2[0]["skip"] is None
    assert tests2[1]["result"] == "skipped"
    assert tests2[1]["failure"] is None
    assert tests2[1]["skip"] == {"type": "skip", "message": "later", "reason": "because"}
    assert tests2[1]["duration_seconds"] is None  # NULL interval → null
    assert tests2[2]["result"] == "passed"
    assert tests2[2]["system_err"] == "err-one"
    assert tests2[2]["system_out"] is None


def test_detail_skip_passes_through_stored_jsonb(client, seeded_detail):
    """A skip object with missing keys still emits the stable key set;
    the reason fallback (message null) survives the round trip."""
    with Session(db.engine) as session:
        truncate(session)
        run_id = add_run(
            session,
            name="skips",
            received_at=dt(2026, 12, 4, 8, 0),
            suites=[
                {
                    "name": "only",
                    "host": None,
                    "cases": [
                        case("r1", "SKIPPED", None, skip={"type": "Assumption", "message": None, "reason": "assumption false"}),
                        case("r2", "SKIPPED", None, skip={"type": "Skipped"}),
                    ],
                }
            ],
        )
    body = client.get(f"/api/testruns/{run_id}").json()
    skips = [c["skip"] for s in body["suites"] for c in s["tests"]]
    assert skips == [
        {"type": "Assumption", "message": None, "reason": "assumption false"},
        {"type": "Skipped", "message": None, "reason": None},
    ]


def test_detail_skipped_only_run(client, seeded_detail):
    body = client.get(f"/api/testruns/{seeded_detail['gamma']}").json()
    assert body["totals"] == {"tests": 2, "passed": 0, "failed": 0, "errors": 0, "skipped": 2}
    results = [c["result"] for s in body["suites"] for c in s["tests"]]
    assert results == ["skipped", "skipped"]


def test_detail_run_without_suites(client, seeded_detail):
    body = client.get(f"/api/testruns/{seeded_detail['bare']}").json()
    assert body["suites"] == []
    assert body["totals"] == {"tests": 0, "passed": 0, "failed": 0, "errors": 0, "skipped": 0}
    assert body["host"] is None
    assert body["duration_s"] is None


# ---------------------------------------------------------------------------
# CORS (SHU-153 §1: browser calls the API directly)


def test_cors_allows_default_origin_on_get(client, empty_db):
    r = client.get("/api/testruns", headers={"Origin": "http://localhost:3000"})
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_preflight_get(client, empty_db):
    r = client.options(
        "/api/testruns",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "GET" in r.headers["access-control-allow-methods"]


def test_cors_preflight_post_for_upload(client, empty_db):
    """The upload modal (SHU-154 §5) POSTs cross-origin; the preflight
    must allow POST for the listed dev origins."""
    r = client.options(
        "/api/testruns/",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "POST" in r.headers["access-control-allow-methods"]


def test_cors_other_origin_gets_no_allow_header(client, empty_db):
    r = client.get("/api/testruns", headers={"Origin": "http://evil.example"})
    assert r.status_code == 200
    assert "access-control-allow-origin" not in r.headers
