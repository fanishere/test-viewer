"""Persistence for parsed JUnit uploads (SHU-156), via SQLModel ORM.

Called only after ``parse_upload`` has fully succeeded. The whole upload
is written in one session transaction — ``persist_run`` commits on
success; any error propagates and the session context manager rolls
back, so a run is written atomically or not at all.
"""

from __future__ import annotations

from datetime import datetime

from sqlmodel import Session

from app.junit import Upload
from app.models import TestCaseRun, TestRun, TestSuiteRun


def persist_run(session: Session, upload: Upload, name: str | None) -> tuple[int, datetime]:
    """Write the whole upload; return (run_id, received_at).

    Run-level ``host`` is promoted from the first non-null suite hostname
    (already filled down by the parser) and written onto each suite row.
    """
    run = TestRun(name=name)  # source_files_url stays NULL (future ticket)
    session.add(run)
    session.flush()  # assigns run.id and received_at (server default)
    assert run.id is not None and run.received_at is not None
    for suite in upload.suites:
        suite_row = TestSuiteRun(
            name=suite.name,
            testrun_id=run.id,
            host=suite.host,
            start_at=suite.start_at,
            end_at=suite.end_at,
            duration_s=suite.duration_s,
            system_out=suite.system_out or None,
            system_err=suite.system_err or None,
        )
        session.add(suite_row)
        session.flush()  # assigns suite_row.id for the child FK
        assert suite_row.id is not None
        for case in suite.cases:
            session.add(
                TestCaseRun(
                    name=case.name,
                    classname=case.classname,
                    duration_s=case.duration_s,
                    start_at=case.start_at,
                    end_at=case.end_at,
                    result=case.result,
                    testsuite_run_id=suite_row.id,
                    failures=case.failures,
                    skip=case.skip,
                    system_out=case.system_out,
                    system_err=case.system_err,
                )
            )
    session.commit()
    return run.id, run.received_at
