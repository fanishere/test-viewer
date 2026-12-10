"use client";

import type { TestSuite } from "@/lib/api";
import { CASE_STATUS } from "@/lib/status";
import { formatSeconds } from "@/lib/format";

import styles from "./SuiteCard.module.css";

/** Count badges shown in the suite header (mockup order: failed, error,
 * skipped, passed; zero-counts omitted). */
export function suiteBadges(suite: TestSuite) {
  return (
    (
      [
        ["failed", "failed"],
        ["error", "error"],
        ["skipped", "skipped"],
        ["passed", "passed"],
      ] as const
    )
      .map(([key, word]) => ({
        key,
        text: `${suite.tests.filter((t) => t.result === key).length} ${word}`,
        meta: CASE_STATUS[key],
      }))
      .filter((badge) => !badge.text.startsWith("0 "))
  );
}

export interface SuiteCardProps {
  readonly suite: TestSuite;
  readonly open: boolean;
  readonly onToggle: () => void;
  readonly children: React.ReactNode;
}

export function SuiteCard({ suite, open, onToggle, children }: SuiteCardProps) {
  return (
    <section className={styles.suite}>
      <button
        type="button"
        className={styles.header}
        aria-expanded={open}
        onClick={onToggle}
      >
        <span className={styles.chevron} aria-hidden="true">
          {open ? "▾" : "▸"}
        </span>
        <span className={styles.name}>{suite.name}</span>
        {suiteBadges(suite).map((badge) => (
          <span
            key={badge.key}
            className={styles.badge}
            style={{ color: badge.meta.color, backgroundColor: badge.meta.bg }}
          >
            {badge.text}
          </span>
        ))}
        <span className={styles.time}>
          {formatSeconds(suite.duration_seconds, 2)}
        </span>
      </button>
      {open && <div>{children}</div>}
    </section>
  );
}
