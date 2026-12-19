import { describe, expect, it } from "vitest";
import { ocsEdgeNote, betaNearZeroNote, betaNegativeNote, fcfeLine, fcfeGrid, type Fcfe, ocsLine, ocsSensitivity, type Ocs, syntheticKdLine, type SyntheticKd, betaKindNote, betaR2Line, liquidityNote, betaWindowsLine, dcfGrid, dcfLine, kdBaseNote, kdPaidNote, spreadLine, waccLine, waccFloorNote, type BetaProfile, type BetaWindow, type Dcf, type Spread, type Wacc } from "./capm";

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
    expect(waccFloorNote({ ...base, kd_thuc_te: null, kd: "0.0445", kd_la_rf: true, vay_moi: true }))  // a first loan (16/12/2026)
      .toBe("Vay mới trong năm, chưa có lãi vay đủ 4 quý nên Kd lấy Rf 4,45%.");
  });
  it("drops the debt term without borrowing and gives the reason when a figure is missing", () => {
    expect(waccLine({ ...base, ty_le_no: "0", ty_le_von_chu: "1", kd: null, kd_thuc_te: null, wacc: "0.1095", ke: "0.1095", beta_khong_no: "0.8" }))
      .toBe("Chi phí vốn bình quân (WACC) quý 30/09/2026: 10,95% = Ke (không có nợ vay) · β không đòn bẩy 0,80");
    expect(waccLine({ ...base, wacc: null, reason: "Chưa có Ke (thiếu Rf, beta hoặc ERP)" }))
      .toBe("Chi phí vốn bình quân (WACC): chưa tính được (Chưa có Ke (thiếu Rf, beta hoặc ERP)).");
    expect(waccLine(null)).toBeNull();
  });
});


describe("WACC theo giá thị trường (CGBA buổi 5, 18/12/2026)", () => {
  const market: Wacc = { ...base, von_hoa: "3000000000000", ty_le_no: "0.25", ty_le_von_chu: "0.75", wacc: "0.1266", ty_le_no_so_sach: "0.5",
    wacc_so_sach: "0.1111" };
  it("names equity at market value and adds the book-value WACC beside it", () => {
    expect(waccLine(market)).toBe("Chi phí vốn bình quân (WACC) quý 30/09/2026: 12,66% = nợ vay 25,0% × Kd 10,00% × (1 − 20%) "
      + "+ vốn chủ theo giá thị trường 75,0% × Ke 14,21% · β không đòn bẩy 0,67 · theo vốn chủ sổ sách: 11,11%");
  });
  it("keeps the book-value WACC when the market cap is missing", () => {
    expect(waccLine({ ...market, wacc: null, von_hoa: null, ty_le_no: null, ty_le_von_chu: null,
      reason: "Chưa có vốn hóa VNDirect để tính tỷ trọng theo giá thị trường" }))
      .toBe("Chi phí vốn bình quân (WACC): chưa tính được (Chưa có vốn hóa VNDirect để tính tỷ trọng theo giá thị trường); theo vốn chủ sổ sách: 11,11%.");
  });
});


describe("Kd = Rf + bù rủi ro quốc gia + spread (CGBA buổi 5, 18/12/2026)", () => {
  const based: Wacc = { ...base, lai_suat_nen: "0.0564", ngay_lai_suat_nen: "2026-12-18", spread_ngam_dinh: "0.0436" };
  it("gives the base rate and the company's spread above it", () => {
    expect(kdBaseNote(based)).toBe("Lãi suất nền (tiền gửi VND 12 tháng, 18/12/2026) 5,64%; Kd thực tế 10,00% cao hơn nền 4,36 điểm "
      + "(spread của doanh nghiệp).");
  });
  it("says when the company borrows below the base rate", () => {
    expect(kdBaseNote({ ...based, kd_thuc_te: "0.04", spread_ngam_dinh: "-0.0164" }))
      .toBe("Lãi suất nền (tiền gửi VND 12 tháng, 18/12/2026) 5,64%; Kd thực tế 4,00% thấp hơn nền 1,64 điểm "
        + "(như Hòa Phát trong bài: vay ngắn hạn, vốn hóa lãi vay, vay ngoại tệ lãi thấp, hoán đổi lãi suất, hay vay rất ít; đọc thuyết minh vay).");
  });
  it("adds the short-term share of debt beside the spread (18/12/2026)", () => {
    expect(kdBaseNote({ ...based, kd_thuc_te: "0.04", spread_ngam_dinh: "-0.0164", ty_le_vay_ngan_han: "0.9812" }))
      .toBe("Lãi suất nền (tiền gửi VND 12 tháng, 18/12/2026) 5,64%; Kd thực tế 4,00% thấp hơn nền 1,64 điểm, nợ vay 98% ngắn hạn "
        + "(như Hòa Phát trong bài: vay ngắn hạn, vốn hóa lãi vay, vay ngoại tệ lãi thấp, hoán đổi lãi suất, hay vay rất ít; đọc thuyết minh vay).");
    expect(kdBaseNote({ ...based, ty_le_vay_ngan_han: "0.4" })).toBe("Lãi suất nền (tiền gửi VND 12 tháng, 18/12/2026) 5,64%; Kd thực tế 10,00% "
      + "cao hơn nền 4,36 điểm, nợ vay 40% ngắn hạn (spread của doanh nghiệp).");
  });
  it("gives the base rate alone without an actual cost, and nothing without the spread", () => {
    expect(kdBaseNote({ ...based, kd_thuc_te: null, spread_ngam_dinh: null })).toBe("Lãi suất nền (tiền gửi VND 12 tháng, 18/12/2026) 5,64%.");
    expect(kdBaseNote(base)).toBeNull();
  });
});


describe("Kd theo tiền lãi đã trả (18/12/2026)", () => {
  it("says when interest paid in cash stood in for a lower interest expense", () => {
    expect(kdPaidNote({ ...base, kd_chi_phi: "0.1", kd_tien_tra: "0.15", kd_thuc_te: "0.15", kd_theo_tien_tra: true }))
      .toBe("Kd lấy theo tiền lãi đã trả 15,00%, cao hơn chi phí lãi vay 10,00%: phần chênh thường là lãi vay vốn hóa vào tài sản.");
    expect(kdPaidNote({ ...base, kd_chi_phi: "0.1", kd_tien_tra: "0.05", kd_theo_tien_tra: false })).toBeNull();
    expect(kdPaidNote(base)).toBeNull();
  });
});


describe("ROIC so với WACC (CGBA bài 3.2, 16/12/2026)", () => {
  const spread: Spread = { quy: "2026-Q3", roic: "0.0634", wacc: "0.0861", chenh_lech: "-0.0227", huy_gia_tri: true,
    cau: "ROIC thấp hơn WACC: mỗi đồng vốn đầu tư thêm làm giảm giá trị doanh nghiệp.", ly_do: null, luu_y: "…" };
  it("compares the two with the gap and the lesson's sentence", () => {
    expect(spreadLine(spread)).toBe("ROIC 4 quý 6,34% so với WACC 8,61%: chênh −2,27%.");
  });
  it("gives the reason when the two cannot be compared", () => {
    expect(spreadLine({ ...spread, huy_gia_tri: null, roic: null, chenh_lech: null, cau: null, ly_do: "Chưa có ROIC 4 quý (VNDirect)" }))
      .toBe("ROIC so với WACC: chưa so được (Chưa có ROIC 4 quý (VNDirect)).");
    expect(spreadLine(undefined)).toBeNull();
  });
});


describe("DCF ngược (CGBA bài 4.1.2, 16/12/2026)", () => {
  const cell = (wacc: string, tang_truong: string, lan_von_hoa: string | null) => ({ wacc, tang_truong, lan_von_hoa });
  const dcf: Dcf = { nam: ["2023", "2024", "2025"], fcff_binh_quan: "100000000000", ev_thi_truong: "2000000000000", no_rong: "200000000000",
    tang_truong_ngam_dinh: "0.0476", tang_truong_goc: "0.05", reason: null, luu_y: "…", nam_lo: [],
    do_nhay: [cell("0.09", "0.04", "1.0444"), cell("0.09", "0.05", "1.3472"), cell("0.09", "0.06", "1.8519"),
      cell("0.1", "0.04", "0.8519"), cell("0.1", "0.05", "1.0556"), cell("0.1", "0.06", "1.3611"),
      cell("0.11", "0.04", "0.7143"), cell("0.11", "0.05", "0.8611"), cell("0.11", "0.06", null)] };
  it("states the growth today's price implies, on the three-year FCFF and the market EV", () => {
    expect(dcfLine(dcf)).toBe("DCF ngược: giá hôm nay ngầm định FCFF tăng đều 4,76%/năm mãi mãi (FCFF bình quân 2023–2025: 100 tỷ; EV theo giá: 2.000 tỷ).");
  });
  it("names the loss years whose FCFF took a zero tax rate (16/12/2026)", () => {
    expect(dcfLine({ ...dcf, nam_lo: ["2024"] })).toBe("DCF ngược: giá hôm nay ngầm định FCFF tăng đều 4,76%/năm mãi mãi (FCFF bình quân "
      + "2023–2025: 100 tỷ, năm lỗ 2024 tính thuế suất 0%; EV theo giá: 2.000 tỷ).");
  });
  it("names the years added up from four quarters (16/12/2026)", () => {
    expect(dcfLine({ ...dcf, nam_cong_quy: ["2023"], nam_lo: ["2024"] })).toBe("DCF ngược: giá hôm nay ngầm định FCFF tăng đều 4,76%/năm mãi mãi "
      + "(FCFF bình quân 2023–2025: 100 tỷ, năm lỗ 2024 tính thuế suất 0%, năm 2023 cộng 4 quý vì báo cáo năm thiếu dòng; EV theo giá: 2.000 tỷ).");
  });
  it("lays the sensitivity out with WACC down the side and growth across", () => {
    expect(dcfGrid(dcf)).toEqual({ growths: ["4,0%", "5,0%", "6,0%"], rows: [
      { wacc: "9,0%", cells: ["1,04", "1,35", "1,85"] }, { wacc: "10,0%", cells: ["0,85", "1,06", "1,36"] },
      { wacc: "11,0%", cells: ["0,71", "0,86", "—"] }] });
  });
  it("gives the reason when DCF does not apply", () => {
    expect(dcfLine({ ...dcf, reason: "FCFF bình quân 3 năm không dương: DCF không áp dụng", tang_truong_ngam_dinh: null }))
      .toBe("DCF ngược: chưa tính được (FCFF bình quân 3 năm không dương: DCF không áp dụng).");
    expect(dcfGrid({ ...dcf, do_nhay: [] })).toBeNull();
  });
});

describe("Beta theo nhiều khung (CGBA buổi 6, 19/12/2026)", () => {
  const row = (phien: number, beta: string | null, r2: string | null, ly_do: string | null = null): BetaWindow =>
    ({ phien, beta, r2, rieng: r2 === null ? null : String(1 - Number(r2)), so_phien: phien, ly_do });
  const profile: BetaProfile = { khung: [row(100, "1.1934", "0.30"), row(250, "1.1100", "0.2200"), row(500, "1.2100", "0.25")],
    vn30: row(250, "1.1900", "0.4"), den_ngay: "2026-12-18", luu_y: "β = …" };
  it("lists the beta of each window and against VN30 with the last session", () => {
    expect(betaWindowsLine(profile)).toBe("Beta theo khung (đến 18/12/2026): 100 phiên 1,19 · 250 phiên 1,11 · 500 phiên 1,21 · so với VN30 (250 phiên) 1,19.");
  });
  it("splits the 250-session moves into market and company shares", () => {
    expect(betaR2Line(profile)).toBe("R² 250 phiên 22,0%: thị trường giải thích 22,0% biến động ngày của mã; 78,0% là rủi ro riêng của công ty (đa dạng hóa giảm được).");
  });
  it("gives the reason of a window it cannot compute", () => {
    const short = { ...profile, khung: [row(100, "1", "1"), row(250, null, null, "Chưa đủ 250 phiên chung với VN-Index (có 180)"),
      row(500, null, null, "Chưa đủ 500 phiên chung với VN-Index (có 180)")], vn30: row(250, null, null, "Chưa có chuỗi giá VN30") };
    expect(betaWindowsLine(short)).toBe("Beta theo khung (đến 18/12/2026): 100 phiên 1,00 · 250 phiên chưa tính được (Chưa đủ 250 phiên chung với VN-Index (có 180)) "
      + "· 500 phiên chưa tính được (Chưa đủ 500 phiên chung với VN-Index (có 180)) · so với VN30 chưa tính được (Chưa có chuỗi giá VN30).");
    expect(betaR2Line(short)).toBe("R² 250 phiên: chưa tính được (Chưa đủ 250 phiên chung với VN-Index (có 180)).");
    expect(betaWindowsLine(null)).toBeNull();
    expect(betaR2Line(undefined)).toBeNull();
  });
});

describe("Điều kiện thanh khoản của beta (CGBA buổi 6, 19/12/2026)", () => {
  it("marks the beta unreliable below the floor and says Ke keeps it", () => {
    expect(liquidityNote({ khop_binh_quan: 85000, so_phien: 20, nguong: 100000, kem_tin_cay: true, ly_do: null }))
      .toBe("Beta kém tin cậy: khớp bình quân 20 phiên 85.000 cp, dưới 100.000 cp/phiên nên giá ít phản ánh biến động thị trường; Ke vẫn dùng beta của mã.");
  });
  it("stays silent above the floor or without volume", () => {
    expect(liquidityNote({ khop_binh_quan: 250000, so_phien: 20, nguong: 100000, kem_tin_cay: false, ly_do: null })).toBeNull();
    expect(liquidityNote({ khop_binh_quan: null, so_phien: 0, nguong: 100000, kem_tin_cay: null, ly_do: "Chưa có khối lượng khớp của mã" })).toBeNull();
    expect(liquidityNote(undefined)).toBeNull();
  });
});

describe("Phòng thủ hay tấn công (CGBA buổi 6, 19/12/2026)", () => {
  const w = (beta: string | null): BetaProfile => ({ khung: [{ phien: 250, beta, r2: null, rieng: null, so_phien: 250, ly_do: beta ? null : "thiếu" }],
    vn30: { phien: 250, beta: null, r2: null, rieng: null, so_phien: 0, ly_do: "x" }, den_ngay: null, luu_y: "" });
  it("labels the 250-session beta against 1", () => {
    expect(betaKindNote(w("0.8329"))).toBe("β 250 phiên 0,83 < 1: cổ phiếu phòng thủ, thường biến động ít hơn thị trường.");
    expect(betaKindNote(w("1.2100"))).toBe("β 250 phiên 1,21 > 1: cổ phiếu tấn công, thường biến động mạnh hơn thị trường.");
    expect(betaKindNote(w("1.0000"))).toBe("β 250 phiên 1,00: biến động như thị trường.");
    expect(betaKindNote(w(null))).toBeNull();
  });
});

describe("Kd tổng hợp (CGBA buổi 6 phần 2, 19/12/2026)", () => {
  const k: SyntheticKd = { quy: "2026-Q3", ebit_4_quy: "1400000000000", lai_vay_4_quy: "200000000000", he_so: "7.00", hang: "Aa2/AA",
    spread_doanh_nghiep: "0.0055", spread_quoc_gia: "0.0256", rf: "0.0445", kd: "0.0756", kd_thuc_te: "0.0610", chenh_lech: "-0.0146",
    ngay_bang: "January 2026", ly_do: null, luu_y: "…" };
  it("writes the rating, the synthetic Kd and how far the actual one sits from it", () => {
    expect(syntheticKdLine(k)).toBe("Kd tổng hợp 7,56% = Rf 4,45% + spread quốc gia 2,56% + spread hạng Aa2/AA 0,55% "
      + "(EBIT 4 quý đến 30/09/2026 gấp 7,00 lần lãi vay; bảng Damodaran January 2026); Kd thực tế 6,10%, thấp hơn 1,46 điểm.");
    expect(syntheticKdLine({ ...k, kd_thuc_te: "0.09", chenh_lech: "0.0144" })).toContain("Kd thực tế 9,00%, cao hơn 1,44 điểm.");
    expect(syntheticKdLine({ ...k, kd_thuc_te: null, chenh_lech: null })).toContain("bảng Damodaran January 2026).");
  });
  it("gives the reason when it cannot rate, and nothing without a view", () => {
    expect(syntheticKdLine({ ...k, kd: null, ly_do: "Không có chi phí lãi vay 4 quý gần nhất: không xếp hạng theo khả năng trả lãi" }))
      .toBe("Kd tổng hợp: chưa tính được (Không có chi phí lãi vay 4 quý gần nhất: không xếp hạng theo khả năng trả lãi).");
    expect(syntheticKdLine(undefined)).toBeNull();
  });
});

describe("Cấu trúc vốn tối ưu (CGBA buổi 6 phần 2, 19/12/2026)", () => {
  const lvl = (w: string, wacc: string, hang: string | null = "Aaa/AAA") => ({ ty_le_no: w, beta: "1", ke: "0.12", he_so: null, hang, kd: null, thue: "0.2", wacc });
  const o: Ocs = { quy: "2026-Q3", ebit_4_quy: "1", no_vay: "1", von_hoa: "1", ngay_bang: "January 2026", moc_kd: { cach: "kd_thuc_te", phan_bu: "0.0064", hang_thuc_te: "A2/A" },
    phang: false, beta_khong_no: "0.7", ty_le_no_hien_tai: "0.3874", wacc_hien_tai: "0.0846", hang_hien_tai: "A2/A", ty_le_no_toi_uu: "0.70",
    wacc_toi_thieu: "0.0800", chenh_wacc: "0.0046", nhanh: "trai", duong: [lvl("0.00", "0.0900"), lvl("0.70", "0.0800")],
    do_nhay: [{ gia: "-0.20", ty_le_no_hien_tai: "0.44", ty_le_no_toi_uu: "0.60", wacc_toi_thieu: "0.08", nhanh: "trai" },
      { gia: "0.00", ty_le_no_hien_tai: "0.3874", ty_le_no_toi_uu: "0.70", wacc_toi_thieu: "0.08", nhanh: "trai" },
      { gia: "0.20", ty_le_no_hien_tai: "0.34", ty_le_no_toi_uu: "0.70", wacc_toi_thieu: "0.08", nhanh: "trai" }], ly_do: null, luu_y: "…" };
  it("says where today's debt ratio sits against the lowest WACC", () => {
    expect(ocsLine(o)).toBe("Cấu trúc vốn tối ưu: nợ vay 38,7% giá trị (nợ + vốn hóa), WACC mô hình 8,46%; thấp nhất 8,00% ở mức nợ 70% "
      + "→ nhánh trái: mô hình cho rằng còn dư địa vay (WACC cao hơn mức thấp nhất 0,46 điểm).");
    expect(ocsLine({ ...o, nhanh: "phai" })).toContain("→ nhánh phải: mô hình cho rằng nợ đang nhiều hơn mức tối ưu");
    expect(ocsLine({ ...o, nhanh: "gan_toi_uu", chenh_wacc: "0.0002", phang: true })).toContain("→ gần mức tối ưu (WACC cao hơn mức thấp nhất 0,02 điểm). Đường gần phẳng: chênh lệch nhỏ, không đủ kết luận.");
    expect(ocsLine({ ...o, ly_do: "Chưa có ERP", duong: [] })).toBe("Cấu trúc vốn tối ưu: chưa tính được (Chưa có ERP).");
    expect(ocsLine(undefined)).toBeNull();
  });
  it("lists the optimum at today's price and ±20%", () => {
    expect(ocsSensitivity(o)).toBe("Khi giá −20%: nợ hiện tại 44,0%, tối ưu 60%; giá hôm nay: 38,7%, tối ưu 70%; giá +20%: 34,0%, tối ưu 70%.");
  });
});

describe("DCF ngược theo FCFE (CGBA buổi 6 phần 2, 19/12/2026)", () => {
  const B = (n: number) => `${n}000000000`;
  const f: Fcfe = { nam: ["2023", "2024", "2025"], nam_cong_quy: [], fcfe_binh_quan: B(100), ke: "0.12", von_chu_thi_truong: B(1500),
    tang_truong_ngam_dinh: "0.05", tang_truong_goc: "0.05", reason: null, luu_y: "Chỉ để tham khảo.",
    theo_nam: [{ nam: "2023", cfo: B(100), capex: "-" + B(20), vay_rong: B(10), fcfe: B(90) }],
    do_nhay: [{ ke: "0.11", tang_truong: "0.04", lan_von_hoa: "1.2" }, { ke: "0.11", tang_truong: "0.05", lan_von_hoa: "1.3" },
      { ke: "0.12", tang_truong: "0.04", lan_von_hoa: "0.9" }, { ke: "0.12", tang_truong: "0.05", lan_von_hoa: "1" }] };
  it("says the growth the price implies at Ke, with each year's FCFE", () => {
    expect(fcfeLine(f)).toBe("DCF ngược theo FCFE: giá hôm nay ngầm định FCFE tăng đều 5,00%/năm mãi mãi với Ke 12,00% "
      + "(FCFE bình quân 2023–2025: 100 tỷ; vốn chủ theo giá: 1.500 tỷ). FCFE từng năm: 2023 90 tỷ (CFO 100 tỷ, capex −20 tỷ, vay ròng 10 tỷ).");
    expect(fcfeGrid(f)).toEqual({ growths: ["4,0%", "5,0%"], rows: [{ ke: "11,0%", cells: ["1,20", "1,30"] }, { ke: "12,0%", cells: ["0,90", "1,00"] }] });
  });
  it("gives the reason when it does not apply", () => {
    expect(fcfeLine({ ...f, reason: "FCFE bình quân 3 năm không dương: DCF theo FCFE không áp dụng", tang_truong_ngam_dinh: null }))
      .toBe("DCF ngược theo FCFE: chưa tính được (FCFE bình quân 3 năm không dương: DCF theo FCFE không áp dụng). "
        + "FCFE từng năm: 2023 90 tỷ (CFO 100 tỷ, capex −20 tỷ, vay ròng 10 tỷ).");
    expect(fcfeLine({ ...f, reason: "Chưa có Ke", theo_nam: [] })).toBe("DCF ngược theo FCFE: chưa tính được (Chưa có Ke).");
    expect(fcfeLine(undefined)).toBeNull();
    expect(fcfeGrid({ ...f, do_nhay: [] })).toBeNull();
  });
});

describe("Beta âm và DLOM (CGBA buổi 6 phần 2, 19/12/2026)", () => {
  it("adds Ke + 1 point for illiquidity beside an unreliable beta, Ke unchanged", () => {
    expect(liquidityNote({ khop_binh_quan: 85000, so_phien: 20, nguong: 100000, kem_tin_cay: true, ly_do: null, dlom: "0.01", ke_dlom: "0.1358" }))
      .toBe("Beta kém tin cậy: khớp bình quân 20 phiên 85.000 cp, dưới 100.000 cp/phiên nên giá ít phản ánh biến động thị trường; Ke vẫn dùng beta của mã. "
        + "Tham khảo: Ke cộng chiết khấu thiếu thanh khoản (DLOM) 1 điểm % là 13,58%.");
  });
  it("warns on a negative beta", () => {
    const p: BetaProfile = { khung: [], vn30: { phien: 250, beta: null, r2: null, rieng: null, so_phien: 0, ly_do: "x" }, den_ngay: null, luu_y: "",
      beta_am: ["100 phiên VN-Index"], canh_bao: "Beta âm ở khung 100 phiên VN-Index: kiểm tra dữ liệu (giá đã điều chỉnh, phiên thiếu) trước khi dùng" };
    expect(betaNegativeNote(p)).toBe("Beta âm ở khung 100 phiên VN-Index: kiểm tra dữ liệu (giá đã điều chỉnh, phiên thiếu) trước khi dùng.");
    expect(betaNegativeNote({ ...p, beta_am: [], canh_bao: null })).toBeNull();
    expect(betaNegativeNote(undefined)).toBeNull();
  });
  it("reads a negative beta inside the noise as near zero", () => {
    const p: BetaProfile = { khung: [], vn30: { phien: 250, beta: null, r2: null, rieng: null, so_phien: 0, ly_do: "x" }, den_ngay: null, luu_y: "",
      beta_am: [], canh_bao: null, gan_0: ["100 phiên VN-Index"],
      ghi_chu: "Beta ở khung 100 phiên VN-Index âm nhưng không khác 0 có ý nghĩa thống kê (|t| < 2): mã gần như không đi theo thị trường trong khung này" };
    expect(betaNearZeroNote(p)).toBe("Beta ở khung 100 phiên VN-Index âm nhưng không khác 0 có ý nghĩa thống kê (|t| < 2): mã gần như không đi theo thị trường trong khung này.");
    expect(betaNearZeroNote({ ...p, ghi_chu: null })).toBeNull();
  });
});

describe("Tối ưu ở biên 90% (19/12/2026)", () => {
  it("says the 90% edge is the model's limit, not room to borrow", () => {
    const text = "Đường WACC còn đi xuống tới mức nợ 90%, biên của mô hình: … không phải dư địa vay thật";
    expect(ocsEdgeNote({ bien: true, giai_thich_bien: text } as Ocs)).toBe(text + ".");
    expect(ocsEdgeNote({ bien: false, giai_thich_bien: null } as Ocs)).toBeNull();
    expect(ocsEdgeNote(undefined)).toBeNull();
  });
});
