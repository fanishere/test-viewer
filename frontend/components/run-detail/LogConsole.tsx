"use client";

import { useState } from "react";

import styles from "./LogConsole.module.css";

export interface LogConsoleProps {
  readonly label: string;
  readonly body: string;
}

/** Dark system-out/err viewer (mockup log console): collapsible, line
 * numbers, ERROR/WARN line coloring, wrap toggle, copy. */
export function LogConsole({ label, body }: LogConsoleProps) {
  const [open, setOpen] = useState(false);
  const [wrap, setWrap] = useState(false);
  const [copied, setCopied] = useState(false);
  const lines = body.split("\n");

  async function copy() {
    try {
      await navigator.clipboard.writeText(body);
      setCopied(true);
    } catch {
      // Clipboard permission denied: the button just stays "Copy".
    }
  }

  return (
    <div className={styles.console}>
      <div className={styles.chrome}>
        <button
          type="button"
          className={styles.toggle}
          aria-expanded={open}
          onClick={() => setOpen((value) => !value)}
        >
          <span className={styles.chevron} aria-hidden="true">
            {open ? "▾" : "▸"}
          </span>
          <span className={styles.label}>{label}</span>
          <span className={styles.lineCount}>{lines.length} lines</span>
        </button>
        {open && (
          <>
            <button type="button" className={styles.tool} onClick={() => setWrap((v) => !v)}>
              {wrap ? "No wrap" : "Wrap lines"}
            </button>
            <button type="button" className={styles.tool} onClick={() => void copy()}>
              {copied ? "Copied" : "Copy"}
            </button>
          </>
        )}
      </div>
      {open && (
        <div
          className={wrap ? `${styles.viewer} ${styles.wrapped}` : styles.viewer}
          tabIndex={0}
        >
          {lines.map((line, index) => (
            <div className={styles.line} key={index}>
              <span className={styles.lineNumber}>{index + 1}</span>
              <span
                className={
                  line.includes("ERROR")
                    ? styles.lineError
                    : line.includes("WARN")
                      ? styles.lineWarn
                      : styles.lineDefault
                }
              >
                {line || " "}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
