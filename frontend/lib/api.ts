/** Shared API client + types (SHU-153 §1, §3).
 *
 * The browser calls FastAPI directly — no Next proxy, no BFF. The base
 * URL comes from NEXT_PUBLIC_API_URL (default http://localhost:8000) and
 * is defined exactly once here.
 */

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface RunTotals {
  readonly tests: number;
  readonly passed: number;
  readonly failed: number;
  readonly errors: number;
  readonly skipped: number;
}

export interface TestRunSummary {
  readonly id: number;
  readonly name: string | null;
  readonly received_at: string;
  readonly totals: RunTotals;
  readonly suites: number;
  readonly duration_s: number | null;
  readonly host: string | null;
}

export interface TestRunListResponse {
  readonly runs: readonly TestRunSummary[];
  readonly page: number;
  readonly per_page: number;
  readonly total: number;
}

export interface CaseSkip {
  readonly type: string | null;
  readonly message: string | null;
  readonly reason: string | null;
}

export interface CaseFailure {
  readonly type: string | null;
  readonly message: string | null;
  readonly trace: string | null;
}

export type CaseResult = "passed" | "failed" | "error" | "skipped";

export interface TestCase {
  readonly id: number;
  readonly name: string;
  readonly result: CaseResult;
  readonly duration_seconds: number | null;
  readonly failure: CaseFailure | null;
  readonly skip: CaseSkip | null;
  readonly system_out: string | null;
  readonly system_err: string | null;
}

export interface TestSuite {
  readonly id: number;
  readonly name: string;
  readonly duration_seconds: number | null;
  readonly tests: readonly TestCase[];
}

export interface TestRunDetail extends Omit<TestRunSummary, "suites"> {
  /** Detail replaces the list's suite count with the suites themselves. */
  readonly suites: readonly TestSuite[];
}

export interface UploadError {
  readonly message: string;
}

export interface UploadResponse {
  readonly id: number;
  readonly name: string | null;
  readonly received_at: string;
  readonly totals: RunTotals;
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    readonly errors?: readonly UploadError[],
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`);
  if (!response.ok) {
    throw new ApiError(
      response.status,
      `GET ${path} failed with ${response.status}`,
    );
  }
  return response.json() as Promise<T>;
}

export function fetchTestRuns(
  page: number,
  perPage: number,
): Promise<TestRunListResponse> {
  const params = new URLSearchParams({
    page: String(page),
    per_page: String(perPage),
  });
  return getJson<TestRunListResponse>(`/api/testruns?${params.toString()}`);
}

export function fetchTestRun(id: number): Promise<TestRunDetail> {
  return getJson<TestRunDetail>(`/api/testruns/${id}`);
}

/** POST multipart: xml files or one zip, optional run name (SHU-156).
 * API 400s carry {status, errors[{message}]}; surfaced on ApiError.errors. */
export async function uploadTestRun(
  files: readonly File[],
  name: string,
): Promise<UploadResponse> {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file, file.name);
  }
  if (name.trim()) {
    form.append("name", name.trim());
  }
  const response = await fetch(`${API_BASE_URL}/api/testruns/`, {
    method: "POST",
    body: form,
  });
  if (!response.ok) {
    let errors: UploadError[] | undefined;
    try {
      const body = (await response.json()) as { errors?: UploadError[] };
      errors = Array.isArray(body.errors) ? body.errors : undefined;
    } catch {
      // Non-JSON error body: the status line below is the message.
    }
    throw new ApiError(
      response.status,
      `POST /api/testruns/ failed with ${response.status}`,
      errors,
    );
  }
  return response.json() as Promise<UploadResponse>;
}
