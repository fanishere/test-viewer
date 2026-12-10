#!/usr/bin/env bash
# Upload a fixture to the running API and print the 201 body (extract the
# new run id from its "id" field).
# Usage: upload-probe.sh <report.xml> [run-name]
set -eu
f=${1:?'usage: upload-probe.sh <report.xml> [run-name]'}
name=${2:-verify-probe}
curl -sf -X POST http://localhost:8000/api/testruns/ \
  -F "files=@$f" \
  -F "name=$name"
