import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TestRunDetailPage } from "./TestRunDetailPage";
import * as api from "@/lib/api";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof api>();
  return { ...actual, fetchTestRun: vi.fn() };
});

const fetchTestRun = vi.mocked(api.fetchTestRun);

// jsdom has no router; next/navigation pushes are observed via effects.
const pushes: string[] = [];
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: (url: string) => pushes.push(url) }),
}));

function detailPage(runId: number) {
  return render(<TestRunDetailPage runId={runId} />);
}

function suite(
  id: number,
  name: string,
  tests: Partial<api.TestCase>[],
): api.TestSuite {
  return {
    id,
    name,
    duration_seconds: 1,
    tests: tests.map((t, index) => ({
      id: id * 100 + index,
      name: `test-${index}`,
      result: "passed",
      duration_seconds: 0.1,
      failure: null,
      skip: null,
      system_out: null,
      system_err: null,
      ...t,
    })),
  };
}

const RUN: api.TestRunDetail = {
  id: 1,
  name: "main #1482",
  received_at: "2026-12-08T12:02:00Z",
  totals: { tests: 6, passed: 3, failed: 2, errors: 1, skipped: 0 },
  duration_s: 33.4,
  host: "ci",
  suites: [
    suite(1, "com.shop.PaymentsTest", [
      { name: "ok", result: "passed" },
      {
        name: "captures",
        result: "failed",
        failure: {
          type: "AssertionFailedError",
          message: "expected <CAPTURED>",
          trace: "at PaymentsTest.java:88",
        },
      },
    ]),
    suite(2, "com.shop.RepoIT", [
      {
        name: "boom",
        result: "error",
        failure: { type: "ConnError", message: "no conn", trace: null },
      },
      {
        name: "skippedOne",
        result: "skipped",
        skip: { type: "Skipped", message: null, reason: "flaky on ci" },
      },
    ]),
    suite(3, "com.shop.CartTest", [{ name: "cart", result: "passed" }]),
  ],
};

beforeEach(() => {
  fetchTestRun.mockReset();
  pushes.length = 0;
});

describe("TestRunDetailPage", () => {
  it("renders the failed verdict pill", async () => {
    fetchTestRun.mockResolvedValue(RUN);
    detailPage(1);
    expect(
      await screen.findByText("✕ Run failed: 3 of 6 tests"),
    ).toBeInTheDocument();
  });

  it("has no upload button (moved to the runs list in SHU-158)", async () => {
    fetchTestRun.mockResolvedValue(RUN);
    detailPage(1);
    await screen.findByText("✕ Run failed: 3 of 6 tests");
    expect(
      screen.queryByRole("button", { name: /Upload results/ }),
    ).not.toBeInTheDocument();
  });

  it("renders the passed verdict pill", async () => {
    fetchTestRun.mockResolvedValue({
      ...RUN,
      totals: { tests: 3, passed: 3, failed: 0, errors: 0, skipped: 0 },
    });
    detailPage(1);
    expect(
      await screen.findByText("✓ Run passed: 3 of 3 tests"),
    ).toBeInTheDocument();
  });

  it("renders the no-tests verdict pill", async () => {
    fetchTestRun.mockResolvedValue({
      ...RUN,
      totals: { tests: 0, passed: 0, failed: 0, errors: 0, skipped: 0 },
      suites: [],
    });
    detailPage(1);
    expect(await screen.findByText("No tests")).toBeInTheDocument();
  });

  it("auto-opens bad suites and rows, keeps passed suites closed", async () => {
    fetchTestRun.mockResolvedValue(RUN);
    detailPage(1);
    await waitFor(() =>
      expect(
        screen.getAllByText("com.shop.PaymentsTest").length,
      ).toBeGreaterThan(0),
    );
    const badSuite = screen.getByRole("button", {
      name: /com\.shop\.PaymentsTest/,
    });
    expect(badSuite).toHaveAttribute("aria-expanded", "true");
    const passedSuite = screen.getByRole("button", {
      name: /com\.shop\.CartTest/,
    });
    expect(passedSuite).toHaveAttribute("aria-expanded", "false");
    const failedRow = screen.getByRole("button", { name: /captures/ });
    expect(failedRow).toHaveAttribute("aria-expanded", "true");
    expect(within(failedRow).getByText("✕ FAIL")).toBeInTheDocument();
    const skippedRow = screen.getByRole("button", { name: /skippedOne/ });
    expect(skippedRow).toHaveAttribute("aria-expanded", "false");
  });

  it("composes stat filter with search and shows the empty state", async () => {
    fetchTestRun.mockResolvedValue(RUN);
    detailPage(1);
    await screen.findAllByText("com.shop.PaymentsTest");
    fireEvent.click(screen.getByRole("button", { name: /Passed/ }));
    fireEvent.change(screen.getByLabelText("Search tests"), {
      target: { value: "cart" },
    });
    expect(screen.getAllByText("com.shop.CartTest").length).toBeGreaterThan(0);
    fireEvent.change(screen.getByLabelText("Search tests"), {
      target: { value: "nothingmatches" },
    });
    expect(screen.getByText("No tests match this filter.")).toBeVisible();
  });

  it("renders the skip Reason box from reason fallback", async () => {
    fetchTestRun.mockResolvedValue(RUN);
    detailPage(1);
    await screen.findAllByText("com.shop.PaymentsTest");
    fireEvent.click(screen.getByRole("button", { name: /skippedOne/ }));
    expect(screen.getByText("Reason: Skipped")).toBeInTheDocument();
    expect(screen.getByText("flaky on ci")).toBeInTheDocument();
  });

  it("renders em dash for null durations", async () => {
    fetchTestRun.mockResolvedValue({
      ...RUN,
      suites: [
        {
          ...suite(9, "no-time", [
            { name: "x", result: "passed", duration_seconds: null },
          ]),
          duration_seconds: null,
        },
      ],
    });
    detailPage(1);
    const header = await screen.findByRole("button", { name: /no-time/ });
    expect(within(header).getByText("—")).toBeInTheDocument();
  });

  it("shows the not-found panel on 404", async () => {
    fetchTestRun.mockRejectedValue(
      new api.ApiError(404, "GET /api/testruns/999 failed with 404"),
    );
    detailPage(999);
    expect(await screen.findByText("Test run not found")).toBeInTheDocument();
  });

  it("shows retry on other errors", async () => {
    fetchTestRun.mockRejectedValueOnce(
      new api.ApiError(500, "GET /api/testruns/1 failed with 500"),
    );
    fetchTestRun.mockResolvedValueOnce(RUN);
    detailPage(1);
    const alert = await screen.findByRole("alert");
    fireEvent.click(within(alert).getByRole("button", { name: "Retry" }));
    expect(await screen.findByText("✕ Run failed: 3 of 6 tests")).toBeInTheDocument();
  });
});
