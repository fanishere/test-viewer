import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TestRunListPage } from "./TestRunListPage";
import * as api from "@/lib/api";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof api>();
  return { ...actual, fetchTestRuns: vi.fn(), uploadTestRun: vi.fn() };
});

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn() }),
  useSearchParams: () => new URLSearchParams("?page=2"),
}));

const fetchTestRuns = vi.mocked(api.fetchTestRuns);

beforeEach(() => {
  fetchTestRuns.mockReset();
});

function renderPage() {
  return render(<TestRunListPage />);
}

describe("TestRunListPage", () => {
  it("renders the header with the settled subtitle", () => {
    fetchTestRuns.mockReturnValue(new Promise(() => {}));
    renderPage();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "All test runs",
    );
    expect(screen.getByText("Newest received first")).toBeInTheDocument();
    expect(screen.queryByText(/sample data/)).not.toBeInTheDocument();
  });

  it("shows the upload button and opens the upload modal", () => {
    fetchTestRuns.mockReturnValue(new Promise(() => {}));
    renderPage();
    expect(
      screen.getByRole("button", { name: /Upload results/ }),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("Upload test run"),
    ).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Upload results/ }));
    expect(screen.getByText("Upload test run")).toBeInTheDocument();
  });

  it("requests the page from the URL and renders rows", async () => {
    fetchTestRuns.mockResolvedValue({
      runs: [
        {
          id: 11,
          name: "main #1471",
          received_at: "2026-12-05T02:38:00Z",
          totals: { tests: 14, passed: 14, failed: 0, errors: 0, skipped: 0 },
          suites: 4,
          duration_s: 4.3,
          host: "ci-runner-03",
        },
      ],
      page: 2,
      per_page: 10,
      total: 47,
    });
    renderPage();
    expect(await screen.findByText("main #1471")).toBeInTheDocument();
    expect(fetchTestRuns).toHaveBeenCalledWith(2, 10);
    expect(screen.getByText("Showing 11–11 of 47 runs")).toBeInTheDocument();
  });
});
