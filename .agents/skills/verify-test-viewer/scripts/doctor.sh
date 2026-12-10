#!/usr/bin/env bash
# Doctor: read-only "is this stack worth driving?" check for test-viewer.
# Exit 0 when db, api and web all answer; nonzero with reasons otherwise.
set -u
fail=0

state=$(docker inspect -f '{{.State.Health.Status}}' test-viewer-db 2>/dev/null || echo missing)
if [ "$state" = "healthy" ]; then
  echo "ok   db    test-viewer-db healthy"
else
  echo "FAIL db    test-viewer-db: $state (fix: docker compose up -d db)"
  fail=1
fi

body=$(curl -sfm 3 http://localhost:8000/health 2>/dev/null || true)
if [ "$body" = '{"status":"ok"}' ]; then
  echo "ok   api   :8000 /health"
else
  echo "FAIL api   :8000 /health returned: ${body:-nothing} (fix: docker compose up -d api)"
  fail=1
fi

total=$(curl -sfm 3 'http://localhost:8000/api/testruns?per_page=1' 2>/dev/null | python3 -c 'import sys,json;print(json.load(sys.stdin)["total"])' 2>/dev/null || true)
if [ -n "$total" ]; then
  echo "ok   api   /api/testruns answers (total=$total)"
else
  echo "FAIL api   /api/testruns did not answer"
  fail=1
fi

web=""
for p in 3000 3003; do
  if curl -sfm 3 "http://localhost:$p/" 2>/dev/null | grep -q 'All test runs'; then
    web=$p
    break
  fi
done
if [ -n "$web" ]; then
  echo "ok   web   :$web serves the list page"
else
  echo "FAIL web   no dev server on 3000/3003 (fix: npm run dev -- -p 3003)"
  fail=1
fi

exit $fail
