import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { Pagination } from "./Pagination";

describe("Pagination", () => {
  it("fires onPageChange with the clicked page number", () => {
    const onPageChange = vi.fn();
    render(
      <Pagination page={1} count={5} onPageChange={onPageChange} />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Go to page 3" }));
    expect(onPageChange).toHaveBeenCalledWith(3);
  });

  it("marks the current page with aria-current=\"page\"", () => {
    render(<Pagination page={2} count={5} onPageChange={() => {}} />);
    const current = screen.getByText("2");
    expect(current).toHaveAttribute("aria-current", "page");
    expect(screen.getByText("3")).not.toHaveAttribute("aria-current");
  });

  it("disables Previous on page 1 and Next on the last page", () => {
    const { rerender } = render(
      <Pagination page={1} count={5} onPageChange={() => {}} />,
    );
    expect(screen.getByRole("button", { name: "Go to previous page" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Go to next page" })).toBeEnabled();

    rerender(<Pagination page={5} count={5} onPageChange={() => {}} />);
    expect(screen.getByRole("button", { name: "Go to previous page" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Go to next page" })).toBeDisabled();
  });

  it("renders text Previous/Next labels and a compact number window", () => {
    render(<Pagination page={5} count={47} onPageChange={() => {}} />);
    expect(screen.getByText("Previous")).toBeVisible();
    expect(screen.getByText("Next")).toBeVisible();
    // compact window: 1 … 4 5 6 … 47 — page 8 must not be rendered
    expect(screen.queryByText("8")).not.toBeInTheDocument();
    expect(screen.getByText("1")).toBeInTheDocument();
    expect(screen.getByText("47")).toBeInTheDocument();
  });
});
