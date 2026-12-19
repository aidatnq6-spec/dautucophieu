import { describe, expect, it } from "vitest";
import { goldenSummary, placeText, targetRowText, targetSources, targetText, type GoldenRule, type InflationRow, type TargetRow } from "./vn-gdp";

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

describe("CPI bình quân so với chỉ tiêu (MAI buổi 1, 19/12/2026)", () => {
  const row: InflationRow = { nam: 2026, so_thang: 11, ngay: "2026-11-30", cpi_binh_quan: "4.44", lam_phat_co_ban: "4.19", chi_tieu: "4.5",
    nguon_chi_tieu: "Nghị quyết Quốc hội", link_chi_tieu: null, ngay_chi_tieu: "2025-11-13", chenh: "-0.06", vuot: false, ly_do: null };
  it("says whether the year-to-date average is within the target", () => {
    expect(targetText(row)).toBe("Bình quân 11 tháng 4,44% (lạm phát cơ bản 4,19%), thấp hơn chỉ tiêu 4,50% là 0,06 điểm.");
    expect(targetText({ ...row, so_thang: 12, cpi_binh_quan: "4.6", chenh: "0.1", vuot: true, lam_phat_co_ban: null }))
      .toBe("Bình quân cả năm 4,60%, vượt chỉ tiêu 4,50% là 0,10 điểm.");
    expect(targetText({ ...row, chi_tieu: null, chenh: null, vuot: null, ly_do: "Chưa nhập chỉ tiêu lạm phát năm 2026 (kèm nguồn)" }))
      .toBe("Bình quân 11 tháng 4,44% (lạm phát cơ bản 4,19%). Chưa nhập chỉ tiêu lạm phát năm 2026 (kèm nguồn).");
    expect(targetText({ ...row, cpi_binh_quan: "4.5", chenh: "0" })).toBe("Bình quân 11 tháng 4,50% (lạm phát cơ bản 4,19%), bằng chỉ tiêu 4,50%.");
  });
});

describe("Dòng chỉ tiêu của nguyên tắc vàng (19/12/2026)", () => {
  const row: TargetRow = { nam: 2026, gdp_chi_tieu: "10", cpi_chi_tieu: "4.5", chenh_chi_tieu: "5.5", bao_mon_chi_tieu: false, cpi_binh_quan: "4.44",
    so_thang: 11, chenh_thuc_te: "5.56", bao_mon_thuc_te: false, nguon_gdp: "Nghị quyết 244/2025/QH15", nguon_cpi: "Nghị quyết 244/2025/QH15", ly_do: null };
  it("sets the GDP target against the inflation target and the official average", () => {
    expect(targetRowText(row)).toBe("Năm 2026 theo chỉ tiêu: GDP 10,00% so với chỉ tiêu CPI 4,50% (chênh +5,50 điểm), so với CPI bình quân 11 tháng "
      + "4,44% của Cục Thống kê (chênh +5,56 điểm). Là chỉ tiêu, chưa phải số thực tế; không tính vào các năm trên.");
    expect(targetRowText({ ...row, cpi_chi_tieu: null, chenh_chi_tieu: null, bao_mon_chi_tieu: null, cpi_binh_quan: null, so_thang: null,
      chenh_thuc_te: null, bao_mon_thuc_te: null, ly_do: "Chưa nhập chỉ tiêu lạm phát năm 2026" }))
      .toBe("Năm 2026 theo chỉ tiêu: GDP 10,00%. Chưa nhập chỉ tiêu lạm phát năm 2026. Là chỉ tiêu, chưa phải số thực tế; không tính vào các năm trên.");
  });
});

describe("Nguồn của dòng chỉ tiêu (19/12/2026)", () => {
  it("names a shared resolution once, and both sources when they differ", () => {
    expect(targetSources("Nghị quyết 244/2025/QH15 của Quốc hội (GDP tăng từ 10% trở lên)", "Nghị quyết 244/2025/QH15 của Quốc hội (CPI bình quân khoảng 4,5%)"))
      .toBe("Nghị quyết 244/2025/QH15 của Quốc hội");
    expect(targetSources("Nghị quyết A", null)).toBe("Nghị quyết A");
    expect(targetSources("Nghị quyết A", "Nghị quyết A")).toBe("Nghị quyết A");
    expect(targetSources("Nghị quyết A (GDP)", "Chính phủ (CPI)")).toBe("GDP: Nghị quyết A (GDP); lạm phát: Chính phủ (CPI)");
  });
});
