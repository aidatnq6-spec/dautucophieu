import { describe, expect, it } from "vitest";
import { verdictText, whyNot, type HalfReviewOk } from "./half-review";

const r = (over: Partial<HalfReviewOk>): HalfReviewOk => ({ status: "ok", from: "2026-05-29", to: "2026-11-30", months: [], rate: "8", rate_from: "goal", start: "1", end: "1", planned_end: "1", gap: "-11000000",
  put_in: "0", planned_put_in: "0", parts: { market: "0", own: "0", contribution: "0" }, verdict: "goal", savings: { rate: null, goal: null, months: 0, missing: [] },
  inflation: { assumed: null, latest: null, date: null }, ...over });

describe("Rà soát 6 tháng", () => {
  it("points at the goal when the market did it, at the habits when the owner did", () => {
    expect(verdictText(r({}))).toMatch(/^Thấp hơn kế hoạch 11\.000\.000.*xem lại mục tiêu/);
    expect(verdictText(r({ verdict: "habits" }))).toContain("xem lại cách làm");
    expect(verdictText(r({ verdict: "on_track", gap: "5" }))).toContain("chưa cần đổi gì");
  });
  it("names what is missing", () => {
    expect(whyNot({ status: "missing", reason: "no_prices", symbols: ["AAA", "BBB"] })).toContain("AAA, BBB");
    expect(whyNot({ status: "missing", reason: "too_short" })).toContain("chưa đủ một tháng");
  });
});
