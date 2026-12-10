import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { useResource } from "./useResource";

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((res) => {
    resolve = res;
  });
  return { promise, resolve };
}

describe("useResource", () => {
  it("starts loading, then resolves to ready", async () => {
    const { result } = renderHook(() =>
      useResource(["k"], () => Promise.resolve("ok")),
    );
    expect(result.current).toMatchObject({ status: "loading" });
    await waitFor(() =>
      expect(result.current).toMatchObject({ status: "ready", data: "ok" }),
    );
  });

  it("surfaces rejections as the error variant and recovers via retry", async () => {
    let calls = 0;
    const { result } = renderHook(() =>
      useResource(
        ["k"],
        () => (calls++ === 0 ? Promise.reject(new Error("nope")) : Promise.resolve("yes")),
      ),
    );
    await waitFor(() =>
      expect(result.current).toMatchObject({
        status: "error",
        error: expect.any(Error),
      }),
    );
    act(() => result.current.retry());
    await waitFor(() =>
      expect(result.current).toMatchObject({ status: "ready", data: "yes" }),
    );
    expect(calls).toBe(2);
  });

  it("refetches on key change and discards the superseded response", async () => {
    const slow = deferred<string>();
    const fast = deferred<string>();
    const { result, rerender } = renderHook(
      ({ key }: { key: number }) =>
        useResource([key], () => (key === 1 ? slow.promise : fast.promise)),
      { initialProps: { key: 1 } },
    );
    rerender({ key: 2 });
    await act(async () => {
      fast.resolve("fast");
    });
    await waitFor(() =>
      expect(result.current).toMatchObject({ status: "ready", data: "fast" }),
    );
    await act(async () => {
      slow.resolve("slow");
    });
    expect(result.current).toMatchObject({ status: "ready", data: "fast" });
  });
});
