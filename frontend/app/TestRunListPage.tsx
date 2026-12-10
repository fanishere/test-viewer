"use client";

import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";

import { TestRunOverviewList } from "@/components/runs-list/TestRunOverviewList";
import { UploadModal } from "@/components/upload/UploadModal";

import styles from "./TestRunListPage.module.css";

function parsePageParam(raw: string | null): number {
  const value = Number.parseInt(raw ?? "1", 10);
  return Number.isFinite(value) && value >= 1 ? value : 1;
}

function RunListPageBody() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const page = parsePageParam(searchParams.get("page"));
  const [modalOpen, setModalOpen] = useState(false);

  return (
    <div className={styles.page}>
      <div className={styles.frame}>
        <header className={styles.header}>
          <div>
            <h1 className={styles.title}>All test runs</h1>
            <div className={styles.subtitle}>Newest received first</div>
          </div>
          <button
            type="button"
            className={styles.uploadButton}
            onClick={() => setModalOpen(true)}
          >
            <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M12 16V4M7 9l5-5 5 5M4 20h16"></path>
            </svg>
            Upload results
          </button>
        </header>
        <TestRunOverviewList
          page={page}
          onPageChange={(next) => {
            router.push(next === 1 ? "/" : `/?page=${next}`);
          }}
        />
      </div>
      <UploadModal open={modalOpen} onClose={() => setModalOpen(false)} />
    </div>
  );
}

export function TestRunListPage() {
  return (
    <Suspense>
      <RunListPageBody />
    </Suspense>
  );
}
