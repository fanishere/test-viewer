import type { TestRunSummary } from "./api";

/** "Dec 8, 2026, 12:02 PM" in the browser's local timezone — the mockup's
 * date format (§3). Naive ISO strings are treated as UTC (server convention).
 * Presentation helper: lives beside the display code, not the transport.
 */
export function formatReceivedAt(iso: string): string {
  const utc =
    iso.endsWith("Z") || iso.endsWith("z") ? iso : `${iso}+00:00`;
  return new Date(utc).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

/** Badge rule (§3): FAILED iff failed + errors > 0. */
export function isFailed(run: TestRunSummary): boolean {
  return run.totals.failed + run.totals.errors > 0;
}

/** Durations render with a fixed digit count; NULL renders an em dash
 * (suite header uses 2 digits, test rows 3, both per the mockup). */
export function formatSeconds(
  value: number | null,
  digits: number,
): string {
  return value === null ? "—" : `${value.toFixed(digits)}s`;
}
