import { describe, expect, it } from "vitest";
import { belowOwnMedian, inputText, INPUT, ownMultiple, peerGapLines } from "./fair-value-view";

describe("ownMultiple", () => {
  it("shows today's multiple beside its own five-year median, as the index rows do", () => {
    expect(ownMultiple({ now: "5.72", median_3y: "6.37", median_5y: "6.22", lower_3y: "4/37" }))
      .toEqual({ now: "5,72", median: "trung vị 5 năm 6,22" });
  });
  it("says a loss and a short history instead of leaving a bare dash", () => {
    expect(ownMultiple({ now: null, median_3y: "8", median_5y: "9.5", lower_3y: null })).toEqual({ now: "lỗ 4 quý", median: "trung vị 5 năm 9,50" });
    expect(ownMultiple({ now: "3", median_3y: "2.5", median_5y: null, lower_3y: "1/20" })).toEqual({ now: "3,00", median: "trung vị 3 năm 2,50" });
    expect(ownMultiple(null)).toBeNull();
    expect(ownMultiple(undefined)).toBeNull();
  });
});

describe("belowOwnMedian", () => {
  const h = (pe: [string | null, string | null] | null, pb: [string | null, string | null] | null) => ({ date: "2026-12-04",
    pe: pe && { now: pe[0], median_3y: null, median_5y: pe[1], lower_3y: null }, pb: pb && { now: pb[0], median_3y: null, median_5y: pb[1], lower_3y: null } });
  it("keeps a ticker whose multiple is under its own five-year median", () => {
    const cheapPe = h(["5.72", "6.22"], ["1.40", "1.31"]);
    expect(belowOwnMedian(cheapPe, "all")).toBe(true);
    expect(belowOwnMedian(cheapPe, "pe")).toBe(true);
    expect(belowOwnMedian(cheapPe, "pb")).toBe(false);
    expect(belowOwnMedian(cheapPe, "both")).toBe(false);
    expect(belowOwnMedian(h(["5", "6"], ["1", "1.3"]), "both")).toBe(true);
    expect(belowOwnMedian(h(["6.22", "6.22"], null), "pe")).toBe(false);  // at the median is not under it
  });
  it("leaves out a loss, a short history and a ticker without a series, never guessing", () => {
    expect(belowOwnMedian(h([null, "9"], ["1", "2"]), "pe")).toBe(false);  // loss: no P/E today
    expect(belowOwnMedian(h(["3", null], null), "pe")).toBe(false);  // under five years: no five-year median
    expect(belowOwnMedian(null, "pb")).toBe(false);
    expect(belowOwnMedian(undefined, "all")).toBe(true);
  });
});


describe("P/E, P/B cùng ngành toàn sàn (16/12/2026)", () => {
  it("names the comparison group as text and counts the outliers left out", () => {
    expect(`${INPUT.group} ${inputText("group", "Thép (ICB cấp 4)")}`).toBe("Nhóm so sánh Thép (ICB cấp 4)");
    expect(`${INPUT.outliers} ${inputText("outliers", 2)}`).toBe("Outlier đã bỏ 2");
  });
});


describe("EV/EBITDA lịch sử (16/12/2026)", () => {
  it("shows the five-year median and today's multiple as plain numbers", () => {
    expect(`${INPUT.ev_ebitda_median} ${inputText("ev_ebitda_median", "5.3800")}`).toBe("EV/EBITDA trung vị 5 năm 5,3800");
    expect(`${INPUT.ev_ebitda_now} ${inputText("ev_ebitda_now", "2.88")}`).toBe("EV/EBITDA hiện tại 2,88");
    expect(`${INPUT.quarters} ${inputText("quarters", 20)}`).toBe("Số quý 20");
    expect(`${INPUT.dividend_years} ${inputText("dividend_years", "2024–2026")}`).toBe("Khung năm 2024–2026");
    expect(`${INPUT.dividend_avg3_before} ${inputText("dividend_avg3_before", "1400.0000")}`).toBe(`Bình quân khung trước ${inputText("eps", "1400.0000")}`);
    expect(`${INPUT.dividend_years_before} ${inputText("dividend_years_before", "2023–2025")}`).toBe("Khung trước 2023–2025");
  });
});

describe("peerGapLines (Bội số lệch ngành, 16/12/2026)", () => {
  const one = (own: string | null, level: string | null, reason: string | null = null) =>
    ({ own, median: "10", low: "6", high: "14", level, reason });
  it("says a multiple beyond the group's Tukey fences and flags it", () => {
    expect(peerGapLines({ group: "Thép (ICB cấp 4)", pe: one("30", "high"), pb: one("1.2", "within") })).toEqual([
      { text: "P/E 30,00 cao bất thường so với Thép (ICB cấp 4): rào Tukey 6,00–14,00, trung vị 10,00.", flag: true },
      { text: "P/B 1,20 trong khoảng ngành: rào Tukey 6,00–14,00, trung vị 10,00.", flag: false }]);
  });
  it("gives the reason when the gap cannot be told, and nothing without a group", () => {
    expect(peerGapLines({ group: "Thép", pe: one(null, null, "P/E của mã không dương"), pb: one("3", "low") })).toEqual([
      { text: "P/E so với ngành: chưa tính được (P/E của mã không dương).", flag: false },
      { text: "P/B 3,00 thấp bất thường so với Thép: rào Tukey 6,00–14,00, trung vị 10,00.", flag: true }]);
    expect(peerGapLines(null)).toEqual([]);
  });
  it("labels a widely spread group instead of giving a level (16/12/2026)", () => {
    const pe = { ...one("60", null, "Nhóm phân tán rộng (Q3/Q1 = 3,71 lần, trên 3): so sánh P/E kém tin cậy"), spread: "3.71", dispersed: true };
    expect(peerGapLines({ group: "Xây dựng", pe, pb: one("1.2", "within") })[0]).toEqual({
      text: "P/E 60,00 so với Xây dựng: nhóm phân tán rộng (Q3/Q1 = 3,71 lần, trên 3), so sánh kém tin cậy nên không xếp mức.", flag: false });
    expect(`${INPUT.dispersion} ${inputText("dispersion", "3.7100")}`).toBe("Nhóm phân tán rộng, Q3/Q1 3,71 lần");
  });
  it("says a high P/E comes from a sunken four-quarter profit, without the warning (16/12/2026)", () => {
    const pe = { ...one("86", "high_drop"), profit_ratio: "0.19" };
    expect(peerGapLines({ group: "Ngân hàng", pe, pb: one("1.2", "within") })[0]).toEqual({
      text: "P/E 86,00 trên rào Tukey của Ngân hàng (6,00–14,00, trung vị 10,00) vì lợi nhuận 4 quý chỉ bằng 19,0% bình quân 3 năm: "
        + "P/E cao do lợi nhuận giảm mạnh, không phải do giá.", flag: false });
  });
  it("says a high P/B is explained by a ROE above the group's, without the warning (16/12/2026)", () => {
    const pb = { ...one("3", "high_roe"), roe: "0.3", roe_median: "0.1" };
    expect(peerGapLines({ group: "Thép", pe: one("10", "within"), pb })[1]).toEqual({
      text: "P/B 3,00 trên rào Tukey của Thép (6,00–14,00, trung vị 10,00) nhưng P/E trong khoảng ngành: ROE ngầm định (P/B ÷ P/E) 30,0% "
        + "cao hơn trung vị nhóm 10,0%, nên P/B cao vì ROE cao.", flag: false });
  });
});
