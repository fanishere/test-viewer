-- Ground schema in Jenkins JUnit XSD.
CREATE TABLE test_run (
    id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    received_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Nullable: no file storage yet; importer writes NULL (future ticket fills it)
    source_files_url  TEXT,
    name              TEXT
);

CREATE TABLE test_suite_run (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name         TEXT NOT NULL,
    testrun_id   BIGINT NOT NULL REFERENCES test_run (id),
    host         TEXT,
    start_at     TIMESTAMPTZ,
    end_at       TIMESTAMPTZ,
    -- suite@time from the XML, decimal seconds; NULL when absent
    duration_s   DOUBLE PRECISION,
    -- suite-level system-out/err are legal per the XSD (0..1 each)
    system_out   TEXT[],
    system_err   TEXT[]
);

CREATE TABLE test_case_run (
    id                 BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name               TEXT NOT NULL,
    classname          TEXT,
    -- case@time from the XML, decimal seconds; NULL when absent
    duration_s         DOUBLE PRECISION,
    start_at           TIMESTAMPTZ,
    end_at             TIMESTAMPTZ,
    result             TEXT NOT NULL CHECK (result IN ('PASSED', 'FAILED', 'ERROR', 'SKIPPED')),
    testsuite_run_id   BIGINT NOT NULL REFERENCES test_suite_run (id),
    failures           JSONB NOT NULL DEFAULT '[]'::jsonb
                       CHECK (jsonb_typeof(failures) = 'array'),
    skip               JSONB
                       CHECK (skip IS NULL OR jsonb_typeof(skip) = 'object'),
    system_out         TEXT[] NOT NULL DEFAULT ARRAY[]::text[],
    system_err         TEXT[] NOT NULL DEFAULT ARRAY[]::text[]
);
