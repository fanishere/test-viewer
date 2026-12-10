"""Endpoint tests for POST /api/testruns/ (SHU-156).

Run against the local dockerized Postgres (same convention as
test_health.py: TestClient triggers the lifespan, which opens the engine
from POSTGRES_URL). Each test cleans up the rows it created.
"""

import io
import zipfile

import pytest
from sqlmodel import Session, select
from sqlalchemy import text

from app import db
from app.models import TestCaseRun, TestRun, TestSuiteRun


@pytest.fixture()
def cleanup_run_ids():
    ids: list[int] = []
    yield ids
    with Session(db.engine) as session:
        # FK has no ON DELETE CASCADE; delete children first.
        cases = session.exec(
            select(TestCaseRun).where(
                TestCaseRun.testsuite_run_id.in_(
                    select(TestSuiteRun.id).where(TestSuiteRun.testrun_id.in_(ids))
                )
            )
        ).all()
        for case in cases:
            session.delete(case)
        suites = session.exec(
            select(TestSuiteRun).where(TestSuiteRun.testrun_id.in_(ids))
        ).all()
        for suite in suites:
            session.delete(suite)
        runs = session.exec(select(TestRun).where(TestRun.id.in_(ids))).all()
        for run in runs:
            session.delete(run)
        session.commit()


def fetch_row(run_id: int, sql: str):
    with Session(db.engine) as session:
        row = session.execute(text(sql), {"run_id": run_id}).first()
        return row


SUITE_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="unit" hostname="host-a" timestamp="2026-12-09T10:00:00Z" time="3.0" tests="99" failures="99">
  <testcase name="t1" classname="tests.test_mod" time="1.5"/>
  <testcase name="t2" time="1.0">
    <failure message="boom" type="AssertionError">trace text</failure>
  </testcase>
  <testcase name="t3">
    <skipped type="skip" message="later">because</skipped>
  </testcase>
</testsuite>
"""


def test_post_single_xml(client, cleanup_run_ids):
    r = client.post(
        "/api/testruns/",
        files={"file": ("results.xml", SUITE_XML, "text/plain")},
        # content-type deliberately wrong: kind is decided by extension only
    )
    assert r.status_code == 201, r.text
    body = r.json()
    cleanup_run_ids.append(body["id"])
    # totals recomputed from rows, not trusted from the (lying) attributes
    assert body["totals"] == {"tests": 3, "passed": 1, "failed": 1, "errored": 0, "skipped": 1}
    assert body["name"] is None  # no name field, no testsuites@name
    assert body["received_at"].endswith("Z")

    row = fetch_row(body["id"], "SELECT count(*) FROM test_suite_run WHERE testrun_id = :run_id")
    assert row[0] == 1
    row = fetch_row(
        body["id"],
        "SELECT c.name, c.classname, c.duration_s, c.result FROM test_case_run c "
        "JOIN test_suite_run s ON c.testsuite_run_id = s.id WHERE s.testrun_id = :run_id "
        "AND c.name = 't1'",
    )
    assert row == ("t1", "tests.test_mod", 1.5, "PASSED")
    row = fetch_row(
        body["id"],
        "SELECT failures FROM test_case_run c JOIN test_suite_run s ON "
        "c.testsuite_run_id = s.id WHERE s.testrun_id = :run_id AND c.name = 't2'",
    )
    assert row[0] == [
        {"kind": "failure", "type": "AssertionError", "message": "boom", "trace": "trace text"}
    ]


def test_name_field_beats_testsuites_name(client, cleanup_run_ids):
    xml = b'<testsuites name="from-file"><testsuite name="s"><testcase name="a"/></testsuite></testsuites>'
    r = client.post(
        "/api/testruns/",
        files={"file": ("a.xml", xml, "application/xml")},
        data={"name": "given name"},
    )
    assert r.status_code == 201
    body = r.json()
    cleanup_run_ids.append(body["id"])
    assert body["name"] == "given name"


def test_run_name_from_testsuites_when_no_field(client, cleanup_run_ids):
    xml = b'<testsuites name="from-file"><testsuite name="s"><testcase name="a"/></testsuite></testsuites>'
    r = client.post("/api/testruns/", files={"file": ("a.xml", xml, "application/xml")})
    assert r.status_code == 201
    body = r.json()
    cleanup_run_ids.append(body["id"])
    assert body["name"] == "from-file"


def test_two_xml_files_one_run(client, cleanup_run_ids):
    other = b'<testsuite name="s2" hostname="host-b"><testcase name="x"/></testsuite>'
    r = client.post(
        "/api/testruns/",
        files=[
            ("files", ("a.xml", SUITE_XML, "application/xml")),
            ("files", ("b.xml", other, "application/xml")),
        ],
    )
    assert r.status_code == 201
    body = r.json()
    cleanup_run_ids.append(body["id"])
    assert body["totals"]["tests"] == 4
    assert fetch_row(body["id"], "SELECT count(*) FROM test_suite_run WHERE testrun_id = :run_id")[0] == 2


def test_post_zip_ignores_dirs_and_macos_junk(client, cleanup_run_ids):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("__MACOSX/results.xml", b"junk")
        zf.writestr("junk/.DS_Store", b"junk")
        zf.writestr("results/", "")  # directory entry
        zf.writestr("results/results.xml", SUITE_XML)
    r = client.post(
        "/api/testruns/", files={"file": ("bundle.zip", buf.getvalue(), "application/zip")}
    )
    assert r.status_code == 201, r.text
    body = r.json()
    cleanup_run_ids.append(body["id"])
    assert body["totals"] == {"tests": 3, "passed": 1, "failed": 1, "errored": 0, "skipped": 1}


def test_post_zip_junk_match_is_componentwise(client, cleanup_run_ids):
    # Names that merely CONTAIN junk substrings are legitimate entries and
    # must be parsed, not ignored.
    xml = b'<testsuite name="s"><testcase name="a"/></testsuite>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("report.DS_Store.xml", xml)
        zf.writestr("pre__MACOSX/x.xml", xml)
    r = client.post(
        "/api/testruns/", files={"file": ("bundle.zip", buf.getvalue(), "application/zip")}
    )
    assert r.status_code == 201, r.text
    body = r.json()
    cleanup_run_ids.append(body["id"])
    assert body["totals"]["tests"] == 2


def test_zip_plus_xml_rejected(client):
    before = run_count()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("a.xml", SUITE_XML)
    r = client.post(
        "/api/testruns/",
        files=[
            ("files", ("b.zip", buf.getvalue(), "application/zip")),
            ("files", ("a.xml", SUITE_XML, "application/xml")),
        ],
    )
    assert r.status_code == 400
    assert r.json() == {
        "status": 400,
        "errors": [{"message": "Upload xml file or zip of xml files only."}],
    }
    assert run_count() == before


def test_two_zips_rejected(client):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("a.xml", SUITE_XML)
    r = client.post(
        "/api/testruns/",
        files=[
            ("files", ("a.zip", buf.getvalue(), "application/zip")),
            ("files", ("b.zip", buf.getvalue(), "application/zip")),
        ],
    )
    assert r.status_code == 400
    assert r.json()["errors"][0]["message"] == "Upload xml file or zip of xml files only."


def test_wrong_extension_rejected(client):
    r = client.post("/api/testruns/", files={"file": ("a.txt", SUITE_XML, "text/plain")})
    assert r.status_code == 400
    assert r.json() == {
        "status": 400,
        "errors": [{"message": "Upload xml file or zip of xml files only."}],
    }


def test_uppercase_extension_accepted(client, cleanup_run_ids):
    r = client.post("/api/testruns/", files={"file": ("A.XML", SUITE_XML, "application/xml")})
    assert r.status_code == 201
    cleanup_run_ids.append(r.json()["id"])


def test_no_files_rejected(client):
    r = client.post("/api/testruns/", data={"name": "empty"})
    assert r.status_code == 400
    assert r.json()["errors"][0]["message"] == "Upload xml file or zip of xml files only."


def test_malformed_multipart_rejected_as_400(client):
    r = client.post(
        "/api/testruns/",
        content=b"--b\r\nnot a valid multipart body\r\n",
        headers={"Content-Type": "multipart/form-data; boundary=b"},
    )
    assert r.status_code == 400
    assert r.json()["status"] == 400
    assert r.json()["errors"][0]["message"]


def test_oversize_upload_rejected(client, monkeypatch):
    from app import testruns

    monkeypatch.setattr(testruns, "MAX_UPLOAD_BYTES", 100)
    r = client.post("/api/testruns/", files={"file": ("big.xml", b"x" * 200, "application/xml")})
    assert r.status_code == 400
    assert r.json()["errors"][0]["message"] == "Upload exceeds 30 MB limit."


def test_exactly_limit_upload_rejected(client, monkeypatch):
    # Spec: "total upload size < 30 MB" — the boundary itself is rejected.
    from app import testruns

    monkeypatch.setattr(testruns, "MAX_UPLOAD_BYTES", 100)
    r = client.post("/api/testruns/", files={"file": ("big.xml", b"x" * 100, "application/xml")})
    assert r.status_code == 400
    assert r.json()["errors"][0]["message"] == "Upload exceeds 30 MB limit."


def test_zip_bomb_guard(client, monkeypatch):
    from app import testruns

    monkeypatch.setattr(testruns, "MAX_UNCOMPRESSED_BYTES", 1000)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("big.xml", b" " * 5000)
    r = client.post(
        "/api/testruns/", files={"file": ("bomb.zip", buf.getvalue(), "application/zip")}
    )
    assert r.status_code == 400
    assert "100 MB" in r.json()["errors"][0]["message"]


def test_zip_with_non_xml_entry_rejected(client):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("a.xml", SUITE_XML)
        zf.writestr("evil.exe", b"MZ")
    r = client.post(
        "/api/testruns/", files={"file": ("b.zip", buf.getvalue(), "application/zip")}
    )
    assert r.status_code == 400
    assert "evil.exe" in r.json()["errors"][0]["message"]


def test_zip_with_only_junk_rejected(client):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("__MACOSX/a.xml", b"junk")
        zf.writestr(".DS_Store", b"junk")
    r = client.post(
        "/api/testruns/", files={"file": ("b.zip", buf.getvalue(), "application/zip")}
    )
    assert r.status_code == 400
    assert "no xml" in r.json()["errors"][0]["message"]


def test_invalid_zip_bytes_rejected(client):
    r = client.post(
        "/api/testruns/", files={"file": ("b.zip", b"not a zip", "application/zip")}
    )
    assert r.status_code == 400
    assert "not a valid zip" in r.json()["errors"][0]["message"]


def test_parse_error_is_400_with_file_and_line(client):
    bad = b'<?xml version="1.0"?>\n<testsuite name="s">\n  <testcase name="a"></testsuite>'
    before = run_count()
    r = client.post("/api/testruns/", files={"file": ("bad.xml", bad, "application/xml")})
    assert r.status_code == 400
    message = r.json()["errors"][0]["message"]
    assert "bad.xml" in message and "line" in message
    assert run_count() == before  # fail fast: nothing persisted


def test_second_file_failure_preserves_first(client):
    """Nothing persists unless EVERY file parses."""
    good = b'<testsuite name="ok"><testcase name="a"/></testsuite>'
    bad = b"<not-junit/>"
    before = run_count()
    r = client.post(
        "/api/testruns/",
        files=[
            ("files", ("good.xml", good, "application/xml")),
            ("files", ("bad.xml", bad, "application/xml")),
        ],
    )
    assert r.status_code == 400
    assert "bad.xml" in r.json()["errors"][0]["message"]
    assert run_count() == before


def test_every_post_creates_new_run(client, cleanup_run_ids):
    xml = b'<testsuite name="s"><testcase name="a"/></testsuite>'
    r1 = client.post("/api/testruns/", files={"file": ("a.xml", xml, "application/xml")})
    r2 = client.post("/api/testruns/", files={"file": ("a.xml", xml, "application/xml")})
    assert r1.status_code == r2.status_code == 201
    assert r1.json()["id"] != r2.json()["id"]
    cleanup_run_ids.extend([r1.json()["id"], r2.json()["id"]])


def run_count() -> int:
    with Session(db.engine) as session:
        return session.execute(text("SELECT count(*) FROM test_run")).scalar_one()
