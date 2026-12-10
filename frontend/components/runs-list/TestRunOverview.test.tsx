import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TestRunOverview } from "./TestRunOverview";
import type { TestRunSummary } from "@/lib/api";

function makeRun(overrides: Partial<TestRunSummary> = {}): TestRunSummary {
  return {
    id: 1,
    name: "main #1482",
    received_at: "2026-12-08T12:02:00Z",
    totals: {
      tests: 14,
      passed: 10,
      failed: 3,
      errors: 1,
      skipped: 1,
    },
    suites: 4,
    duration_s: 33.4,
    host: "ci-runner-03",
    ...overrides,
  };
}

describe("TestRunOverview", () => {
  it("shows a FAILED badge when failed + errors > 0", () => {
    render(<TestRunOverview run={makeRun()} />);
    expect(screen.getByText("✕ FAILED")).toBeInTheDocument();
  });

  it("shows a PASSED badge when failed and errors are both 0", () => {
    render(
      <TestRunOverview
        run={makeRun({
          totals: { tests: 5, passed: 5, failed: 0, errors: 0, skipped: 0 },
        })}
      />,
    );
    expect(screen.getByText("✓ PASSED")).toBeInTheDocument();
  });

  it("treats errors alone as FAILED", () => {
    render(
      <TestRunOverview
        run={makeRun({
          totals: { tests: 2, passed: 1, failed: 0, errors: 1, skipped: 0 },
        })}
      />,
    );
    expect(screen.getByText("✕ FAILED")).toBeInTheDocument();
  });

  it("renders (unnamed run) and no Host: meta when name and host are null", () => {
    render(<TestRunOverview run={makeRun({ name: null, host: null })} />);
    const link = screen.getByRole("link", { name: "(unnamed run)" });
    expect(link).toHaveAttribute("href", "/runs/1");
    expect(screen.queryByText(/Host:/)).not.toBeInTheDocument();
  });

  it("renders Host: meta when host is present", () => {
    render(<TestRunOverview run={makeRun()} />);
    expect(screen.getByText("Host: ci-runner-03")).toBeInTheDocument();
  });

  it("renders the Received line in the browser's local timezone", () => {
    render(<TestRunOverview run={makeRun()} />);
    expect(
      screen.getByText("Received Dec 8, 2026, 7:02 AM"),
    ).toBeInTheDocument();
  });

  it("labels the stacked bar with counts for screen readers", () => {
    render(<TestRunOverview run={makeRun()} />);
    expect(
      screen.getByRole("img", {
        name: "10 passed, 3 failed, 1 errors, 1 skipped",
      }),
    ).toBeInTheDocument();
  });

  it("renders duration as — when null and zeros in grey", () => {
    render(
      <TestRunOverview
        run={makeRun({
          totals: { tests: 3, passed: 3, failed: 0, errors: 0, skipped: 0 },
          duration_s: null,
        })}
      />,
    );
    expect(screen.getByText("—")).toBeInTheDocument();
    const skipped = screen.getByText("Skipped").closest("div");
    expect(skipped).not.toBeNull();
    const value = skipped!.querySelector("dd");
    expect(value!.style.color).toBe("var(--tv-grey)");
  });
});
