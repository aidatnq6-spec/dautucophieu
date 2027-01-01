import { describe, expect, it } from "vitest";
import { yearLowNow, yearLowRecord, type YearLowView } from "./year-low";

const view = (v: Partial<YearLowView>) => ({ date: "2026-12-31", close: 1579.95, low: { date: "2026-12-28", close: 1556.94 }, above_low: 0.0148, off_high: -0.1805, open: "2026-12-24", finished: 12, deeper: 8, ...v }) as YearLowView;

describe("VN-Index at a year's low", () => {
  it("says how far the last close is from the low and when this occasion began", () => {
    expect(yearLowNow(view({}))).toBe("Phiên 31/12/2026, VN-Index 1.579,95 điểm, cao hơn đáy 1 năm 1,5% (1.556,94 điểm ngày 28/12/2026), thấp hơn đỉnh 1 năm 18,1%. Lần về đáy 1 năm này bắt đầu ngày 24/12/2026.");
    expect(yearLowNow(view({ date: "2026-12-28", close: 1556.94, open: null }))).toBe("Phiên 28/12/2026, VN-Index đóng cửa ở mức thấp nhất 1 năm: 1.556,94 điểm, thấp hơn đỉnh 1 năm 18,1%.");
  });
  it("counts how often it fell further, and says so when nothing can be compared", () => {
    expect(yearLowRecord(view({}))).toContain("8/12 lần trước, VN-Index còn giảm thêm hơn 10%");
    expect(yearLowRecord(view({ finished: 0, deeper: 0 }))).toContain("Chưa có lần nào");
  });
});
