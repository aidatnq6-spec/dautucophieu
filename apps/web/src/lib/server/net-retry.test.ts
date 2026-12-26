// @vitest-environment node
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
vi.mock("server-only", () => ({}));
import { retryRefused } from "./net-retry";
import { verifyOwnerSession } from "./session";

// As Node reports WinError 10055: fetch wraps it as a cause, firebase-admin copies its message.
const refused = () => Object.assign(new Error("connect ENOBUFS 127.0.0.1:8000"), { code: "ENOBUFS", syscall: "connect" });
const fetchRefused = () => new TypeError("fetch failed", { cause: refused() });
let root = "";
beforeEach(() => { root = mkdtempSync(join(tmpdir(), "net-retry-")); vi.stubEnv("INVESTMENT_DATA_DIR", join(root, "data")); });
afterEach(() => { vi.unstubAllEnvs(); rmSync(root, { recursive: true, force: true }); });
const log = () => readFileSync(join(root, "logs", "net-retry.log"), "utf8");

it("asks once more when Windows refused the connection, and logs no address", async () => {
  const call = vi.fn().mockRejectedValueOnce(fetchRefused()).mockResolvedValue("ok");
  expect(await retryRefused(call)).toBe("ok");
  expect(call).toHaveBeenCalledTimes(2);
  expect(log()).toMatch(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+07:00 web 10055 connect retry=ok\n$/);
});

it("gives up after the second refusal", async () => {
  const call = vi.fn().mockRejectedValue(fetchRefused());
  await expect(retryRefused(call)).rejects.toThrow("fetch failed");
  expect(call).toHaveBeenCalledTimes(2);
  expect(log()).toMatch(/retry=failed\n$/);
});

it.each([
  ["nothing listening", new TypeError("fetch failed", { cause: Object.assign(new Error("connect ECONNREFUSED"), { code: "ECONNREFUSED", syscall: "connect" }) })],
  ["a failure after the request may have been sent", new TypeError("fetch failed", { cause: Object.assign(new Error("write ENOBUFS"), { code: "ENOBUFS", syscall: "write" }) })],
  ["a timeout", new DOMException("timed out", "TimeoutError")],
])("never repeats a request after %s", async (_name, error) => {
  const call = vi.fn().mockRejectedValue(error);
  await expect(retryRefused(call)).rejects.toBe(error);
  expect(call).toHaveBeenCalledTimes(1);
});

it("keeps the owner signed in when the session check with Google was refused once", async () => {
  const verifySessionCookie = vi.fn().mockRejectedValueOnce(new Error("Error while making request: connect ENOBUFS 1.2.3.4:443. Error code: ENOBUFS"))
    .mockResolvedValue({ uid: "owner-1", auth_time: 1, firebase: { sign_in_provider: "google.com" } });
  const auth = { verifyIdToken: vi.fn(), createSessionCookie: vi.fn(), verifySessionCookie, revokeRefreshTokens: vi.fn() };
  expect((await verifyOwnerSession("s", auth, { ownerUid: "owner-1", origin: "http://127.0.0.1:3000" })).uid).toBe("owner-1");
});
