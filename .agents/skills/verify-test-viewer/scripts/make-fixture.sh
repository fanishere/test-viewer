#!/usr/bin/env bash
# Write a small JUnit XML fixture (one suite: 2 pass, 1 fail, 1 skip) to
# the given path and print it. Derived totals: 4 tests / 2 passed /
# 1 failed / 1 skipped, suite duration 1.5s.
# Usage: make-fixture.sh /path/to/report.xml
set -eu
out=${1:?'usage: make-fixture.sh <path>.xml'}
cat > "$out" <<'XML'
<?xml version="1.0" encoding="UTF-8"?>
<testsuites name="verify-probe" time="1.500">
  <testsuite name="com.verify.ProbeTest" hostname="verify-runner" time="1.500" timestamp="2026-12-09T18:00:00">
    <testcase name="passesQuickly" classname="com.verify.ProbeTest" time="0.100"/>
    <testcase name="passesToo" classname="com.verify.ProbeTest" time="0.200"/>
    <testcase name="failsLoudly" classname="com.verify.ProbeTest" time="0.700">
      <failure message="expected 2 but was 1" type="AssertionError">assert 2 == 1</failure>
    </testcase>
    <testcase name="skipsQuietly" classname="com.verify.ProbeTest">
      <skipped message="not today"/>
    </testcase>
  </testsuite>
</testsuites>
XML
echo "$out"
