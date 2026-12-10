#!/usr/bin/env bash
# Delete one probe run and its children from the dev database. The FK has
# no ON DELETE CASCADE, so children go first.
# Note: this runs DELETE through docker exec; if a terminal approval gate
# blocks it, disclose the leftover run id instead of retrying.
# Usage: cleanup-run.sh <run_id>
set -eu
id=${1:?'usage: cleanup-run.sh <run_id>'}
docker exec -i test-viewer-db psql -v ON_ERROR_STOP=1 -U test_viewer -d test_viewer <<SQL
DELETE FROM test_case_run WHERE testsuite_run_id IN (SELECT id FROM test_suite_run WHERE testrun_id = $id);
DELETE FROM test_suite_run WHERE testrun_id = $id;
DELETE FROM test_run WHERE id = $id;
SQL
echo "deleted run $id"
