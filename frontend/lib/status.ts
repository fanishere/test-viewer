import type { CaseResult } from "./api";

/** Status presentation shared by the detail page pieces (mockup LOOK):
 * color/bg are var() references so palette hexes stay in globals.css. */
export interface CaseStatusMeta {
  readonly color: string;
  readonly bg: string;
  readonly mark: string;
  readonly label: string;
}

export const CASE_STATUS: Record<CaseResult, CaseStatusMeta> = {
  passed: {
    color: "var(--tv-green)",
    bg: "var(--tv-badge-passed-bg)",
    mark: "✓",
    label: "PASS",
  },
  failed: {
    color: "var(--tv-red)",
    bg: "var(--tv-badge-failed-bg)",
    mark: "✕",
    label: "FAIL",
  },
  error: {
    color: "var(--tv-purple)",
    bg: "var(--tv-badge-error-bg)",
    mark: "!",
    label: "ERROR",
  },
  skipped: {
    color: "var(--tv-grey)",
    bg: "var(--tv-badge-skipped-bg)",
    mark: "–",
    label: "SKIP",
  },
};

/** Mockup `bad()`: failed and error rows get tint + auto-open treatment. */
export function isBad(result: CaseResult): boolean {
  return result === "failed" || result === "error";
}
