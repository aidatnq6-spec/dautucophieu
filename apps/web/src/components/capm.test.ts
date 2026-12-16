import { describe, expect, it } from "vitest";
import { waccLine, waccFloorNote, type Wacc } from "./capm";

const base: Wacc = { quy: "2026-Q3", no_vay: "1000000000000", von_chu: "1000000000000", lai_vay_4_quy: "80000000000", kd_thuc_te: "0.1", kd: "0.1",
  kd_la_rf: false, thue: "0.2", ty_le_no: "0.5", ty_le_von_chu: "0.5", ke: "0.1421", beta_khong_no: "0.6667", wacc: "0.1111", reason: null,
  luu_y: "WACC = …" };

describe("Chi phí vốn bình quân (CGBA bài 3.2, 16/12/2026)", () => {
  it("writes WACC with each weight and cost, the quarter and the unlevered beta", () => {
    expect(waccLine(base)).toBe("Chi phí vốn bình quân (WACC) quý 30/09/2026: 11,11% = nợ vay 50,0% × Kd 10,00% × (1 − 20%) "
      + "+ vốn chủ 50,0% × Ke 14,21% · β không đòn bẩy 0,67");
  });
  it("says when the bond yield stood in for a lower actual cost of debt", () => {
    expect(waccFloorNote({ ...base, kd_thuc_te: "0.02", kd: "0.0445", kd_la_rf: true }))
      .toBe("Kd thực tế 2,00% thấp hơn Rf (thường do vốn hóa lãi vay hoặc vay rất ít) nên lấy Rf 4,45%.");
    expect(waccFloorNote(base)).toBeNull();
  });
  it("drops the debt term without borrowing and gives the reason when a figure is missing", () => {
    expect(waccLine({ ...base, ty_le_no: "0", ty_le_von_chu: "1", kd: null, kd_thuc_te: null, wacc: "0.1095", ke: "0.1095", beta_khong_no: "0.8" }))
      .toBe("Chi phí vốn bình quân (WACC) quý 30/09/2026: 10,95% = Ke (không có nợ vay) · β không đòn bẩy 0,80");
    expect(waccLine({ ...base, wacc: null, reason: "Chưa có Ke (thiếu Rf, beta hoặc ERP)" }))
      .toBe("Chi phí vốn bình quân (WACC): chưa tính được (Chưa có Ke (thiếu Rf, beta hoặc ERP)).");
    expect(waccLine(null)).toBeNull();
  });
});
