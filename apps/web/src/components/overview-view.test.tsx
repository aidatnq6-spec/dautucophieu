import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { OverviewView } from "./overview-view";

vi.mock("./goal-scorecard", () => ({ GoalScorecard: () => null }));
vi.mock("./decision-summary", () => ({ DecisionSummary: () => null }));
const overview = { provenance: "vnstock_adjusted", as_of: "2027-01-02", setup: { profile: true, risk: true, universe_version: 1, universe_status: "complete" }, decision: {}, items: [],
  holdings: [], quality_notes: [], capital: null, ledger: { cash: "0", realized_gain: "0" } };
const glance = { session_date: "2026-12-31", kpis: { market_value: "0", unrealized_gain: "0", day_change: null, day_change_ratio: null, vnindex: "1252.4", vnindex_change_ratio: "0.01",
  performance: null, room: null, over_budget: null, held_count: 0, unpriced: [], no_prior_close: [], price_dates: [] },
  attention: { items: [], events: [], over_limit: [], journal_reviews: [], latest_report: null } };
const answer = (status: number, body: unknown) => new Response(JSON.stringify(body), { status });
let asked = 0, glanceAnswer: (n: number) => Promise<Response>;

beforeEach(() => {
  asked = 0;
  vi.stubGlobal("fetch", vi.fn((url: string) => url.endsWith("/glance") ? glanceAnswer(++asked)
    : Promise.resolve(url.endsWith("/overview") ? answer(200, overview) : answer(200, { budget: { status: "no_total" } }))));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("says the quick numbers did not load, and why, and loads them when asked again", async () => {
  glanceAnswer = (n) => Promise.resolve(n === 1 ? answer(502, { code: "bridge_unavailable", message: "Dịch vụ nội bộ chưa sẵn sàng." }) : answer(200, glance));
  render(<OverviewView />);
  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toContain("Chưa tải được Số liệu nhanh và Cần để ý");
  expect(alert.textContent).toContain("Dịch vụ nội bộ chưa sẵn sàng.");
  expect(screen.queryByRole("region", { name: "Cần để ý" })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Thử lại" }));
  expect(await screen.findByRole("region", { name: "Cần để ý" })).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
  expect(asked).toBe(2);
});

it("says it is still loading rather than showing nothing", async () => {
  glanceAnswer = () => new Promise(() => undefined);
  render(<OverviewView />);
  expect(await screen.findByText("Đang tải Số liệu nhanh và Cần để ý…")).toBeTruthy();
});
