import { describe, expect, it } from "vitest";
import { leadText, rateText, readWaitingRate, reasonText, type BuyingWaysView, type Way } from "./buying-ways";

const way = (id: Way["way"], median: string, worst: string): Way => ({ way: id, median, worst, worst_from: "2007-10", best: "2.0000", best_from: "2004-01", lost: 1, lowest: worst, won: 5 });
const v = (over: Partial<BuyingWaysView>): BuyingWaysView => ({ years: 5, drop: 20, from: "2000-07", to: "2026-11", reason: null, missing: null, periods: 10, separate: 2, with_dip: 4, left_out: 0, rate: null, rates: { from: 2000, to: 2025, low: "4.89", high: "13.59" }, today_rate: "5.63",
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
    expect(reasonText(v({ reason: "no_rates" }))).toContain("hãy nhập");
  });
  it("says whose interest was used and how many periods that left out", () => {
    expect(rateText(v({}))).toBe("Tiền chưa mua hưởng lãi tiền gửi 12 tháng của chính năm đó, từ 4,89% đến 13,59%/năm (2000–2025, số của Ngân hàng Nhà nước do Ngân hàng Phát triển châu Á công bố; mức cuối năm, riêng 2000–2010 là ước tính của nguồn).");
    expect(rateText(v({ left_out: 35 }))).toContain("chưa có đủ lãi cho 35 kỳ nên không tính các kỳ đó; nhập 5,63 (lãi 12 tháng hiện tại)");
    expect(rateText(v({ rate: "9.5", rates: null }))).toContain("9,5%/năm (bạn nhập)");
  });
  it("reads the rate typed, empty meaning each year's own", () => {
    expect(readWaitingRate(" ")).toEqual({ ok: "years" });
    expect(readWaitingRate("9,5")).toEqual({ ok: "9.5" });
    for (const bad of ["31", "abc", "5,123"]) expect(readWaitingRate(bad)).toHaveProperty("error");
  });
});
