import { describe, expect, it } from "vitest";
import { groupButton, nowText, type ImpactRow } from "./macro-impact";

const row: ImpactRow = { chuoi: "Sữa", nganh: "Thực phẩm và đồ uống", da_duyet: true, khau: "dau_vao", yeu_to: "Tỷ giá USD/VND (bán Vietcombank)",
  chi_bao: "Tỷ giá USD/VND bán - Vietcombank", ma_chi_bao: "usd_vnd_vcb", khi_tang: "xau", trong_so: "phu", chieu: "tang", tac_dong: "xau",
  so_moi_nhat: { ngay: "2026-12-21", gia_tri: "26250" }, thay_doi: "0.0104", thieu: null,
  reading: { direction: "up", change: "0.0104", kind: "ratio", from: "2026-11-21", date: "2026-12-21", value: "26250", stale: false }, missing: null };

describe("what a macro variable does to a chain now", () => {
  it("says how the series moved and what that means for the chain", () => {
    expect(nowText(row)).toBe("tăng 1,0% → xấu");
    expect(nowText({ ...row, tac_dong: "trung_tinh", reading: { ...row.reading!, direction: "flat", change: "0.0031" } })).toBe("đi ngang 0,3% → trung tính");
  });
  it("reads a customs row over three months against the same months a year before", () => {
    const yoy = { direction: "up", change: "0.2", kind: "yoy_3m", from: "2025-09-30", date: "2026-11-30", value: "120000", stale: false } as const;
    expect(nowText({ ...row, tac_dong: "tot", reading: yoy })).toMatch(/^3 tháng đến 11\/2026 cao hơn cùng kỳ năm trước 20,0% → tốt$/);
  });
  it("says why a factor cannot be read yet", () => {
    expect(nowText({ ...row, tac_dong: "chua_danh_gia", reading: null, missing: { reason: "no_prior_year", max_age_days: 100 } }))
      .toBe("chưa đánh giá được: chưa có số cùng kỳ năm trước");
  });
  it("labels a group with how many chains it reaches and how many it hurts now", () => {
    expect(groupButton({ id: "ty_gia", ten: "Tỷ giá", chi_bao: ["usd_vnd_vcb"], dong: [row, { ...row, chuoi: "Thép" }, { ...row, yeu_to: "Khác" }], dem: { tot: 0, xau: 2, trung_tinh: 0, chua_danh_gia: 0 } }))
      .toBe("Tỷ giá (2 chuỗi)");
  });
});
