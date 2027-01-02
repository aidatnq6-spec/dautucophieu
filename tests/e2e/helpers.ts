import { type Locator, type Page, test } from "@playwright/test";

// Shared by browser specs. Synthetic data only; seeding is idempotent so specs run in any order.
const ORIGIN = process.env.APP_ORIGIN ?? "http://127.0.0.1:3100";

export async function call(page: Page, method: "GET" | "POST" | "PUT", path: string, data?: unknown) {
  const { csrfToken } = await (await page.request.get("/api/session")).json();
  return page.request.fetch(`/api/internal/${path}`, { method, data, headers: { "x-csrf-token": csrfToken, origin: ORIGIN } });
}

export async function seedOwner(page: Page) {
  if ((await call(page, "GET", "profile")).status() === 404) {
    const profile = { as_of: "2026-10-24", emergency_reserve: "0", assets: [{ asset_id: "cash", kind: "deposit", amount: "1000000000", liquidity: "liquid" }] };
    const preview = await (await call(page, "POST", "profile/assessment", { profile, ledger_value: null })).json();
    await call(page, "PUT", "profile", { profile, ledger_value: null, reviewed_net: preview.net, expected_version: 0, request_id: "seed-p" });
  }
  if ((await call(page, "GET", "risk")).status() === 404) {
    const answers = Array.from({ length: 13 }, (_, i) => ({ question: i + 1, answer: "C" }));
    await call(page, "PUT", "risk", { answers, confirmed_conflicts: [], expected_version: 0, request_id: "seed-r" });
  }
  const ledger = await (await call(page, "GET", "ledger")).json();
  if (!ledger.state.positions.some((p: { security_id: string }) => p.security_id === "FPT")) {
    await call(page, "POST", "ledger/events", { event: { event_id: "seed-d", type: "deposit", effective_at: "2026-02-01", sequence: 0, amount: "100000000" },
      expected_version: ledger.version, request_id: "seed-l1" });
    await call(page, "POST", "ledger/events", { event: { event_id: "seed-b", type: "buy", effective_at: "2026-02-02", sequence: 0, security_id: "FPT",
      quantity: 100, price: "50000", fee: "0", tax: "0" }, expected_version: ledger.version + 1, request_id: "seed-l2" });
  }
}

let putBack = false;  // a retry starts a worker of its own, which then goes on to the next files
/** The store as it was before a test's first attempt, put back once when it is retried: a serial file then runs whole again from its first test,
 * and would trip over what the failed attempt had saved (29/12/2026). store_marks.py. */
async function markStore() {
  const { testId, retry } = test.info();
  const ask = (step: string) => fetch(`http://127.0.0.1:${process.env.E2E_PYTHON_PORT ?? "8765"}/e2e/${step}?test=${encodeURIComponent(testId)}`, { method: "POST" });
  if (retry > 0) {
    if (putBack) return;
    putBack = true;
    if ((await ask("restore")).ok) return;  // 404: the first attempt failed before it signed in
  }
  const marked = await ask("mark");
  if (!marked.ok) throw new Error(`The test backend did not mark its store: ${marked.status}`);
}

/** Every spec signs in through here, before anything is saved. */
export async function signIn(context: import("@playwright/test").BrowserContext) {
  await markStore();
  await context.addCookies([{ name: "investment_session", value: process.env.INVESTMENT_E2E_SESSION!, domain: "127.0.0.1", path: "/" }]);
}

/** Runs `check` on every path, four tabs at a time, for tests that only read each page (26/12/2026: one after another took half a minute). */
export async function onEachPage(context: import("@playwright/test").BrowserContext, size: { width: number; height: number }, paths: string[],
  check: (page: Page, path: string) => Promise<void>) {
  const left = [...paths];
  await Promise.all(Array.from({ length: 4 }, async () => {
    const page = await context.newPage();
    await page.setViewportSize(size);
    for (let path = left.shift(); path !== undefined; path = left.shift()) {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      await check(page, path);
    }
    await page.close();
  }));
}

/** The marks of a chart a style sheet paints over (01/01/2027: a later chart's rules reached four others): each fill or stroke an element is
 * given must be the one on the screen. Empty when all are; else "circle fill: given var(--good), shown rgb(…)". */
export async function wrongColors(chart: Locator): Promise<string[]> {
  return chart.evaluate((svg) => {
    const probe = document.createElement("i");
    svg.parentElement!.append(probe);
    const shown = (given: string) => { if (given === "none") return given; probe.style.color = ""; probe.style.color = given; return getComputedStyle(probe).color; };
    const wrong = [...svg.querySelectorAll("*")].flatMap((el) => (["fill", "stroke"] as const).flatMap((name) => {
      const given = (el as SVGElement).style[name] || el.getAttribute(name), now = getComputedStyle(el)[name];
      return given && shown(given) !== now ? [`${el.tagName} ${name}: given ${given}, shown ${now}`] : [];
    }));
    probe.remove();
    return wrong;
  });
}

/** A microphone that hears nothing real; the recording ends when its button is pressed again. */
export async function fakeMic(page: Page, allowed = true) {
  await page.addInitScript((ok) => {
    Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia: async () => { if (!ok) throw new DOMException("no", "NotAllowedError"); return { getTracks: () => [{ stop() {} }] }; } } });
    class Recorder { state = "inactive"; mimeType = "audio/webm"; ondataavailable = (_: unknown) => {}; onstop = () => {};
      start() { this.state = "recording"; } stop() { this.state = "inactive"; this.ondataavailable({ data: new Blob(["sound"]) }); this.onstop(); } }
    Object.assign(window, { MediaRecorder: Recorder, AudioContext: undefined });
  }, allowed);
}
