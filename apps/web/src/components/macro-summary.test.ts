import { describe, expect, it } from "vitest";
import { ANCHORS, periodText, type SummaryRow } from "./macro-summary";

describe("Bảng tóm tắt vĩ mô (20/12/2026)", () => {
  const row: SummaryRow = { id: "tien_te", ten: "Tiền tệ", nhan: "thắt chặt", canh_bao: false, so: "Liên ngân hàng 1 tháng 7,46%", ky: "17/12/2026", ngay: "2026-12-17", ly_do: null, cu: false };
  it("marks an old figure beside its period and a missing one with a dash", () => {
    expect(periodText(row)).toBe("17/12/2026");
    expect(periodText({ ...row, cu: true })).toBe("17/12/2026 (số cũ)");
    expect(periodText({ ...row, ky: null })).toBe("—");
  });
  it("links every row to a block of the page", () => {
    expect(Object.keys(ANCHORS)).toEqual(["tien_te", "tai_khoa", "duong_lai_suat", "hanh_lang", "tin_dung", "ap_luc_ty_gia", "cu_soc", "lam_phat"]);
  });
});
