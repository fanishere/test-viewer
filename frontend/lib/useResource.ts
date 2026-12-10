"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/** One async value's lifecycle. Discriminated so exactly one of
 * loading / error / ready is representable — no `data && !error` dances. */
export type Resource<T> =
  | { readonly status: "loading" }
  | { readonly status: "error"; readonly error: unknown }
  | { readonly status: "ready"; readonly data: T };

export type UseResourceResult<T> = Resource<T> & {
  /** Bump to re-run the load (Retry buttons). */
  readonly retry: () => void;
};

/** A finished load, tagged with the key/attempt it belongs to. */
interface Finished<T> {
  readonly keyString: string;
  readonly attempt: number;
  readonly result: Exclude<Resource<T>, { readonly status: "loading" }>;
}

/** Load one async value with no cache: fetches on mount, on `key` change,
 * and on `retry` — navigation re-fetches, like a plain page load.
 *
 * Only the serialized `key` re-triggers the fetch, so an inline `load`
 * closure never causes a loop; `load` still runs through a ref so the
 * latest closure wins. "Loading" is derived — the finished result is only
 * shown while its key/attempt still match — so a response from a
 * superseded key is discarded and no setState runs synchronously in an
 * effect. */
export function useResource<T>(
  key: readonly unknown[],
  load: () => Promise<T>,
): UseResourceResult<T> {
  const keyString = JSON.stringify(key);
  const [attempt, setAttempt] = useState(0);
  const [finished, setFinished] = useState<Finished<T> | null>(null);

  // Latest `load` wins, but its identity never re-triggers the fetch.
  const loadRef = useRef(load);
  useEffect(() => {
    loadRef.current = load;
  });

  useEffect(() => {
    let cancelled = false;
    loadRef.current().then(
      (data) => {
        if (!cancelled) {
          setFinished({
            keyString,
            attempt,
            result: { status: "ready", data },
          });
        }
      },
      (error: unknown) => {
        if (!cancelled) {
          setFinished({
            keyString,
            attempt,
            result: { status: "error", error },
          });
        }
      },
    );
    return () => {
      cancelled = true;
    };
  }, [keyString, attempt]);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  const current: Resource<T> =
    finished !== null &&
    finished.keyString === keyString &&
    finished.attempt === attempt
      ? finished.result
      : { status: "loading" };

  return { ...current, retry };
}
