import { randomBytes } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "@playwright/test";
import { laneFiles } from "./e2e-lanes.mjs";

// Specs live in the repository-level tests/e2e; resolve their imports from this app's node_modules.
const here = path.dirname(fileURLToPath(import.meta.url));
process.env.NODE_PATH = path.join(here, "node_modules");
(createRequire(import.meta.url)("module") as { _initPaths(): void })._initPaths();

// One-off secrets per run; the e2e session verifier is refused outside `next dev`.
const session = process.env.INVESTMENT_E2E_SESSION ?? randomBytes(24).toString("hex");
process.env.INVESTMENT_E2E_SESSION = session;
const env = {
  FIREBASE_OWNER_UID: "e2e-owner",
  INTERNAL_API_TOKEN: process.env.INTERNAL_API_TOKEN ?? randomBytes(24).toString("hex"),
  INTERNAL_API_HMAC_SECRET: process.env.INTERNAL_API_HMAC_SECRET ?? randomBytes(24).toString("hex"),
  APP_ORIGIN: process.env.APP_ORIGIN ?? "http://127.0.0.1:3100",
  PYTHON_API_ORIGIN: "http://127.0.0.1:8765",
  E2E_PYTHON_PORT: "8765",
  INVESTMENT_E2E_AUTH: "1",
  INVESTMENT_E2E_SESSION: session,
};

// E2E_LANE = "2/3" (verify.ps1): this run takes its share of the spec files, by the seconds each took when last measured.
const specs = path.join(here, "..", "..", "tests", "e2e");
const lane = process.env.E2E_LANE;
const mine = lane ? laneFiles(readdirSync(specs).filter((f) => f.endsWith(".spec.ts")), JSON.parse(readFileSync(path.join(specs, "durations.json"), "utf8")), lane) : null;

export default defineConfig({
  testDir: "../../tests/e2e",
  outputDir: lane ? `test-results/lane-${lane[0]}` : "test-results",
  timeout: 60_000,
  // The run is served by `next dev`, which slows as it goes: a page's script has been seen to start only after 5 s while every API answered in
  // under 20 ms (09/11/2026). One retry covers Windows' passing ERR_NO_BUFFER_SPACE; Playwright still reports such a test as flaky.
  expect: { timeout: 15_000 },
  retries: 1,
  workers: 1,
  // Failing tests keep a trace (test-results/, not in Git) so an occasional failure can be replayed.
  use: { baseURL: env.APP_ORIGIN, trace: "retain-on-failure", screenshot: "only-on-failure" },
  // The backend keeps state for the whole run: onboarding starts from an empty store, the rest seed idempotently.
  projects: [
    { name: "onboarding", testMatch: /onboarding\.spec\.ts/ },
    { name: "flows", ...(mine ? { testMatch: mine.map((f) => `**/${f}`) } : {}), testIgnore: /onboarding\.spec\.ts/, dependencies: ["onboarding"] },
  ],
  webServer: process.env.E2E_EXTERNAL_SERVERS ? undefined : [
    { command: "..\\..\\.venv\\Scripts\\python.exe ..\\..\\tests\\e2e\\fixture_backend.py", url: "http://127.0.0.1:8765/health", env, reuseExistingServer: false, timeout: 60_000 },
    { command: "npx next dev --hostname 127.0.0.1 --port 3100", url: "http://127.0.0.1:3100/login", env, reuseExistingServer: false, timeout: 180_000 },
  ],
});
