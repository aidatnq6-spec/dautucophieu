import "server-only";
import { appendFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";

// Each time Windows' temporary ports start over it refuses exactly one new connection (WinError 10055, ENOBUFS in Node); the next try
// works. The Python side has the same retry and the measurements: backend/src/investment_agent/net_retry.py.
// "connect" matters: refused there, nothing was sent, so a transaction cannot be recorded twice.
const REFUSED = /\bconnect ENOBUFS\b/;

function refused(error: unknown): boolean {
  for (let e = error, depth = 0; e instanceof Error && depth < 5; e = e.cause, depth++) if (REFUSED.test(e.message)) return true;
  return false;
}

function log(ok: boolean) {
  const data = process.env.INVESTMENT_DATA_DIR;  // set by start-app.ps1 only, so test servers do not add to the count
  if (!data) return;
  try {
    const file = join(/* turbopackIgnore: true */ dirname(data), "logs", "net-retry.log");
    mkdirSync(dirname(file), { recursive: true });
    const now = new Date(Date.now() + 7 * 3_600_000).toISOString().slice(0, 19);
    appendFileSync(file, `${now}+07:00 web 10055 connect retry=${ok ? "ok" : "failed"}\n`);
  } catch { /* the request matters more than its log line */ }
}

export async function retryRefused<T>(call: () => Promise<T>): Promise<T> {
  try { return await call(); } catch (error) { if (!refused(error)) throw error; }
  try {
    const result = await call();
    log(true);
    return result;
  } catch (error) {
    log(!refused(error));  // another error means the connection itself was made or answered this time
    throw error;
  }
}
