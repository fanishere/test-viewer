import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// Auto-cleanup only engages when RTL can detect the test framework's
// globals; this project imports vitest APIs explicitly, so clean up by hand.
afterEach(cleanup);
