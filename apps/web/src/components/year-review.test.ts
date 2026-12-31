import { describe, expect, it } from "vitest";
import { missingText, openingYear, pctText } from "./year-review";

describe("Tổng kết năm", () => {
  it("writes shares with one decimal, signed or not", () => {
    expect(pctText("0.045")).toBe("+4,5%");
    expect(pctText("-0.1234")).toBe("−12,3%");
    expect(pctText("0.3", false)).toBe("30,0%");
    expect(pctText(null)).toBe("—");
  });
  it("names the months not entered and never fills them", () => {
    expect(missingText(["2026-02", "2026-05"])).toBe("chưa nhập 2 tháng: 02/2026, 05/2026");
    expect(missingText([])).toBeNull();
  });
  it("opens at the year just over through January, while its list of year-end tasks is still open", () => {
    expect(["2026-12-31", "2027-01-01", "2027-01-31", "2027-02-01"].map(openingYear)).toEqual([2026, 2026, 2026, 2027]);
  });
});
