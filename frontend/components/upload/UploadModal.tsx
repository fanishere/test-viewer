"use client";

import { useRef, useState } from "react";
import Dialog from "@mui/material/Dialog";
import { useRouter } from "next/navigation";

import { uploadTestRun, ApiError } from "@/lib/api";

import styles from "./UploadModal.module.css";

/** Mirrors the backend's 30 MB total cap (SHU-156 wording). */
const MAX_UPLOAD_BYTES = 30 * 1024 * 1024;
const OVERSIZE_MESSAGE = "Upload exceeds 30 MB limit.";

export interface UploadModalProps {
  readonly open: boolean;
  readonly onClose: () => void;
}

interface StagedFile {
  readonly name: string;
  readonly size: number;
}

function fileProblem(file: StagedFile): string {
  if (!/\.(xml|zip)$/i.test(file.name)) {
    return "Unsupported type. Use .xml or .zip";
  }
  if (file.size === 0) {
    return "File is empty";
  }
  return "";
}

function formatSize(bytes: number): string {
  return bytes >= 1048576
    ? `${(bytes / 1048576).toFixed(1)} MB`
    : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

/** Upload dialog (mockup modal + SHU-154 §5): drag-drop or browse,
 * per-file validation, POST on submit, navigate to the new run. */
export function UploadModal({ open, onClose }: UploadModalProps) {
  const router = useRouter();
  const [files, setFiles] = useState<readonly StagedFile[]>([]);
  const [drag, setDrag] = useState(false);
  const [runName, setRunName] = useState("");
  const [apiError, setApiError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const fileDataRef = useRef<readonly File[]>([]);

  const totalBytes = files.reduce((sum, file) => sum + file.size, 0);
  const oversize = files.length > 0 && totalBytes >= MAX_UPLOAD_BYTES;
  const good = files.filter((file) => !fileProblem(file) && !oversize);
  const summary = oversize
    ? OVERSIZE_MESSAGE
    : files.length === 0
      ? "No files selected"
      : `${good.length} ready${
          files.length > good.length
            ? `, ${files.length - good.length} will be skipped`
            : ""
        }`;

  function close() {
    setFiles([]);
    setDrag(false);
    setRunName("");
    setApiError(null);
    setSubmitting(false);
    fileDataRef.current = [];
    onClose();
  }

  function addFiles(list: FileList | readonly File[]) {
    const added = Array.from(list).map((f) => ({ name: f.name, size: f.size }));
    fileDataRef.current = [
      ...fileDataRef.current.filter(
        (existing) => !added.some((a) => a.name === existing.name),
      ),
      ...Array.from(list),
    ];
    setFiles((current) => [
      ...current.filter((f) => !added.some((a) => a.name === f.name)),
      ...added,
    ]);
    setApiError(null);
  }

  async function submit() {
    if (good.length === 0 || submitting) {
      return;
    }
    setSubmitting(true);
    setApiError(null);
    try {
      const created = await uploadTestRun(
        fileDataRef.current.filter((f) =>
          good.some((g) => g.name === f.name),
        ),
        runName,
      );
      close();
      router.push(`/runs/${created.id}`);
    } catch (error) {
      setSubmitting(false);
      if (
        error instanceof ApiError &&
        error.errors !== undefined &&
        error.errors.length > 0
      ) {
        setApiError(error.errors[0].message);
      } else {
        setApiError("Upload failed. Please try again.");
      }
    }
  }

  return (
    <Dialog
      open={open}
      onClose={(_event, reason) => {
        if (reason !== "backdropClick") close();
      }}
      aria-labelledby="upload-title"
      slotProps={{
        paper: { className: styles.paper },
        backdrop: { className: styles.backdrop },
      }}
    >
      <div className={styles.head}>
        <div>
          <h2 id="upload-title" className={styles.title}>
            Upload test run
          </h2>
          <p className={styles.hint}>
            Add one or more JUnit XML reports from the same run.
          </p>
        </div>
        <button
          type="button"
          className={styles.closeButton}
          aria-label="Close"
          onClick={close}
        >
          ×
        </button>
      </div>
      <div className={styles.body}>
        <label
          className={styles.dropZone}
          style={{
            borderColor: drag ? "var(--tv-link)" : "var(--tv-button-border)",
            backgroundColor: drag ? "var(--tv-drop-bg)" : undefined,
          }}
          onDragOver={(event) => {
            event.preventDefault();
            setDrag(true);
          }}
          onDragLeave={(event) => {
            const to = event.relatedTarget as Node | null;
            if (!event.currentTarget.contains(to)) {
              setDrag(false);
            }
          }}
          onDrop={(event) => {
            event.preventDefault();
            setDrag(false);
            addFiles(event.dataTransfer.files);
          }}
        >
          <span className={styles.zoneTitle}>
            {drag ? "Drop to add files" : "Drag files here or choose them"}
          </span>
          <span className={styles.zoneHint}>
            .xml files, or a .zip of reports, up to 30 MB total
          </span>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".xml,.zip"
            className={styles.fileInput}
            aria-label="Choose test result files"
            onChange={(event) => {
              if (event.target.files) {
                addFiles(event.target.files);
              }
              event.target.value = "";
            }}
          />
        </label>
        {files.length > 0 &&
          files.map((file) => {
            const problem = oversize ? "" : fileProblem(file);
            return (
              <div
                key={file.name}
                className={styles.fileRow}
                style={{
                  borderColor: problem
                    ? "var(--tv-red)"
                    : "var(--tv-border)",
                }}
              >
                <div className={styles.fileInfo}>
                  <div className={styles.fileName}>{file.name}</div>
                  <div
                    className={styles.fileNote}
                    style={{
                      color: problem ? "var(--tv-red)" : "var(--tv-green)",
                    }}
                  >
                    {problem
                      ? `✕ ${problem}`
                      : `✓ Ready · ${formatSize(file.size)}`}
                  </div>
                </div>
                <button
                  type="button"
                  className={styles.removeButton}
                  aria-label={`Remove ${file.name}`}
                  onClick={() => {
                    setFiles((current) =>
                      current.filter((f) => f.name !== file.name),
                    );
                    fileDataRef.current = fileDataRef.current.filter(
                      (f) => f.name !== file.name,
                    );
                  }}
                >
                  ×
                </button>
              </div>
            );
          })}
        {apiError !== null && (
          <div role="alert" className={styles.apiError}>
            {apiError}
          </div>
        )}
        <label className={styles.nameLabel}>
          Run name (optional)
          <input
            type="text"
            className={styles.nameInput}
            value={runName}
            placeholder="e.g. main #1482"
            onChange={(event) => setRunName(event.target.value)}
          />
        </label>
      </div>
      <div className={styles.footer}>
        <span role="status" className={styles.summary}>
          {submitting ? "Uploading…" : summary}
        </span>
        <button type="button" className={styles.cancelButton} onClick={close}>
          Cancel
        </button>
        <button
          type="button"
          className={styles.submitButton}
          disabled={good.length === 0 || oversize || submitting}
          onClick={() => void submit()}
        >
          Upload
        </button>
      </div>
    </Dialog>
  );
}
