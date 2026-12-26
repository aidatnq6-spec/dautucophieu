import { describe, expect, it } from "vitest";
import { leadText, readWaitingRate, reasonText, type BuyingWaysView, type Way } from "./buying-ways";

const way = (id: Way["way"], median: string, worst: string): Way => ({ way: id, median, worst, worst_from: "2007-10", best: "2.0000", best_from: "2004-01", lost: 1, lowest: worst, won: 5 });
const v = (over: Partial<BuyingWaysView>): BuyingWaysView => ({ years: 5, drop: 20, from: "2000-07", to: "2026-11", reason: null, missing: null, periods: 10, separate: 2, with_dip: 4, rate: "5.63", rate_date: "2026-12-25",
  ways: [way("lump", "0.5966", "-0.6353"), way("monthly", "0.4139", "-0.2784"), way("dip", "0.4324", "-0.3230")], ...over });

describe("Mua một lần, mua đều hay mua thêm khi giảm sâu", () => {
  it("names the best middle result and the mildest worst case apart", () => {
    expect(leadText(v({}))).toBe("Mua một lần có mức lãi giữa cao nhất (+59,6% sau 5 năm), nhưng lần tệ nhất là −63,5%; mua đều có lần tệ nhất nhẹ nhất (−27,8%).");
    expect(leadText(v({ ways: [way("lump", "0.1000", "-0.5000"), way("monthly", "0.2000", "-0.1000")] }))).toBe("Mua đều có mức lãi giữa cao nhất (+20,0% sau 5 năm) và lần tệ nhất cũng nhẹ nhất (−10,0%).");
  });
  it("says why there is nothing to show", () => {
    expect(reasonText(v({}))).toBeNull();
    expect(reasonText(v({ reason: "index_gap", missing: "2001-09" }))).toBe("Kho VN-Index thiếu tháng 09/2001 nên chưa tính.");
    expect(reasonText(v({ reason: "too_short", years: 10 }))).toBe("Kho VN-Index từ 07/2000 đến 11/2026 chưa đủ cho kỳ 10 năm.");
    expect(reasonText(v({ reason: "no_rate" }))).toContain("hãy nhập");
  });
  it("reads the rate typed, empty meaning today's", () => {
    expect(readWaitingRate(" ")).toEqual({ ok: "now" });
    expect(readWaitingRate("9,5")).toEqual({ ok: "9.5" });
    for (const bad of ["31", "abc", "5,123"]) expect(readWaitingRate(bad)).toHaveProperty("error");
  });
});
