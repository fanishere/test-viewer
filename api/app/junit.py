"""Pure JUnit XML parsing for the ingest endpoint (SHU-156).

No I/O and no DB here: bytes in, row dataclasses out, so the parsing rules
are testable without Postgres. Every validation problem raises
``JUnitParseError`` with a user-facing message that names the originating
file and line number.

Parsing contract (Jenkins JUnit XSD, tolerant where reporters diverge):
- strict only on XML well-formedness, required ``name`` attributes
  (``testsuite@name``, ``testcase@name``), and >= 1 suite per upload;
- unknown elements/attributes are tolerated;
- reporter count attributes are never trusted — totals are recomputed
  from the parsed rows by callers;
- ``result`` comes from child-element presence (error > failure > skipped
  > passed), never from attributes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from lxml import etree

# Hardened parser flags per the ingest security review: no entity
# expansion, no network fetches, no gigantic-tree relaxation.
_PARSER_KWARGS = dict(resolve_entities=False, no_network=True, huge_tree=False)


class JUnitParseError(ValueError):
    """User-facing parse/validation failure; surfaces as HTTP 400."""


@dataclass
class CaseRow:
    name: str
    classname: str | None
    duration_s: float | None
    start_at: datetime | None
    end_at: datetime | None
    result: str
    failures: list[dict]
    skip: dict | None
    system_out: list[str]
    system_err: list[str]


@dataclass
class SuiteRow:
    name: str
    host: str | None
    start_at: datetime | None
    end_at: datetime | None
    duration_s: float | None
    system_out: list[str]
    system_err: list[str]
    cases: list[CaseRow]


@dataclass
class Upload:
    """All suites across every file in one upload, plus promoted run metadata."""

    run_name: str | None  # first non-null testsuites@name across files
    host: str | None  # first non-null hostname, filled down to suites
    suites: list[SuiteRow]

    def totals(self) -> dict[str, int]:
        counts = {"tests": 0, "passed": 0, "failed": 0, "errored": 0, "skipped": 0}
        for suite in self.suites:
            for case in suite.cases:
                counts["tests"] += 1
                counts[{"PASSED": "passed", "FAILED": "failed", "ERROR": "errored", "SKIPPED": "skipped"}[case.result]] += 1
        return counts


def parse_upload(files: list[tuple[str, bytes]]) -> Upload:
    """Parse every (filename, xml_bytes) pair; raise JUnitParseError on the
    first problem. Nothing is returned partially — callers persist only on
    success, so a raise means nothing should be written."""
    suites: list[SuiteRow] = []
    run_name: str | None = None
    for filename, data in files:
        root = _parse_xml(filename, data)
        if root.tag == "testsuite":
            suites.extend(_suites_from(root, prefix="", filename=filename))
        elif root.tag == "testsuites":
            if run_name is None and root.get("name") is not None:
                run_name = root.get("name")
            for child in root:
                if _tag(child) == "testsuite":
                    suites.extend(_suites_from(child, prefix="", filename=filename))
        else:
            raise JUnitParseError(
                f"{filename}: root element must be <testsuite> or <testsuites>, got <{root.tag}>"
            )
    if not suites:
        raise JUnitParseError("Upload contains no test suites.")
    host = next((s.host for s in suites if s.host is not None), None)
    for suite in suites:
        if suite.host is None:
            suite.host = host
    return Upload(run_name=run_name, host=host, suites=suites)


def _parse_xml(filename: str, data: bytes) -> etree._Element:
    try:
        root = etree.fromstring(data, parser=etree.XMLParser(**_PARSER_KWARGS))
    except etree.XMLSyntaxError as exc:
        line = _error_line(exc)
        where = f"line {line}: " if line else ""
        msg = getattr(exc, "msg", None) or str(exc).split("(")[0].strip()
        raise JUnitParseError(f"{filename}: {where}{msg}") from None
    return root


def _suites_from(el: etree._Element, prefix: str, filename: str) -> list[SuiteRow]:
    """One testsuite element -> [suite, ...nested suites]; parent first.

    Nested testsuites are flattened with `parent :: child` names; suites with
    the same name (nested or across files) stay separate rows — no merging.
    """
    name = el.get("name")
    if not name:
        raise JUnitParseError(
            f"{filename}: line {_line(el)}: <testsuite> element is missing the required 'name' attribute"
        )
    full_name = f"{prefix} :: {name}" if prefix else name
    start_at = _parse_timestamp(el.get("timestamp"))
    duration_s = _parse_time(el.get("time"))

    cases: list[CaseRow] = []
    nested: list[SuiteRow] = []
    system_out: list[str] = []
    system_err: list[str] = []
    elapsed_s = 0.0  # sum of preceding sibling case durations, for start_at
    for child in el:
        tag = _tag(child)
        if tag == "testcase":
            cases.append(_case_from(child, suite_start=start_at, elapsed_s=elapsed_s, filename=filename))
            elapsed_s += cases[-1].duration_s or 0.0
        elif tag == "testsuite":
            nested.extend(_suites_from(child, prefix=full_name, filename=filename))
        elif tag == "system-out":
            system_out.append(_text(child) or "")
        elif tag == "system-err":
            system_err.append(_text(child) or "")
        # properties and any unknown children: tolerated, ignored

    if start_at is None:
        end_at = None
    elif duration_s is not None:
        end_at = start_at + timedelta(seconds=duration_s)
    else:
        end_at = start_at + timedelta(seconds=elapsed_s)
    suite = SuiteRow(
        name=full_name,
        host=el.get("hostname"),
        start_at=start_at,
        end_at=end_at,
        duration_s=duration_s,
        system_out=system_out,
        system_err=system_err,
        cases=cases,
    )
    return [suite, *nested]


def _case_from(
    el: etree._Element, suite_start: datetime | None, elapsed_s: float, filename: str
) -> CaseRow:
    name = el.get("name")
    if not name:
        line = _line(el)
        where = f"line {line}: " if line else ""
        raise JUnitParseError(
            f"{filename}: {where}<testcase> element is missing the required 'name' attribute"
        )
    duration_s = _parse_time(el.get("time"))
    # Per-case absolute times are derived, never read from the file.
    start_at = (
        suite_start + timedelta(seconds=elapsed_s) if suite_start is not None else None
    )
    end_at = (
        start_at + timedelta(seconds=duration_s)
        if start_at is not None and duration_s is not None
        else None
    )

    failures: list[dict] = []
    skip: dict | None = None
    system_out: list[str] = []
    system_err: list[str] = []
    for child in el:
        tag = _tag(child)
        if tag == "failure":
            failures.append(_fault(child, kind="failure"))
        elif tag == "error":
            failures.append(_fault(child, kind="error"))
        elif tag == "skipped" and skip is None:
            # XSD cardinality 0..1; a skip is an outcome, not a fault, so it
            # is stored separately from failures.
            skip = {
                "type": child.get("type"),
                "message": child.get("message"),
                "reason": _text(child),
            }
        elif tag == "system-out":
            system_out.append(_text(child) or "")
        elif tag == "system-err":
            system_err.append(_text(child) or "")

    if any(f["kind"] == "error" for f in failures):
        result = "ERROR"
    elif any(f["kind"] == "failure" for f in failures):
        result = "FAILED"
    elif skip is not None:
        result = "SKIPPED"
    else:
        result = "PASSED"
    return CaseRow(
        name=name,
        classname=el.get("classname"),
        duration_s=duration_s,
        start_at=start_at,
        end_at=end_at,
        result=result,
        failures=failures,
        skip=skip,
        system_out=system_out,
        system_err=system_err,
    )


def _fault(el: etree._Element, kind: str) -> dict:
    return {
        "kind": kind,
        "type": el.get("type"),
        "message": el.get("message"),
        "trace": _text(el),
    }


def _text(el: etree._Element) -> str | None:
    text = "".join(el.itertext()).strip()
    return text or None


def _parse_time(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None  # malformed durations are tolerated as absent


def _parse_timestamp(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        ts = datetime.fromisoformat(value)
    except ValueError:
        return None  # malformed timestamps are tolerated as absent
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)  # naive timestamps assumed UTC
    return ts


def _tag(el: etree._Element) -> str | None:
    # Comments/PIs/entity refs have non-string tags; treat as unknown.
    return el.tag if isinstance(el.tag, str) else None


def _line(el: etree._Element) -> int | None:
    line = getattr(el, "sourceline", None)
    return line if isinstance(line, int) and line > 0 else None


def _error_line(exc: etree.XMLSyntaxError) -> int | None:
    for attr in ("lineno", "line"):
        value = getattr(exc, attr, None)
        if isinstance(value, int) and value > 0:
            return value
    position = getattr(exc, "position", None)
    if position and isinstance(position[0], int) and position[0] > 0:
        return position[0]
    match = re.search(r"line (\d+)", str(exc))
    return int(match.group(1)) if match else None
