"use client";

import Link from "next/link";

import type { TestRunDetail } from "@/lib/api";
import { formatReceivedAt } from "@/lib/format";

import styles from "./TestRunSummaryBar.module.css";

/** The five stat cards; key = filter bucket (mockup `stats`). */
export interface StatCard {
  readonly key: "all" | "passed" | "failed" | "error" | "skipped";
  readonly label: string;
  readonly count: number;
  readonly color: string;
  readonly on: boolean;
}

export interface TestRunSummaryBarProps {
  readonly run: TestRunDetail;
  readonly stats: readonly StatCard[];
  readonly bar: readonly { n: number; color: string }[];
  readonly barLabel: string;
  readonly onPick: (key: StatCard["key"]) => void;
}

/** Header block: back-link, title, subtitle, verdict pill, stat-filter
 * cards, proportion bar. Pure presentation; state lives in
 * TestRunDetailPage. */
export function TestRunSummaryBar({
  run,
  stats,
  bar,
  barLabel,
  onPick,
}: TestRunSummaryBarProps) {
  const { totals } = run;
  const bad = totals.failed + totals.errors;
  const verdict =
    bad > 0
      ? {
          className: styles.verdictFailed,
          text: `✕ Run failed: ${bad} of ${totals.tests} tests`,
        }
      : totals.tests === 0
        ? { className: styles.verdictEmpty, text: "No tests" }
        : {
            className: styles.verdictPassed,
            text: `✓ Run passed: ${totals.tests} of ${totals.tests} tests`,
        };

  return (
    <>
      <nav aria-label="Pages">
        <Link href="/" className={styles.backLink}>
          ← All test runs
        </Link>
      </nav>
      <header className={styles.header}>
        <div>
          <h1 className={styles.title}>Test results</h1>
          <div className={styles.subtitle}>
            {run.name ?? "(unnamed run)"} · received{" "}
            {formatReceivedAt(run.received_at)}
          </div>
        </div>
        <div className={styles.headerActions}>
          <div className={verdict.className}>{verdict.text}</div>
        </div>
      </header>
      <div className={styles.statsGrid}>
        {stats.map((card) => (
          <button
            key={card.key}
            type="button"
            className={styles.statCard}
            aria-pressed={card.on}
            onClick={() => onPick(card.key)}
          >
            <div className={styles.statCount} style={{ color: card.color }}>
              {card.count}
            </div>
            <div className={styles.statLabel}>{card.label}</div>
          </button>
        ))}
      </div>
      <div role="img" aria-label={barLabel} className={styles.bar}>
        {bar.map((part, index) => (
          <div
            key={index}
            className={styles.barPart}
            style={{ backgroundColor: part.color, flexGrow: part.n }}
          />
        ))}
      </div>
    </>
  );
}
