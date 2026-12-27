import { describe, expect, it } from "vitest";
import { type Crosses, crossNow, lawTexts } from "./index-crosses";

const view: Crosses = { date: "2026-12-25", close: 1573.14, fast: 1690.37, slow: 1765.95, range: [18, 30], rows: [
      { kind: "up", on: "2025-02-21", close: 1296.75, open: false, months: 18.5, change: 0.4048, after: 0.4351 }, { kind: "down", on: "2026-09-07", close: 1821.64, open: true, months: 3.6, change: -0.1364, after: null }],
    up: { count: 14, done: 14, in_range: 3, shortest: 0.1, longest: 26, known: 14, rose: 11, median: 0.0785 }, down: { count: 14, done: 13, in_range: 0, shortest: 0.4, longest: 12.9, known: 13, rose: 12, median: 0.1339 },
    usual: { median: 0.0808, rose: 0.6749 }, falls: [{ from: "2009-10-22", to: "2009-12-17", downs: 0 }, { from: "2010-05-06", to: "2012-01-06", downs: 2 }] };

describe("index crosses", () => {
  it("says where the averages stand now", () => {
    expect(crossNow(view)).toBe("Lần gần nhất: MA50 cắt xuống dưới MA200 ngày 07/09/2026, đến nay 3,6 tháng, VN-Index giảm 13,6%. Phiên 25/12/2026: MA50 1.690,37, MA200 1.765,95.");
  });
  it("sets what happened beside each law of the lesson, and leaves out what cannot be told", () => {
    const [spell, two, after] = lawTexts(view);
    expect(spell).toContain("thực tế 3/14 lần");
    expect(two).toContain("trong 2 đợt VN-Index giảm từ 25% đã xong, 1 đợt có đúng 2 lần, các đợt lần lượt có 0, 2 lần");
    expect(after).toContain("Sau khi cắt xuống: 12/13 lần VN-Index cao hơn sau 250 phiên");
    expect(lawTexts({ ...view, falls: [], usual: null, up: { ...view.up, done: 0, shortest: null } })).toEqual([]);
  });
});
