"use client";

import { useState } from "react";
import Link from "next/link";

import { fetchTestRun, ApiError, type TestSuite } from "@/lib/api";
import { useResource } from "@/lib/useResource";
import { CASE_STATUS, isBad } from "@/lib/status";
import {
  TestRunSummaryBar,
  type StatCard,
} from "@/components/run-detail/TestRunSummaryBar";
import { SuiteCard } from "@/components/run-detail/SuiteCard";
import { TestCaseRow } from "@/components/run-detail/TestCaseRow";

import styles from "./TestRunDetailPage.module.css";

type FilterKey = StatCard["key"];
type OpenMap = Record<string, boolean>;

/** Default-open rule (§4): suites containing failed/error cases open and
 * every failed/error test row auto-opens; skipped rows stay closed. */
function defaultOpen(suites: readonly TestSuite[]): OpenMap {
  const open: OpenMap = {};
  for (const suite of suites) {
    for (const test of suite.tests) {
      if (isBad(test.result)) {
        open[`s${suite.id}`] = true;
        open[`t${test.id}`] = true;
      }
    }
  }
  return open;
}

export function TestRunDetailPage({ runId }: { runId: number }) {
  return <RunDetailBody runId={runId} />;
}

/** The 404 panel (§4): absent or malformed run id, with a back-link. */
export function RunNotFound() {
  return (
    <div className={styles.page}>
      <div className={styles.frame}>
        <nav aria-label="Pages">
          <Link href="/" className={styles.backLink}>
            ← All test runs
          </Link>
        </nav>
        <div className={styles.stateBox}>
          <p>Test run not found</p>
        </div>
      </div>
    </div>
  );
}

function RunDetailBody({ runId }: { runId: number }) {
  const [filter, setFilter] = useState<FilterKey>("all");
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState<OpenMap | null>(null);

  const resource = useResource([runId], () => fetchTestRun(runId));

  if (resource.status === "loading") {
    return (
      <div className={styles.page}>
        <div className={styles.frame}>
          <div className={styles.skeleton} aria-busy="true">
            <div className={styles.skeletonLine} />
            <div className={styles.skeletonCards}>
              {Array.from({ length: 5 }, (_, index) => (
                <div key={index} className={styles.skeletonCard} />
              ))}
            </div>
            {Array.from({ length: 3 }, (_, index) => (
              <div key={index} className={styles.skeletonBlock} />
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (resource.status === "error") {
    const missing =
      resource.error instanceof ApiError && resource.error.status === 404;
    if (missing) {
      return <RunNotFound />;
    }
    return (
      <div className={styles.page}>
        <div className={styles.frame}>
          <nav aria-label="Pages">
            <Link href="/" className={styles.backLink}>
              ← All test runs
            </Link>
          </nav>
          <div className={styles.stateBox} role="alert">
            <p>Couldn&apos;t load this test run.</p>
            <button
              type="button"
              className={styles.retryButton}
              onClick={resource.retry}
            >
              Retry
            </button>
          </div>
        </div>
      </div>
    );
  }

  const run = resource.data;
  // null means "not touched yet": derive the mockup's default-open state.
  const effectiveOpen = open === null ? defaultOpen(run.suites) : open;

  const totals = run.totals;
  const statOrder: readonly (readonly [FilterKey, string, number])[] = [
    ["all", "Total tests", totals.tests],
    ["passed", "Passed", totals.passed],
    ["failed", "Failed", totals.failed],
    ["error", "Errors", totals.errors],
    ["skipped", "Skipped", totals.skipped],
  ];
  const stats: readonly StatCard[] = statOrder.map(([key, label, count]) => ({
    key,
    label,
    count,
    color: key === "all" ? "var(--tv-ink)" : CASE_STATUS[key].color,
    on: filter === key,
  }));

  const bar = (
    [
      ["passed", totals.passed],
      ["failed", totals.failed],
      ["error", totals.errors],
      ["skipped", totals.skipped],
    ] as const
  ).map(([key, n]) => ({ n, color: CASE_STATUS[key].color }));
  const barLabel = `${totals.passed} passed, ${totals.failed} failed, ${totals.errors} errors, ${totals.skipped} skipped`;

  const q = query.trim().toLowerCase();
  const visibleSuites = run.suites
    .map((suite) => ({
      suite,
      tests: suite.tests.filter(
        (test) =>
          (filter === "all" || test.result === filter) &&
          `${suite.name} ${test.name}`.toLowerCase().includes(q),
      ),
    }))
    .filter((entry) => entry.tests.length > 0);

  function pickStat(key: FilterKey) {
    setFilter(key);
    // A stat pick opens suites containing matching cases (mockup pick).
    setOpen((current) => {
      const base = current ?? defaultOpen(run.suites);
      if (key === "all") return base;
      const next = { ...base };
      for (const suite of run.suites) {
        if (suite.tests.some((test) => test.result === key)) {
          next[`s${suite.id}`] = true;
        }
      }
      return next;
    });
  }

  function search(value: string) {
    setQuery(value);
    // Typing a query opens all suites (mockup search handler).
    setOpen((current) => {
      const base = current ?? defaultOpen(run.suites);
      if (!value) return base;
      const next = { ...base };
      for (const suite of run.suites) {
        next[`s${suite.id}`] = true;
      }
      return next;
    });
  }

  function toggle(key: string) {
    setOpen((current) => {
      const base = current ?? defaultOpen(run.suites);
      return { ...base, [key]: !base[key] };
    });
  }

  return (
    <div className={styles.page}>
      <div className={styles.frame}>
        <TestRunSummaryBar
          run={run}
          stats={stats}
          bar={bar}
          barLabel={barLabel}
          onPick={pickStat}
        />
        <div className={styles.controls}>
          <input
            type="search"
            className={styles.searchInput}
            aria-label="Search tests"
            placeholder="Search test or class name"
            value={query}
            onChange={(event) => search(event.target.value)}
          />
          <button
            type="button"
            className={styles.controlButton}
            onClick={() => {
              const next: OpenMap = {};
              for (const suite of run.suites) {
                next[`s${suite.id}`] = true;
                for (const test of suite.tests) {
                  next[`t${test.id}`] = true;
                }
              }
              setOpen(next);
            }}
          >
            Expand all
          </button>
          <button
            type="button"
            className={styles.controlButton}
            onClick={() => setOpen({})}
          >
            Collapse all
          </button>
        </div>
        {visibleSuites.length === 0 && (
          <div className={styles.emptyState}>No tests match this filter.</div>
        )}
        {visibleSuites.map(({ suite, tests }) => (
          <SuiteCard
            key={suite.id}
            suite={suite}
            open={!!effectiveOpen[`s${suite.id}`]}
            onToggle={() => toggle(`s${suite.id}`)}
          >
            {tests.map((test) => (
              <TestCaseRow
                key={test.id}
                suite={suite}
                test={test}
                open={!!effectiveOpen[`t${test.id}`]}
                onToggle={() => toggle(`t${test.id}`)}
              />
            ))}
          </SuiteCard>
        ))}
      </div>
    </div>
  );
}
