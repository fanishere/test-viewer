"""Unit tests for the pure JUnit XML parser in app.junit (SHU-156)."""
from datetime import datetime, timezone

import pytest

from app.junit import JUnitParseError, parse_upload

UTC = timezone.utc


def parse(*files):
    """files are (filename, xml_bytes) tuples."""
    return parse_upload(list(files))


SUITE = b"""<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="unit" hostname="host-a" timestamp="2026-12-09T10:00:00Z" time="3.0">
  <testcase name="t1" classname="tests.test_mod" time="1.5"/>
  <testcase name="t2" time="1.0">
    <failure message="boom" type="AssertionError">trace text</failure>
  </testcase>
  <testcase name="t3">
    <skipped type="skip" message="later">because</skipped>
  </testcase>
</testsuite>
"""


def test_single_testsuite_root_basic():
    up = parse(("a.xml", SUITE))
    assert up.run_name is None
    assert len(up.suites) == 1
    s = up.suites[0]
    assert s.name == "unit"
    assert s.host == "host-a"
    assert s.start_at == datetime(2026, 12, 9, 10, 0, 0, tzinfo=UTC)
    assert s.duration_s == 3.0
    assert s.end_at == datetime(2026, 12, 9, 10, 0, 3, tzinfo=UTC)
    t1, t2, t3 = s.cases
    assert t1.result == "PASSED"
    assert t1.classname == "tests.test_mod"
    assert t1.duration_s == 1.5
    assert t1.start_at == datetime(2026, 12, 9, 10, 0, 0, tzinfo=UTC)
    assert t1.end_at == datetime(2026, 12, 9, 10, 0, 1, 500000, tzinfo=UTC)
    assert t2.result == "FAILED"
    assert t2.start_at == datetime(2026, 12, 9, 10, 0, 1, 500000, tzinfo=UTC)
    assert t2.end_at == datetime(2026, 12, 9, 10, 0, 2, 500000, tzinfo=UTC)
    assert t2.failures == [
        {"kind": "failure", "type": "AssertionError", "message": "boom", "trace": "trace text"}
    ]
    assert t3.result == "SKIPPED"
    assert t3.skip == {"type": "skip", "message": "later", "reason": "because"}
    assert t3.failures == []
    # start derived from preceding siblings; end None because no @time
    assert t3.start_at == datetime(2026, 12, 9, 10, 0, 2, 500000, tzinfo=UTC)
    assert t3.end_at is None
    assert t3.duration_s is None


def test_error_beats_failure_and_both_stored_in_order():
    xml = b"""<testsuite name="s">
  <testcase name="c1">
    <failure message="f1">trace-f1</failure>
    <error message="e1">trace-e1</error>
  </testcase>
  <testcase name="c2">
    <skipped message="s1"/>
  </testcase>
</testsuite>"""
    up = parse(("a.xml", xml))
    c1, c2 = up.suites[0].cases
    assert c1.result == "ERROR"
    assert c1.failures == [
        {"kind": "failure", "type": None, "message": "f1", "trace": "trace-f1"},
        {"kind": "error", "type": None, "message": "e1", "trace": "trace-e1"},
    ]
    assert c2.result == "SKIPPED"
    assert c2.failures == []
    assert c2.skip == {"type": None, "message": "s1", "reason": None}


def test_nested_testsuites_flattened_with_prefix():
    xml = b"""<testsuites>
  <testsuite name="outer">
    <testcase name="a"/>
    <testsuite name="inner">
      <testcase name="b"/>
    </testsuite>
  </testsuite>
</testsuites>"""
    up = parse(("a.xml", xml))
    assert [s.name for s in up.suites] == ["outer", "outer :: inner"]
    assert [c.name for c in up.suites[0].cases] == ["a"]
    assert [c.name for c in up.suites[1].cases] == ["b"]


def test_suite_end_from_case_sum_when_suite_time_absent():
    xml = b"""<testsuite name="s" timestamp="2026-12-09T10:00:00Z">
  <testcase name="a" time="1.0"/>
  <testcase name="b" time="0.5"/>
</testsuite>"""
    up = parse(("a.xml", xml))
    s = up.suites[0]
    assert s.duration_s is None
    assert s.end_at == datetime(2026, 12, 9, 10, 0, 1, 500000, tzinfo=UTC)


def test_no_timestamp_means_no_absolute_times():
    xml = b"""<testsuite name="s" time="9">
  <testcase name="a" time="1.0"/>
</testsuite>"""
    up = parse(("a.xml", xml))
    s = up.suites[0]
    assert s.start_at is None and s.end_at is None
    assert s.duration_s == 9.0
    assert s.cases[0].duration_s == 1.0
    assert s.cases[0].start_at is None and s.cases[0].end_at is None


def test_run_name_first_non_null_testsuites_name():
    a = b'<testsuites><testsuite name="s1"/></testsuites>'
    b = b'<testsuites name="named"><testsuite name="s2"/></testsuites>'
    up = parse(("a.xml", a), ("b.xml", b))
    assert up.run_name == "named"


def test_run_name_empty_string_is_first_non_null():
    # An empty testsuites@name is non-null; a later file's name must NOT win.
    a = b'<testsuites name=""><testsuite name="s1"/></testsuites>'
    b = b'<testsuites name="later"><testsuite name="s2"/></testsuites>'
    up = parse(("a.xml", a), ("b.xml", b))
    assert up.run_name == ""


def test_host_fill_down_from_first_non_null():
    a = b'<testsuite name="s1" hostname="host-a"/>'
    b = b'<testsuite name="s2"/>'
    c = b'<testsuite name="s3" hostname="host-c"/>'
    up = parse(("a.xml", a), ("b.xml", b), ("c.xml", c))
    assert [s.host for s in up.suites] == ["host-a", "host-a", "host-c"]


def test_same_name_suites_across_files_stay_separate():
    a = b'<testsuite name="dup"><testcase name="a"/></testsuite>'
    up = parse(("a.xml", a), ("b.xml", a))
    assert len(up.suites) == 2
    assert all(s.name == "dup" for s in up.suites)


def test_malformed_xml_reports_file_and_line():
    bad = b'<?xml version="1.0"?>\n<testsuite name="s">\n  <testcase name="a"></testsuite>'
    with pytest.raises(JUnitParseError) as e:
        parse(("bad.xml", bad))
    assert "bad.xml" in str(e.value)
    assert "line" in str(e.value).lower()


def test_missing_testsuite_name_rejected():
    bad = b'<testsuite timestamp="2026-12-09T10:00:00Z"/>'
    with pytest.raises(JUnitParseError) as e:
        parse(("bad.xml", bad))
    assert "name" in str(e.value)


def test_missing_testcase_name_rejected():
    bad = b'<testsuite name="s"><testcase time="1"/></testsuite>'
    with pytest.raises(JUnitParseError) as e:
        parse(("bad.xml", bad))
    # carries the originating file, per the SHU-156 error contract
    assert "bad.xml" in str(e.value)


def test_at_least_one_suite_required():
    with pytest.raises(JUnitParseError) as e:
        parse(("a.xml", b'<testsuites name="x"/>'))
    assert "suite" in str(e.value).lower()


def test_empty_file_rejected():
    with pytest.raises(JUnitParseError):
        parse(("a.xml", b""))


def test_non_junit_root_rejected():
    with pytest.raises(JUnitParseError):
        parse(("a.xml", b"<foo><bar/></foo>"))


def test_bad_timestamp_and_time_tolerated_as_absent():
    xml = (
        b'<testsuite name="s" timestamp="not-a-date" time="fast">'
        b'<testcase name="a" time="quick"/></testsuite>'
    )
    up = parse(("a.xml", xml))
    s = up.suites[0]
    assert s.start_at is None and s.end_at is None and s.duration_s is None
    assert s.cases[0].duration_s is None


def test_naive_timestamp_assumed_utc():
    xml = b'<testsuite name="s" timestamp="2026-12-09T10:00:00"><testcase name="a"/></testsuite>'
    up = parse(("a.xml", xml))
    assert up.suites[0].start_at == datetime(2026, 12, 9, 10, 0, 0, tzinfo=UTC)


def test_system_out_err_at_both_levels():
    xml = b"""<testsuite name="s">
  <testcase name="a">
    <system-out>out-1</system-out>
    <system-out>out-2</system-out>
    <system-err>err-1</system-err>
  </testcase>
  <system-out>suite-out</system-out>
  <system-err>suite-err</system-err>
</testsuite>"""
    up = parse(("a.xml", xml))
    s = up.suites[0]
    assert s.system_out == ["suite-out"]
    assert s.system_err == ["suite-err"]
    assert s.cases[0].system_out == ["out-1", "out-2"]
    assert s.cases[0].system_err == ["err-1"]


def test_external_entity_not_resolved():
    xml = (
        b'<!DOCTYPE testsuite [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>\n'
        b'<testsuite name="s"><testcase name="a">&xxe;</testcase></testsuite>'
    )
    up = parse(("a.xml", xml))
    assert up.suites[0].cases[0].result == "PASSED"


def test_undefined_entity_rejected():
    xml = b'<testsuite name="s"><testcase name="a">&oops;</testcase></testsuite>'
    with pytest.raises(JUnitParseError):
        parse(("a.xml", xml))
