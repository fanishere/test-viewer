"use client";

import Link from "next/link";

import { formatReceivedAt } from "@/lib/format";
import type { TestRunSummary } from "@/lib/api";

import styles from "./TestRunOverview.module.css";

/** Category → color var: the single home for the stats/bar pairing
 * (mockup: green passed, red failed, purple errors, grey skipped). */
const CATEGORY_COLORS = {
  passed: "var(--tv-green)",
  failed: "var(--tv-red)",
  errors: "var(--tv-purple)",
  skipped: "var(--tv-grey)",
} as const;

type Category = keyof typeof CATEGORY_COLORS;

interface Stat {
  readonly label: string;
  readonly value: string;
  readonly color: string;
}

interface BarSegment {
  readonly count: number;
  readonly color: string;
}

function buildStats(run: TestRunSummary): readonly Stat[] {
  const { totals } = run;
  const stat = (
    label: string,
    value: number | string,
    color: string,
  ): Stat => ({
    label,
    value: String(value),
    color: value === 0 || value === "—" ? CATEGORY_COLORS.skipped : color,
  });
  return [
    stat("Tests", totals.tests, "var(--tv-ink)"),
    stat("Passed", totals.passed, CATEGORY_COLORS.passed),
    stat("Failed", totals.failed, CATEGORY_COLORS.failed),
    stat("Errors", totals.errors, CATEGORY_COLORS.errors),
    stat("Skipped", totals.skipped, CATEGORY_COLORS.skipped),
    stat("Suites", run.suites, "var(--tv-ink)"),
    stat(
      "Duration",
      run.duration_s === null ? "—" : `${run.duration_s.toFixed(1)}s`,
      "var(--tv-ink)",
    ),
  ];
}

function buildBar(totals: TestRunSummary["totals"]): readonly BarSegment[] {
  const categories: readonly Category[] = [
    "passed",
    "failed",
    "errors",
    "skipped",
  ];
  return categories
    .map((category) => ({
      count: totals[category],
      color: CATEGORY_COLORS[category],
    }))
    .filter((segment) => segment.count > 0);
}

export function TestRunOverview({ run }: { run: TestRunSummary }) {
  const failed = run.totals.failed + run.totals.errors > 0;
  const stats = buildStats(run);
  const bar = buildBar(run.totals);
  const barLabel = `${run.totals.passed} passed, ${run.totals.failed} failed, ${run.totals.errors} errors, ${run.totals.skipped} skipped`;
  const received = `Received ${formatReceivedAt(run.received_at)}`;
  const meta = run.host ? `Host: ${run.host}` : null;

  return (
    <li className={styles.card}>
      <div className={styles.titleRow}>
        <span className={`${styles.badge} ${failed ? styles.badgeFailed : styles.badgePassed}`}>
          {failed ? "✕ FAILED" : "✓ PASSED"}
        </span>
        <Link className={styles.name} href={`/runs/${run.id}`}>
          {run.name ?? "(unnamed run)"}
        </Link>
        <span className={styles.received}>{received}</span>
      </div>
      <div role="img" aria-label={barLabel} className={styles.bar}>
        {bar.map((segment, index) => (
          <div
            key={index}
            style={{ flex: `${segment.count} 1 0`, background: segment.color }}
          />
        ))}
      </div>
      <dl className={styles.stats}>
        {stats.map((stat) => (
          <div key={stat.label}>
            <dt className={styles.statLabel}>{stat.label}</dt>
            <dd className={styles.statValue} style={{ color: stat.color }}>
              {stat.value}
            </dd>
          </div>
        ))}
      </dl>
      {meta && <div className={styles.meta}>{meta}</div>}
    </li>
  );
}
