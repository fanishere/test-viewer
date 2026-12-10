"""SQLModel table models mirroring schema.sql (SHU-156 ingest tables).

The database schema is owned by schema.sql (run by the postgres image's
init); these models map onto the existing tables for ORM access and are
not used to create or migrate anything.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Identity,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, DOUBLE_PRECISION, JSONB
from sqlmodel import Field, SQLModel

# none_as_null: a Python None must land as SQL NULL, not JSON null — the
# skip check constraint (skip IS NULL OR jsonb_typeof(skip) = 'object')
# rejects jsonb 'null'.
_JSONB = JSONB(none_as_null=True)


class TestRun(SQLModel, table=True):
    # Not a pytest test class, despite the Test* name.
    __test__ = False

    __tablename__ = "test_run"

    id: int | None = Field(
        default=None, sa_column=Column(BigInteger, Identity(), primary_key=True)
    )
    received_at: datetime | None = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), server_default=func.now(), nullable=False),
    )
    # Nullable: no file storage yet; importer writes NULL (future ticket fills it)
    source_files_url: str | None = Field(default=None, sa_column=Column(Text))
    name: str | None = Field(default=None, sa_column=Column(Text))


class TestSuiteRun(SQLModel, table=True):
    __test__ = False

    __tablename__ = "test_suite_run"

    id: int | None = Field(
        default=None, sa_column=Column(BigInteger, Identity(), primary_key=True)
    )
    name: str = Field(sa_column=Column(Text, nullable=False))
    testrun_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("test_run.id"), nullable=False)
    )
    host: str | None = Field(default=None, sa_column=Column(Text))
    start_at: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    end_at: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    # suite@time from the XML, decimal seconds; NULL when absent
    duration_s: float | None = Field(default=None, sa_column=Column(DOUBLE_PRECISION))
    # suite-level system-out/err are legal per the XSD (0..1 each)
    system_out: list[str] | None = Field(default=None, sa_column=Column(ARRAY(Text)))
    system_err: list[str] | None = Field(default=None, sa_column=Column(ARRAY(Text)))


class TestCaseRun(SQLModel, table=True):
    __test__ = False

    __tablename__ = "test_case_run"

    id: int | None = Field(
        default=None, sa_column=Column(BigInteger, Identity(), primary_key=True)
    )
    name: str = Field(sa_column=Column(Text, nullable=False))
    classname: str | None = Field(default=None, sa_column=Column(Text))
    # case@time from the XML, decimal seconds; NULL when absent
    duration_s: float | None = Field(default=None, sa_column=Column(DOUBLE_PRECISION))
    start_at: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    end_at: datetime | None = Field(default=None, sa_column=Column(DateTime(timezone=True)))
    result: str = Field(sa_column=Column(Text, nullable=False))
    testsuite_run_id: int = Field(
        sa_column=Column(BigInteger, ForeignKey("test_suite_run.id"), nullable=False)
    )
    failures: list[dict] = Field(
        default_factory=list, sa_column=Column(JSONB, nullable=False)
    )
    skip: dict | None = Field(default=None, sa_column=Column(_JSONB))
    system_out: list[str] = Field(
        default_factory=list, sa_column=Column(ARRAY(Text), nullable=False)
    )
    system_err: list[str] = Field(
        default_factory=list, sa_column=Column(ARRAY(Text), nullable=False)
    )
