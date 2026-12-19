import { describe, expect, it } from "vitest";
import { cashText, countsText, creditText, fisherText, m2Text, moveText, omoText, spreadLine, type Cash, type Credit, type Fisher, type M2, type Move, type Omo, type SpreadDay } from "./monetary-transmission";

describe("Lãi suất ngắn–dài và truyền dẫn tiền tệ (MAI buổi 1, 19/12/2026)", () => {
  const day: SpreadDay = { ngay: "2026-12-17", tpcp_10y: "4.46", qua_dem: "2.16", mot_thang: "7.46", chenh_qua_dem: "2.3", chenh_mot_thang: "-3",
    dao_nguoc_qua_dem: false, dao_nguoc_mot_thang: true };
  it("puts the 10-year yield beside both short rates with signed gaps", () => {
    expect(spreadLine(day)).toBe("17/12/2026: TPCP 10 năm 4,46%; qua đêm 2,16% (chênh +2,30 điểm); 1 tháng 7,46% (chênh −3,00 điểm).");
    expect(countsText({ so_ngay: 54, so_ngay_dao_nguoc_mot_thang: 52, so_ngay_dao_nguoc_qua_dem: 27 }))
      .toBe("Trong 54 ngày có đủ ba số: 52 ngày lãi 1 tháng cao hơn TPCP 10 năm, 27 ngày lãi qua đêm cao hơn.");
  });
  it("says each move against twenty sessions before, or why it cannot", () => {
    const move: Move = { ngay: "2026-12-17", gia_tri: "7.46", ngay_so_sanh: "2026-11-18", so_sanh: "5.76", thay_doi: "1.7", huong: "tang" };
    expect(moveText(move)).toBe("7,46% (17/12/2026), ↑ tăng 1,70 điểm so với 5,76% ngày 18/11/2026");
    expect(moveText({ ...move, so_sanh: null, ngay_so_sanh: null, thay_doi: null, huong: null })).toBe("7,46% (17/12/2026), chưa đủ 20 phiên để so");
    expect(moveText({ ...move, gia_tri: null, ngay: null })).toBe("Chưa có số trong kho");
  });
  it("gives M2 against the last year end, and against the year before only on the same method", () => {
    const september: M2 = { thang: "2026-09-30", gia_tri: "21069378", cung_ky: null, tang_so_cung_ky: null, truoc: null, huong: null,
      ly_do_cung_ky: "Chưa so được", cuoi_nam: "2025-12-31", gia_tri_cuoi_nam: "19444000", tang_so_cuoi_nam: "8.36" };
    expect(m2Text(september)).toBe("Tháng 09/2026: 21.069.378 tỷ đồng, tăng 8,36% so với cuối năm 2025 (19.444.000 tỷ). Chưa so được.");
    expect(m2Text({ ...september, thang: "2026-11-30", gia_tri: "21210560", cung_ky: "18938000", tang_so_cung_ky: "12", truoc: "10", huong: "tang",
      ly_do_cung_ky: null, tang_so_cuoi_nam: "-0.5" })).toBe("Tháng 11/2026: 21.210.560 tỷ đồng, giảm 0,50% so với cuối năm 2025 (19.444.000 tỷ), "
      + "tăng 12,00% so với 18.938.000 tỷ cùng tháng năm trước (tháng trước 10,00%, ↑ tăng).");
    expect(m2Text({ ly_do: "Chưa có M2 trong kho" })).toBe("Chưa có M2 trong kho");
  });
  it("sets credit against M2 and says when they cannot be compared (MAI buổi 3)", () => {
    const credit: Credit = { thang: "2026-10-31", tang_so_cuoi_nam: "12", cung_thang_nam_truoc: "15.2", canh_bao: null, ly_do_so_sanh: null,
      so_sanh: { thang: "2026-09-30", tin_dung: "11", m2: "8", chenh: "3" } };
    expect(creditText(credit)).toBe("Tháng 10/2026: tăng 12,00% so với cuối năm trước (cùng tháng năm trước: tăng 15,20%). "
      + "Đến tháng 09/2026: tín dụng tăng 11,00%, M2 tăng 8,00%, chênh +3,00 điểm.");
    expect(creditText({ ...credit, cung_thang_nam_truoc: null, so_sanh: null, ly_do_so_sanh: "Chưa có tháng nào" }))
      .toBe("Tháng 10/2026: tăng 12,00% so với cuối năm trước. Chưa có tháng nào.");
  });
  it("gives cash in M2 against the month before and the year before", () => {
    const cash: Cash = { thang: "2026-09-30", ty_le: "9.4", thang_truoc: "2026-08-31", truoc: "9.9", thay_doi: "-0.5", huong: "giam", cung_ky: "10.5" };
    expect(cashText(cash)).toBe("Tháng 09/2026: 9,40% M2, ↓ giảm so với 9,90% tháng 08/2026; cùng tháng năm trước 10,50%.");
    expect(cashText({ ...cash, truoc: null, thang_truoc: null, huong: null, cung_ky: null })).toBe("Tháng 09/2026: 9,40% M2.");
  });
  it("sets M2 beside the Fisher reference, labelled only on a year-on-year figure", () => {
    const f: Fisher = { nam: 2026, gdp_chi_tieu: "10", cpi_chi_tieu: "4.5", nguon_gdp: "A", nguon_cpi: "B", muc_tham_chieu: "14.5", thang: "2026-09-30",
      so_thang: 9, tang_so_cuoi_nam: "8", tang_so_cung_ky: null, chenh: null, nhan: null, ly_do_nhan: "M2 9 tháng", nguong: "3", luu_y: "" };
    expect(fisherText(f)).toBe("M2 9 tháng đầu năm 2026 tăng 8,00% so với cuối năm trước.");
    expect(fisherText({ ...f, thang: "2026-10-31", so_thang: 10, tang_so_cung_ky: "17.5", chenh: "3" }))
      .toBe("M2 tháng 10/2026 tăng 17,50% so cùng kỳ, chênh +3,00 điểm so với mức tham chiếu.");
  });
  it("compares OMO injections over five sessions and says why net is missing", () => {
    const omo: Omo = { tu_ngay: "2026-12-14", den_ngay: "2026-12-18", bom_5_phien: "26626.96", bom_5_phien_truoc: "46591.63", huong: "giam",
      rong: null, dao_han: null, ly_do_rong: "Chưa tính được bơm ròng" };
    expect(omoText(omo)).toBe("Bơm 26.627 tỷ đồng trong 5 phiên 14/12–18/12/2026, ↓ giảm so với 46.592 tỷ 5 phiên trước. Chưa tính được bơm ròng.");
    expect(omoText({ ...omo, rong: "-150", dao_han: "200" })).toBe("Bơm 26.627 tỷ đồng trong 5 phiên 14/12–18/12/2026, ↓ giảm so với 46.592 tỷ 5 phiên trước. "
      + "Đáo hạn 200 tỷ, ròng −150 tỷ. Chưa tính được bơm ròng.");
  });
});
