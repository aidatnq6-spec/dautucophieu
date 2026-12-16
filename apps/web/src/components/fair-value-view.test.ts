import { describe, expect, it } from "vitest";
import { belowOwnMedian, inputText, INPUT, ownMultiple } from "./fair-value-view";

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
  });
});
