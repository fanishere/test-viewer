"use client";

import { fetchTestRuns, type TestRunSummary } from "@/lib/api";
import { useResource } from "@/lib/useResource";
import { TestRunOverview } from "./TestRunOverview";
import { Pagination } from "./Pagination";

import styles from "./TestRunOverviewList.module.css";

const PER_PAGE = 10;
/** Skeleton mirrors the loaded page: one placeholder per expected row. */
const SKELETON_CARDS = PER_PAGE;

export interface TestRunOverviewListProps {
  readonly page: number;
  readonly onPageChange: (page: number) => void;
}

export function TestRunOverviewList({
  page,
  onPageChange,
}: TestRunOverviewListProps) {
  const resource = useResource([page], () => fetchTestRuns(page, PER_PAGE));

  if (resource.status === "loading") {
    return (
      <>
        <ul className={styles.list} aria-busy="true">
          {Array.from({ length: SKELETON_CARDS }, (_, index) => (
            <li key={index} className={styles.skeletonCard}>
              <div className={`${styles.skeletonLine} ${styles.skeletonWide}`} />
              <div className={styles.skeletonBar} />
              <div className={styles.skeletonLine} />
            </li>
          ))}
        </ul>
        <Pagination page={1} count={1} onPageChange={() => {}} />
      </>
    );
  }

  if (resource.status === "error") {
    return (
      <div className={styles.stateBox} role="alert">
        <p>Couldn&apos;t load test runs.</p>
        <button type="button" className={styles.retryButton} onClick={resource.retry}>
          Retry
        </button>
      </div>
    );
  }

  const data = resource.data;
  const runs: readonly TestRunSummary[] = data.runs;
  const totalPages = Math.max(1, Math.ceil(data.total / data.per_page));
  const start = (data.page - 1) * data.per_page;

  if (runs.length === 0) {
    return (
      <div className={styles.stateBox}>
        <p>No test runs yet</p>
      </div>
    );
  }

  return (
    <>
      <ul className={styles.list}>
        {runs.map((run) => (
          <TestRunOverview key={run.id} run={run} />
        ))}
      </ul>
      <div className={styles.footer}>
        <div role="status" className={styles.range}>
          Showing {start + 1}–{start + runs.length} of {data.total} runs
        </div>
        <Pagination
          page={data.page}
          count={totalPages}
          onPageChange={onPageChange}
        />
      </div>
    </>
  );
}
