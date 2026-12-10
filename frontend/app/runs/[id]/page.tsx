import { Suspense } from "react";

import {
  TestRunDetailPage,
  RunNotFound,
} from "@/app/runs/[id]/TestRunDetailPage";
import styles from "@/app/runs/[id]/TestRunDetailPage.module.css";

/** Same skeleton the client page shows while its query is pending, so
 * the Suspense fallback and the data-loading state look identical. */
function RunDetailSkeleton() {
  return (
    <div className={styles.page}>
      <div className={styles.frame}>
        <div className={styles.skeleton} aria-busy="true">
          <div className={styles.skeletonLine} />
          <div className={styles.skeletonCards}>
            {Array.from({ length: 5 }, (_, index) => (
              <div key={index} className={styles.skeletonCard} />
            ))}
          </div>
          {Array.from({ length: 3 }, (_, index) => (
            <div key={index} className={styles.skeletonBlock} />
          ))}
        </div>
      </div>
    </div>
  );
}

/** Awaits params inside the Suspense boundary: with cacheComponents,
 * awaiting them in the Page itself blocks the whole route from
 * prerendering (nextjs.org/docs/messages/blocking-prerender-dynamic). */
async function RunDetail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  // §4: non-numeric ids are 404s — never a fetch with NaN.
  const runId = Number(id);
  if (!Number.isInteger(runId) || runId < 1) {
    return <RunNotFound />;
  }
  return <TestRunDetailPage runId={runId} />;
}

export default function RunDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  return (
    <Suspense fallback={<RunDetailSkeleton />}>
      <RunDetail params={params} />
    </Suspense>
  );
}
