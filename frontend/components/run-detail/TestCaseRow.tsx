"use client";

import type { TestCase, TestSuite } from "@/lib/api";
import { CASE_STATUS, isBad } from "@/lib/status";
import { formatSeconds } from "@/lib/format";
import { LogConsole } from "./LogConsole";

import styles from "./TestCaseRow.module.css";

export interface TestCaseRowProps {
  readonly suite: TestSuite;
  readonly test: TestCase;
  readonly open: boolean;
  readonly onToggle: () => void;
}

/** One test row plus its expanded body: class line, problem box
 * (Failure/Error/Reason per outcome), trace, log consoles. */
export function TestCaseRow({ suite, test, open, onToggle }: TestCaseRowProps) {
  const meta = CASE_STATUS[test.result];
  const skip = test.skip;
  const problem = test.failure ?? (skip !== null ? {
    type: skip.type,
    message: skip.message ?? skip.reason,
    trace: null as string | null,
  } : null);
  const kind = test.result === "failed" ? "Failure"
    : test.result === "error" ? "Error"
    : "Reason";

  return (
    <div className={styles.case}>
      <button
        type="button"
        className={styles.row}
        style={{ backgroundColor: isBad(test.result) ? meta.bg : undefined }}
        aria-expanded={open}
        onClick={onToggle}
      >
        <span className={styles.chevron} aria-hidden="true">
          {open ? "▾" : "▸"}
        </span>
        <span className={styles.status} style={{ color: meta.color }}>
          {meta.mark} {meta.label}
        </span>
        <span className={styles.name}>{test.name}</span>
        <span className={styles.time}>
          {formatSeconds(test.duration_seconds, 3)}
        </span>
      </button>
      {open && (
        <div className={styles.body}>
          <div className={styles.classname}>{suite.name}</div>
          {problem !== null && (
            <div
              className={styles.problemBox}
              style={{ borderColor: meta.color }}
            >
              <div
                className={styles.problemHead}
                style={{ backgroundColor: meta.bg, color: meta.color }}
              >
                <div className={styles.problemKind}>
                  {kind}: {problem.type}
                </div>
                <div className={styles.problemMessage}>{problem.message}</div>
              </div>
              {problem.trace && (
                <pre className={styles.trace} tabIndex={0}>
                  {problem.trace}
                </pre>
              )}
            </div>
          )}
          {test.system_out !== null && (
            <LogConsole label="system-out" body={test.system_out} />
          )}
          {test.system_err !== null && (
            <LogConsole label="system-err" body={test.system_err} />
          )}
        </div>
      )}
    </div>
  );
}
