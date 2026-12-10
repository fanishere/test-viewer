import { fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TestRunOverviewList } from "./TestRunOverviewList";
import * as api from "@/lib/api";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof api>();
  return { ...actual, fetchTestRuns: vi.fn() };
});

const fetchTestRuns = vi.mocked(api.fetchTestRuns);

function listPage(ui: React.ReactElement) {
  return render(ui);
}

const PAGE_ONE = {
  runs: [
    {
      id: 1,
      name: "main #1482",
      received_at: "2026-12-08T12:02:00Z",
      totals: { tests: 14, passed: 10, failed: 3, errors: 1, skipped: 1 },
      suites: 4,
      duration_s: 33.4,
      host: "ci-runner-03",
    },
    {
      id: 2,
      name: null,
      received_at: "2026-12-08T04:38:00Z",
      totals: { tests: 4, passed: 4, failed: 0, errors: 0, skipped: 0 },
      suites: 1,
      duration_s: null,
      host: null,
    },
  ],
  page: 1,
  per_page: 10,
  total: 47,
};

beforeEach(() => {
  fetchTestRuns.mockReset();
});

describe("TestRunOverviewList", () => {
  it("renders skeleton cards while loading", () => {
    fetchTestRuns.mockReturnValue(new Promise(() => {}));
    listPage(<TestRunOverviewList page={1} onPageChange={() => {}} />);
    const list = screen.getByRole("list", { busy: true });
    expect(list).toBeInTheDocument();
    // only skeleton <li>s live inside the loading list
    expect(
      within(list).getAllByRole("listitem"),
    ).toHaveLength(10);
  });

  it("renders rows and the range line once loaded", async () => {
    fetchTestRuns.mockResolvedValue(PAGE_ONE);
    listPage(<TestRunOverviewList page={1} onPageChange={() => {}} />);
    expect(await screen.findByText("main #1482")).toBeInTheDocument();
    expect(screen.getByText("Showing 1–2 of 47 runs")).toBeInTheDocument();
    expect(screen.getByText("(unnamed run)")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Go to page 5" })).toBeInTheDocument();
  });

  it("shows an error box with Retry and refetches on click", async () => {
    fetchTestRuns
      .mockRejectedValueOnce(new Error("network down"))
      .mockResolvedValueOnce(PAGE_ONE);
    listPage(<TestRunOverviewList page={1} onPageChange={() => {}} />);
    const retry = await screen.findByRole("button", { name: "Retry" });
    expect(
      await screen.findByText("Couldn't load test runs."),
    ).toBeInTheDocument();
    fireEvent.click(retry);
    expect(await screen.findByText("main #1482")).toBeInTheDocument();
  });

  it("shows the empty state when there are no runs", async () => {
    fetchTestRuns.mockResolvedValue({
      runs: [],
      page: 1,
      per_page: 10,
      total: 0,
    });
    listPage(<TestRunOverviewList page={1} onPageChange={() => {}} />);
    expect(await screen.findByText("No test runs yet")).toBeInTheDocument();
    expect(screen.queryByRole("list")).not.toBeInTheDocument();
  });

  it("requests the given page", async () => {
    fetchTestRuns.mockResolvedValue(PAGE_ONE);
    listPage(<TestRunOverviewList page={3} onPageChange={() => {}} />);
    await screen.findByText("main #1482");
    expect(fetchTestRuns).toHaveBeenCalledWith(3, 10);
  });
});
