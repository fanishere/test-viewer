"use client";

import MuiPagination from "@mui/material/Pagination";
import PaginationItem from "@mui/material/PaginationItem";

import styles from "./Pagination.module.css";

/** Mockup prev/next buttons carry text labels, not arrow icons. */
function PreviousLabel(): React.ReactElement {
  return <span aria-hidden="true">Previous</span>;
}

function NextLabel(): React.ReactElement {
  return <span aria-hidden="true">Next</span>;
}

export interface PaginationProps {
  /** 1-based current page. */
  readonly page: number;
  /** Total number of pages. */
  readonly count: number;
  readonly onPageChange: (page: number) => void;
}

/** Number buttons + prev/next, mockup-shaped (44px targets, text labels).
 *
 * MUI boundary per SHU-153 §5: the only MUI consumer, driven through
 * props (count/page/onChange/siblingCount/boundaryCount/slots) — no sx.
 * Compact number window: siblingCount 1 + boundaryCount 1 keeps at most
 * ~7 number buttons visible — fidelity to the mockup's 1–5 window, not
 * its render-all-numbers pathology.
 */
export function Pagination({ page, count, onPageChange }: PaginationProps) {
  return (
    <nav aria-label="Pagination" className={styles.nav}>
      <MuiPagination
        page={page}
        count={count}
        onChange={(_event, value) => onPageChange(value)}
        siblingCount={1}
        boundaryCount={1}
        renderItem={(item) => (
          <PaginationItem
            {...item}
            slots={{ previous: PreviousLabel, next: NextLabel }}
          />
        )}
      />
    </nav>
  );
}
