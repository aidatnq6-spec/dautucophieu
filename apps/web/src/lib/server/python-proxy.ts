import "server-only";
import { randomBytes, randomUUID } from "node:crypto";
import { NextResponse, type NextRequest } from "next/server";
import { CSRF_COOKIE, SESSION_COOKIE, SessionError, assertMutation, assertRequestOrigin, verifyOwnerSession, type SessionAuth, type SessionConfig } from "./session";
import { retryRefused } from "./net-retry";
import { signInternalRequest } from "./python-client";
import { apiError } from "./session-handlers";

// Only business areas reach Python; identity and health stay on their own routes.
const AREAS = new Set(["profile", "risk", "ledger", "universe", "valuation", "overview", "research", "jobs", "reports", "notifications", "settings", "watchlist", "market", "macro", "trend", "fairvalue", "insights", "concentration", "performance", "events", "journal", "equity-budget", "deposit-book", "property-book", "cycle-targets", "allocation-plan", "process", "goal-timeline", "money-purposes", "accumulation", "cashflow", "rental-book", "earnings", "sectors", "glance", "drawdown", "giveback", "spend-goals", "baskets", "buy-check", "wealth-check", "contributions", "passive-income", "intangibles", "stock", "bank-figures", "annual-plans", "related-receivables", "esop", "five-forces", "indirect-notes", "segments", "balance-sheet", "commitment-book", "ai-docs", "quarter-forecast", "operating", "theses", "hindsight", "screener", "stress", "system-health", "lights", "funds", "asset-map", "month-bridge", "buy-plan", "performance-daily", "held-charts", "weekly-briefs", "usage", "history-stats", "financial-level", "invest-rate", "half-review", "household-stress", "wealth-plan", "asset-tiers", "closed-loop", "return-hurdle", "phase-stocks", "stock-groups", "portfolio-links", "buy-context", "index-zones", "risk-book", "monthly-check", "model-portfolios", "dividend-deposit", "year-end", "year-review", "year-goals", "speech"]);
const SEGMENT = /^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,127}$/;
const MAX_BODY = 1_048_576;
const UPLOAD_BODY = 9_000_000;  // Thu chi hằng tháng: a workbook with pictures, as base64
// Reading a PDF downloads it (up to 60 s) and may OCR scanned pages on this machine (about a minute for 60 pages).
// Listening loads the model first (about 10 s) and may wait for another recording.
const PDF_READ_MS = 300_000, SPEECH_MS = 60_000, DEFAULT_MS = 15_000;

type BridgeConfig = { origin: string; token: string; hmacSecret: string };

function noStore(response: NextResponse) {
  response.headers.set("Cache-Control", "no-store");
  return response;
}

export async function proxyInternal(request: NextRequest, segments: string[], auth: SessionAuth, config: SessionConfig, bridge: BridgeConfig,
  fetcher: typeof fetch = fetch) {
  if (!segments.length || !AREAS.has(segments[0]) || segments.some((s) => !SEGMENT.test(s) || s === "." || s === "..")) {
    return noStore(NextResponse.json({ code: "not_found", message: "Không tìm thấy." }, { status: 404 }));
  }
  const method = request.method;
  let body = "";
  try {
    if (method === "GET") {
      assertRequestOrigin(request, config);
    } else {
      assertMutation(request, request.cookies.get(CSRF_COOKIE)?.value, config);
      if (request.headers.get("content-type")?.split(";")[0] !== "application/json") throw new SessionError(400, "invalid_request", "Yêu cầu không hợp lệ.");
      body = await request.text();
      if (body.length > (segments.join("/") === "cashflow/import" ? UPLOAD_BODY : MAX_BODY)) throw new SessionError(413, "request_too_large", "Yêu cầu quá lớn.");
    }
    const owner = await verifyOwnerSession(request.cookies.get(SESSION_COOKIE)?.value, auth, config);
    const target = "/internal/" + segments.join("/");
    const headers = signInternalRequest(bridge, { uid: owner.uid, method, target, body, timestamp: Math.floor(Date.now() / 1000),
      nonce: randomBytes(16).toString("hex"), correlationId: randomUUID() });
    let upstream: Response;
    try {
      upstream = await retryRefused(() => fetcher(bridge.origin + target, { method, headers: body ? { ...headers, "content-type": "application/json" } : headers,
        body: body || undefined, cache: "no-store", redirect: "error", signal: AbortSignal.timeout(segments.at(-1) === "read-pdf" ? PDF_READ_MS : segments[0] === "speech" ? SPEECH_MS : DEFAULT_MS) }));
    } catch { throw new SessionError(502, "bridge_unavailable", "Dịch vụ nội bộ chưa sẵn sàng."); }
    let data: unknown;
    try { data = await upstream.json(); } catch { throw new SessionError(502, "bridge_unavailable", "Dịch vụ nội bộ trả dữ liệu không hợp lệ."); }
    return noStore(NextResponse.json(data, { status: upstream.status }));
  } catch (error) { return apiError(error); }
}
