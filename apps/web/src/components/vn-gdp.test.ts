import { describe, expect, it } from "vitest";
import { goldenSummary, placeText, type GoldenRule } from "./vn-gdp";

describe("placeText", () => {
  it("says the last year at least as high, and the rank since 1996", () => {
    expect(placeText({ rank: 2, of: 31, highest_since: { year: 1996, value: "9.34" }, first: 1985 }))
      .toBe("Nếu đạt: cao nhất kể từ 1996 (9,34%); đứng thứ 2 trong 31 năm từ 1996.");
  });
  it("says when a forecast is above every year given", () => {
    expect(placeText({ rank: 1, of: 31, highest_since: null, first: 1985 })).toBe("Nếu đạt: cao hơn mọi năm có số liệu (từ 1985); đứng thứ 1 trong 31 năm từ 1996.");
  });
});

describe("Nguyên tắc vàng GDP > CPI (MAI buổi 1, 19/12/2026)", () => {
  const rule: GoldenRule = { nam: [{ nam: 2020, gdp: "2.87", cpi: "3.23", chenh: "-0.36", bao_mon: true },
    { nam: 2025, gdp: "8.02", cpi: "3.32", chenh: "4.7", bao_mon: false }], so_nam: 2, so_nam_bao_mon: 1, nam_bao_mon: [2020],
    nam_chua_du: { nam: 2026, so_thang: 7, cpi: "4.38" }, ly_do: null, luu_y: "…" };
  it("counts the years real income eroded and names them", () => {
    expect(goldenSummary(rule)).toBe("Trong 2 năm có đủ số (2020–2025): 1 năm CPI không thấp hơn GDP, thu nhập thực bị bào mòn (2020). "
      + "Năm 2026 mới có 7 tháng CPI (bình quân 4,38%), chưa xếp loại.");
    expect(goldenSummary({ ...rule, nam: [], so_nam: 0, so_nam_bao_mon: 0, nam_bao_mon: [], nam_chua_du: null, ly_do: "Chưa có năm nào" }))
      .toBe("Chưa so được: Chưa có năm nào.");
    expect(goldenSummary({ ...rule, so_nam_bao_mon: 0, nam_bao_mon: [], nam_chua_du: null }))
      .toBe("Trong 2 năm có đủ số (2020–2025): không năm nào CPI cao hơn hoặc bằng GDP.");
  });
});
