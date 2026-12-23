import { describe, expect, it } from "vitest";
import { bcgCashText, bcgLine, capitalLine, cashCycle, cell, checkedLine, checkLines, fiscalPart, dupontTree, epsNote, fixedNotes, historyCards, lastN, marketShareLine, outsideSalesNote, periodLabel, positioningLine, sectorBetaLine, sectorColumn, type SectorBeta, sectorNote, showsSector, withRatios } from "./financial-tables";

it("money is shown in tỷ đồng, growth with its sign, margins and returns as percentages, multiples with an x", () => {
  expect(cell("62214200000000", "money", "revenue")).toBe("62.214");
  expect(cell("-50291700000000", "money", "cogs")).toBe("-50.292");
  expect(cell("0.7088", "pct", "revenue_yoy")).toBe("+70,9%");
  expect(cell("-0.0920", "pct", "revenue_yoy")).toBe("-9,2%");
  expect(cell("0.1916", "pct", "gross_margin")).toBe("19,2%");
  expect(cell("13.14", "x", "pe")).toBe("13,1x");
  expect(cell(null, "money", "ebitda")).toBe("—");
  expect(cell("-400000000", "money", "associates")).toBe("0");  // under half a tỷ: rounds to 0, never "-0"
});

it("periods read as the screenshots do and the last n are kept", () => {
  expect(periodLabel("2026-Q3")).toBe("Q3/26");
  expect(periodLabel("2025")).toBe("2025");
  expect(lastN(["a", "b", "c"], 2)).toEqual([1, 2]);
  expect(lastN(["a", "b", "c"], 0)).toEqual([0, 1, 2]);
});

it("cross-checks are gathered into one line per period, newest first", () => {
  const checks = [
    { period: "2019", check: "capex", label: "Capex: tổng 4 quý ≠ cả năm", a: "-21622000000000", b: "-20825000000000" },
    { period: "2019", check: "cfo", label: "Lưu chuyển tiền từ HĐKD: tổng 4 quý ≠ cả năm", a: "8354000000000", b: "7715000000000" },
    { period: "2025-Q2", check: "vnstock_npat", label: "LNST công ty mẹ: VNDirect ≠ Vnstock", a: "4256000000000", b: "4300000000000" },
  ];
  expect(checkLines(checks)).toEqual([
    "Q2/25 · LNST công ty mẹ: VNDirect ≠ Vnstock (4.256 so với 4.300 tỷ)",
    "2019 · Capex: tổng 4 quý ≠ cả năm (-21.622 so với -20.825 tỷ); Lưu chuyển tiền từ HĐKD: tổng 4 quý ≠ cả năm (8.354 so với 7.715 tỷ)",
  ]);
});

it("book value per share is shown in whole đồng", () => {
  expect(cell("13940", "vnd", "bvps")).toBe("13.940 đ");
  expect(cell(null, "vnd", "bvps")).toBe("—");
  expect(cell("0.0170", "pct", "GROUP2_RATIO")).toBe("1,70%");  // the owner's group-2 share to two places, as NPL beside it
  expect(cell("0.3300", "pct", "CASA")).toBe("33,0%");
  expect(cell("0.1461", "pct", "CAR")).toBe("14,61%");  // year-end CAR to two places, as the banks report it
});

it("a financial company's quarters take its sector ratios first, over the quarters of both, gaps kept", async () => {
  const { withRatios } = await import("./financial-tables");
  const part = { periods: ["2026-Q2", "2026-Q3"], rows: [{ key: null, label: "Quy mô và định giá", kind: "group" as const, indent: 0, values: [] },
    { key: "pb", label: "P/B", kind: "x" as const, indent: 0, values: ["1.30", "1.26"] }] };
  const ratios = { kind: "bank" as const, quarters: [{ date: "2026-03-31", label: "Q1/2026" }, { date: "2026-09-30", label: "Q3/2026" }],
    metrics: [{ code: "BAD_LOANS_RATIO_AQ", label: "Tỷ lệ nợ xấu (NPL)", format: "pct2" as const, values: ["0.0142", "0.0166"] },
      { code: "LOANS_TO_EQUITY_AQ", label: "Cho vay / vốn chủ", format: "times" as const, values: [null, "0.97"] }] };
  const out = withRatios(part, ratios);
  expect(out.periods).toEqual(["2026-Q1", "2026-Q2", "2026-Q3"]);
  expect(out.rows.map((r) => [r.key, r.kind, r.values])).toEqual([
    [null, "group", []],
    ["BAD_LOANS_RATIO_AQ", "pct", ["0.0142", null, "0.0166"]],
    ["LOANS_TO_EQUITY_AQ", "x", [null, null, "0.97"]],
    [null, "group", []],
    ["pb", "x", [null, "1.30", "1.26"]],
  ]);
  expect(out.rows[0].label).toBe("Chỉ số ngân hàng");
});

it("ratios VNDirect gives to two places keep them", () => {
  expect(cell("0.0166", "pct", "BAD_LOANS_RATIO_AQ")).toBe("1,66%");
  expect(cell("0.97", "x", "LOANS_TO_EQUITY_AQ")).toBe("0,97x");
  expect(cell("0.2120", "pct", "ROAE_TR_AVG4Q")).toBe("21,2%");
});

it("the fixed-asset group says when a ticker has not taken its lines yet and where a finance lease has no line of its own", () => {
  expect(fixedNotes({ fixed_assets_pending: true, finance_lease: [] })).toEqual(["Chưa đồng bộ dòng tài sản cố định, chi phí trả trước, lợi thế thương mại, nợ vay, vốn chủ sở hữu, thuế TNDN và trái phiếu chuyển đổi: các dòng này để trống đến lượt 20:00 lấy lại lịch sử của mã này."]);
  expect(fixedNotes({ fixed_assets_pending: false, finance_lease: ["2024", "2025-Q1"] })).toEqual(["Có TSCĐ thuê tài chính (không có dòng riêng) ở 2024, Q1/25."]);
  expect(fixedNotes({})).toEqual([]);
});

it("VNDirect's ratios of a general company read in days, times and percentages, as the first group of the quarters", () => {
  expect(cell("61.4", "days", "DSO_TR_AVG5Q")).toBe("61 ngày");
  expect(cell("-1", "days", "DSO_TR_AVG5Q")).toBe("-1 ngày");
  const part = withRatios({ periods: ["2026-Q2", "2026-Q3"], rows: [{ key: "revenue", label: "Doanh thu", kind: "money", indent: 0, values: ["1", "2"] }] },
    { kind: "general", quarters: [{ date: "2026-09-30", label: "Q3/2026" }],
      metrics: [{ code: "ROAE_TR_AVG4Q", label: "ROAE", format: "pct1", values: ["0.28"] }, { code: "DSO_TR_AVG5Q", label: "Số ngày phải thu", format: "days", values: ["61.4"] }] });
  expect(part.rows[0].label).toBe("Chỉ số tài chính (VNDirect)");
  expect(part.rows.map((r) => r.kind)).toEqual(["group", "pct", "days", "money"]);
  expect(part.rows[1].values).toEqual([null, "0.28"]);
});

it("profit mostly outside sales and an EPS far from profit are said in words, only past the owner's thresholds", () => {
  const flag = (q: string | null, qv: boolean | null, f: string | null, fv: boolean | null) => ({ nguong: "0.3",
    quy_gan_nhat: { ky: "2026-Q3", ty_le: q, vuot_nguong: qv }, bon_quy: { ky: ["2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3"], ty_le: f, vuot_nguong: fv } });
  expect(outsideSalesNote(flag("0.686", true, "0.5736", true))).toBe("Lợi nhuận ngoài bán hàng: doanh thu tài chính và lợi nhuận khác bằng 68,6% LNTT Q3/2026, "
    + "57,4% LNTT 4 quý đến Q3/2026 (ngưỡng 30%). Lãi tiền gửi đều đặn cũng nằm trong doanh thu tài chính, nên đây không hẳn là khoản một lần.");
  expect(outsideSalesNote(flag("0.25", false, "0.41", true))).toContain("bằng 41% LNTT 4 quý đến Q3/2026 (ngưỡng 30%)");
  expect(outsideSalesNote(flag("0.25", false, null, null))).toBeNull();
  expect(outsideSalesNote(null)).toBeNull();
  expect(epsNote([{ nam: "2017" }, { nam: "2024" }, { nam: "2025" }])).toBe("EPS lệch hẳn LNST công ty mẹ năm 2017, 2024, 2025 (hơn 3 lần so năm trước): "
    + "có thể là lỗi nguồn hoặc phát hành nhiều cổ phiếu; số giữ nguyên như VNDirect.");
  expect(epsNote([])).toBeNull();
});

it("the sector column carries the medians of VNDirect's rows for the ticker's own quarter, and nothing without a sector", () => {
  const col = sectorColumn({ name: "Bất động sản", quarter: "2026-09-30", peers: 58, medians: { ROAE_TR_AVG4Q: "0.0466", DSO_TR_AVG5Q: null }, counts: {} });
  expect(col).toEqual({ label: "Trung vị ngành Q3/26", values: { ROAE_TR_AVG4Q: "0.0466", DSO_TR_AVG5Q: null } });
  expect(sectorColumn(null)).toBeNull();
  expect(sectorColumn(undefined)).toBeNull();
});

it("P/E and P/B are set against the ticker's own 3- and 5-year medians, only where a median exists", () => {
  const cards = historyCards({ date: "2026-11-06", pe: { now: "10.98", median_3y: "37.02", median_5y: "28.23", lower_3y: "2/37" },
    pb: { now: "0.99", median_3y: "1.79", median_5y: null, lower_3y: "1/37" } });
  expect(cards).toEqual([
    { title: "P/E so với lịch sử (06/11/2026)", value: "11,0x · 3 năm 37,0x · 5 năm 28,2x", sub: "2/37 tháng trong 3 năm thấp hơn" },
    { title: "P/B so với lịch sử (06/11/2026)", value: "0,99x · 3 năm 1,79x · 5 năm —", sub: "1/37 tháng trong 3 năm thấp hơn" }]);
  expect(historyCards(null)).toEqual([]);
  expect(historyCards({ date: "2026-11-06", pe: null, pb: null })).toEqual([]);
});

it("the sector median column shows for general companies and banks only", () => {
  expect(showsSector("general")).toBe(true);
  expect(showsSector("bank")).toBe(true);
  expect(showsSector("securities")).toBe(true);  // against the other investment-services firms (27/11/2026)
  expect(showsSector("insurance")).toBe(true);  // against the other HOSE insurers, life and non-life together (27/11/2026)
  expect(showsSector(undefined)).toBe(false);
});

it("the median note names the peers and quarter, and for a bank why CASA and nhóm 2 have none", () => {
  const sector = { name: "Ngân hàng", quarter: "2026-09-30", peers: 21, medians: {}, counts: {} };
  const bank = sectorNote({ kind: "bank", sector })!;
  expect(bank).toContain("trung vị của 21 doanh nghiệp cùng ngành Ngân hàng (ICB cấp 2, HOSE) có số ở quý Q3/26");
  expect(bank).toContain("CASA và tỷ lệ nợ nhóm 2 không có trung vị");
  expect(sectorNote({ kind: "general", sector: { ...sector, name: "Bất động sản" } })).not.toContain("CASA");
  const broker = sectorNote({ kind: "securities", sector: { ...sector, name: "Dịch vụ đầu tư (chứng khoán)", peers: 20 } })!;
  expect(broker).toContain("trung vị của 20 doanh nghiệp cùng ngành Dịch vụ đầu tư (chứng khoán) (ICB cấp 4, HOSE)");
  expect(broker).not.toContain("CASA");
  const insurer = sectorNote({ kind: "insurance", sector: { ...sector, name: "Bảo hiểm", peers: 3 } })!;
  expect(insurer).toContain("trung vị của 3 doanh nghiệp cùng ngành Bảo hiểm (ICB cấp 2, HOSE)");
  expect(insurer).toContain("gồm cả bảo hiểm nhân thọ (BVH) và phi nhân thọ");
  const builder = sectorNote({ kind: "general", sector: { ...sector, name: "Xây dựng công trình", peers: 29, level: 4 } })!;
  expect(builder).toContain("trung vị của 29 doanh nghiệp cùng ngành Xây dựng công trình (ICB cấp 4, HOSE)");  // cấp 4 (28/11/2026)
  expect(sectorNote({ kind: "general", sector: { ...sector, name: "Viễn thông", level: 2 } })).toContain("(ICB cấp 2, HOSE)");
  expect(sectorNote({ kind: "general", sector: { ...sector, name: "Công nghiệp tổng hợp", level: 3 } })).toContain("Công nghiệp tổng hợp (ICB cấp 3, HOSE)");
  expect(sectorNote({ kind: "bank", sector: null })).toBeNull();
});

it("turns the sector's quarterly medians into the table's periods", async () => {
  const { sectorHistory } = await import("./financial-tables");
  const ratios = { kind: "bank" as const, quarters: [{ date: "2026-06-30", label: "Q2/2026" }, { date: "2026-09-30", label: "Q3/2026" }], metrics: [],
    sector: { name: "Ngân hàng", quarter: "2026-09-30", peers: 21, medians: {}, counts: {}, history: { BAD_LOANS_RATIO_AQ: [null, "0.0222"] } } };
  expect(sectorHistory(ratios)).toEqual({ BAD_LOANS_RATIO_AQ: { "2026-Q2": null, "2026-Q3": "0.0222" } });
  expect(sectorHistory({ ...ratios, sector: null })).toEqual({});
});

it("Phân rã ROE (DuPont): turnover and leverage to two places, the driver as its words", () => {
  expect(cell("0.97", "x", "asset_turnover")).toBe("0,97x");
  expect(cell("2.07", "x", "equity_multiplier")).toBe("2,07x");
  expect(cell("Biên ↑", "text", "dupont_driver")).toBe("Biên ↑");
  expect(cell(null, "text", "dupont_driver")).toBe("—");
});


it("positioningLine names Porter's group with the margin and turnover against the sector (CGBA buổi 2, 15/12/2026)", () => {
  expect(positioningLine({ nhom: "Gần chiến lược khác biệt hóa", ly_do: null, luu_y: "gợi ý", bien_gop_gia_tri: "0.45", bien_gop_trung_vi: "0.35",
    vong_quay_gia_tri: "0.5", vong_quay_trung_vi: "0.7" }))
    .toBe("Định vị chiến lược: Gần chiến lược khác biệt hóa — biên gộp 4 quý 45% (trung vị ngành 35%), vòng quay tổng tài sản 0,5 lần (trung vị 0,7).");
  expect(positioningLine({ nhom: null, ly_do: "Thiếu vòng quay tổng tài sản của mã hoặc trung vị ngành quý này", luu_y: "" }))
    .toBe("Định vị chiến lược: chưa xếp được (Thiếu vòng quay tổng tài sản của mã hoặc trung vị ngành quý này).");
  expect(positioningLine(null)).toBeNull();
});

it("marketShareLine gives the share, its PIMS zone and the years before (CGBA buổi 3, 15/12/2026)", () => {
  const base = { luu_y: "", so_doanh_nghiep: 5, ly_do: null };
  expect(marketShareLine({ ...base, quy: "2026-06-30", ty_le: "0.3195", vung: "Vùng nguy hiểm (20–35%)", thieu_quy_moi: { quy: "2026-09-30", ma: ["PPA"] },
    mot_nam_truoc: { quy: "2025-06-30", ty_le: "0.28", vung: "x", ly_do: null }, hai_nam_truoc: { quy: "2024-06-30", ty_le: null, vung: null, ly_do: "thiếu" } }))
    .toBe("Thị phần trong ngành Q2/2026: 32% trong 5 mã — Vùng nguy hiểm (20–35%) (một năm trước 28%, hai năm trước chưa có). "
      + "Q3/2026 chưa tính vì thiếu doanh thu của PPA.");
  expect(marketShareLine({ ...base, quy: null, ty_le: null, vung: null, thieu_quy_moi: null, ly_do: "KKK chưa có doanh thu 4 quý" }))
    .toBe("Thị phần trong ngành: chưa tính được (KKK chưa có doanh thu 4 quý).");
  expect(marketShareLine(undefined)).toBeNull();
});

it("bcgLine gives the BCG cell, both axes and the lesson's strategy (CGBA buổi 4, 15/12/2026)", () => {
  const base = { quy: "2026-09-30", luu_y: "", doi_thu_lon_nhat: "PPB" };
  expect(bcgLine({ ...base, o: "Ngôi sao", chien_luoc: "Máy hút tiền: …", thi_phan_tuong_doi: "1.5", tang_truong_nganh: "0.2512", ly_do: null }))
    .toBe("Ma trận BCG Q3/2026: Ngôi sao — thị phần tương đối 1,5 lần PPB (mã lớn nhất còn lại), doanh thu ngành +25,1% so cùng kỳ. Máy hút tiền: …");
  expect(bcgLine({ ...base, o: "Con chó", chien_luoc: "x", thi_phan_tuong_doi: "0.6667", tang_truong_nganh: "-0.031", ly_do: null }))
    .toContain("thị phần tương đối 0,67 lần PPB (mã lớn nhất còn lại), doanh thu ngành −3,1% so cùng kỳ");
  expect(bcgLine({ ...base, o: null, chien_luoc: null, thi_phan_tuong_doi: "1.5", tang_truong_nganh: null, ly_do: "Thiếu doanh thu 4 quý cùng kỳ năm trước" }))
    .toBe("Ma trận BCG: chưa xếp được (Thiếu doanh thu 4 quý cùng kỳ năm trước).");
  expect(bcgLine(null)).toBeNull();
  expect(bcgLine(undefined)).toBeNull();
});

it("bcgCashText says whether the four quarters' cash flows fit the BCG cell (CGBA buổi 4, 15/12/2026)", () => {
  const base = { tu_quy: "2025-Q4", den_quy: "2026-Q3", khop: false, canh_bao: true, ly_do: null };
  expect(bcgCashText({ ...base, cau: "Ngôi sao mà không đầu tư mở rộng: …" })).toBe("Dòng tiền 2025-Q4 đến 2026-Q3: Ngôi sao mà không đầu tư mở rộng: …");
  expect(bcgCashText({ ...base, cau: null, khop: null, canh_bao: false, ly_do: "Thiếu báo cáo tài chính quý 2025-Q4" }))
    .toBe("Dòng tiền: chưa xét được (Thiếu báo cáo tài chính quý 2025-Q4).");
  expect(bcgCashText(null)).toBeNull();
  expect(bcgCashText(undefined)).toBeNull();
});

it("capitalLine gives the debt ratio against the sector median, the group and the lesson's advice (CGBA buổi 4, 15/12/2026)", () => {
  const base = { quy: "2026-09-30", so_doanh_nghiep: 12, luu_y: "", canh_bao: true, ly_do: null };
  expect(capitalLine({ ...base, ty_le_no: "0.5123", trung_vi_nganh: "0.3", nhom: "Vay quá mức, có nguy cơ phá sản", cau: "Khả năng trả lãi …" }))
    .toBe("Cấu trúc vốn Q3/2026: tỷ lệ nợ 51,2% (trung vị ngành 30%, 12 mã) — Vay quá mức, có nguy cơ phá sản.");
  expect(capitalLine({ ...base, ty_le_no: "0.5", trung_vi_nganh: null, so_doanh_nghiep: 1, nhom: null, cau: null, canh_bao: false,
    ly_do: "Dưới 3 doanh nghiệp cùng ngành có vay ÷ vốn chủ quý này" }))
    .toBe("Cấu trúc vốn: chưa xếp được (Dưới 3 doanh nghiệp cùng ngành có vay ÷ vốn chủ quý này).");
  expect(capitalLine(null)).toBeNull();
});


describe("Beta theo ngành (CGBA bài 3.2, 16/12/2026)", () => {
  const beta: SectorBeta = { quy: "2026-09-30", beta_khong_no_nganh: "0.8648", so_doanh_nghiep: 12, de: "1", beta_theo_nganh: "1.5566",
    beta_rieng: "0.9", ngay_beta: "2026-12-15", ly_do: null, luu_y: "…" };
  it("gives the sector's unlevered beta relevered on the ticker's debt-to-equity, next to its own beta", () => {
    expect(sectorBetaLine(beta)).toBe("Beta theo ngành: 1,56 (β không đòn bẩy ngành 0,86 bình quân theo vốn hóa của 12 mã, tái đòn bẩy với "
      + "vay ÷ vốn chủ 1,00); beta riêng của mã 0,90 (VNDirect, 15/12/2026).");
  });
  it("keeps the sector figure when the ticker cannot be relevered, and gives the reason", () => {
    expect(sectorBetaLine({ ...beta, beta_theo_nganh: null, de: null, ly_do: "KKK chưa có vay ÷ vốn chủ" }))
      .toBe("Beta theo ngành: chưa tính được (KKK chưa có vay ÷ vốn chủ); β không đòn bẩy ngành 0,86 (12 mã).");
    expect(sectorBetaLine({ ...beta, beta_khong_no_nganh: null, beta_theo_nganh: null, ly_do: "Dưới 3 doanh nghiệp" }))
      .toBe("Beta theo ngành: chưa tính được (Dưới 3 doanh nghiệp).");
    expect(sectorBetaLine(null)).toBeNull();
  });
});

it("a ratio past the owner's safety threshold is marked, a negative debt over EBITDA too (quy ước chuẩn, 22/12/2026)", async () => {
  const { breaches, withRatios } = await import("./financial-tables");
  const min = { side: "min" as const, value: "1", text: "thanh toán hiện thời từ 1 lần" };
  const max = { side: "max" as const, value: "4", text: "nợ vay ÷ EBITDA 4 quý từ 4 lần trở xuống (EBITDA âm là vượt)" };
  expect([breaches("0.99", min, "CURRENT_RATIO_AQ"), breaches("1", min, "CURRENT_RATIO_AQ"), breaches(null, min, "CURRENT_RATIO_AQ")]).toEqual([true, false, false]);
  expect([breaches("4.1", max, "DEBT_EBITDA"), breaches("4", max, "DEBT_EBITDA"), breaches("-3", max, "DEBT_EBITDA")]).toEqual([true, false, true]);
  expect(breaches("0.5", undefined, "ROAE_TR_AVG4Q")).toBe(false);
  const out = withRatios({ periods: ["2026-Q3"], rows: [] }, { kind: "general", quarters: [{ date: "2026-09-30", label: "Q3/2026" }],
    metrics: [{ code: "CURRENT_RATIO_AQ", label: "Thanh toán hiện thời", format: "times", values: ["0.9"], benchmark: min }] });
  expect(out.rows[1].benchmark).toEqual(min);
});

it("a general company's ratios come under the lesson's groups, each a heading of its own (5 nhóm chỉ số, 22/12/2026)", async () => {
  const { withRatios } = await import("./financial-tables");
  const out = withRatios({ periods: ["2026-Q3"], rows: [] }, { kind: "general", quarters: [{ date: "2026-09-30", label: "Q3/2026" }],
    metrics: [{ code: "CURRENT_RATIO_AQ", label: "Thanh toán hiện thời", format: "times", values: ["1.2"], group: "Khả năng thanh toán" },
      { code: "APP_QUICK_RATIO", label: "Thanh toán nhanh", format: "times", values: ["0.8"], group: "Khả năng thanh toán" },
      { code: "ROAE_TR_AVG4Q", label: "ROAE", format: "pct1", values: ["0.1"], group: "Sinh lợi" }] });
  expect(out.rows.map((r) => r.kind === "group" ? r.label : r.key)).toEqual([
    "Chỉ số tài chính (VNDirect) · Khả năng thanh toán", "CURRENT_RATIO_AQ", "APP_QUICK_RATIO", "Chỉ số tài chính (VNDirect) · Sinh lợi", "ROAE_TR_AVG4Q"]);
});

it("dupontLine says which factor makes the ROE gap to the sector, or why none (DuPont so với ngành, 22/12/2026)", async () => {
  const { dupontLine } = await import("./financial-tables");
  const base = { quy: "2026-09-30", roe: "0.25", roe_trung_vi: "0.1", so_doanh_nghiep: 12, nhan_to: [], canh_bao: true, nhan: "ROE nhờ đòn bẩy: …", luu_y: "", ly_do: null };
  expect(dupontLine({ ...base, chu_yeu: "đòn bẩy", cau: "ROE 4 quý 25% cao hơn trung vị ngành 10% chủ yếu nhờ đòn bẩy (5 lần, ngành 2 lần)." }))
    .toBe("DuPont so với ngành Q3/2026 (12 mã): ROE 4 quý 25% cao hơn trung vị ngành 10% chủ yếu nhờ đòn bẩy (5 lần, ngành 2 lần).");
  expect(dupontLine({ ...base, chu_yeu: null, cau: null, canh_bao: false, nhan: null, ly_do: "Mã hoặc trung vị ngành đang lỗ" }))
    .toBe("DuPont so với ngành: chưa tách được (Mã hoặc trung vị ngành đang lỗ).");
  expect(dupontLine(null)).toBeNull();
});

it("a thin gross profit cushion is marked from the threshold itself (lãi gộp mỏng, 22/12/2026)", async () => {
  const { breaches } = await import("./financial-tables");
  const ceil = { side: "ceil" as const, value: "0.8", text: "chi phí bán hàng + quản lý dưới 80% lợi nhuận gộp (từ 80% là lãi gộp mỏng)" };
  expect([breaches("0.8", ceil, "sga_to_gross"), breaches("0.7999", ceil, "sga_to_gross"), breaches("1.2", ceil, "sga_to_gross")]).toEqual([true, false, true]);
});

describe("dupontTree (Cây DuPont, bài Chỉ số sinh lợi HPG, 22/12/2026)", () => {
  const row = (key: string, values: (string | null)[]) => ({ key, label: key, kind: "pct" as const, indent: 1, values });
  const part = { periods: ["2023", "2024", "2025"], rows: [row("dupont_roe", [null, "0.1500", "0.1200"]), row("dupont_roa", [null, "0.0800", "0.0800"]),
    row("equity_multiplier", [null, "1.88", "1.50"]), row("dupont_margin", [null, "0.1000", "0.1250"]), row("asset_turnover", [null, "0.80", "0.64"])] };
  it("puts the latest year with an ROE at the top, beside the year before, with the way each part moved", () => {
    const t = dupontTree(part)!;
    expect(t.year).toBe("2025");
    expect(t.before).toBe("2024");
    expect(t.nodes.map((n) => [n.key, n.now, n.then, n.move])).toEqual([
      ["dupont_roe", "12,0%", "15,0%", "down"], ["dupont_roa", "8,0%", "8,0%", "flat"], ["equity_multiplier", "1,50x", "1,88x", "down"],
      ["dupont_margin", "12,5%", "10,0%", "up"], ["asset_turnover", "0,64x", "0,80x", "down"]]);
  });
  it("has nothing without an ROE, and no year before when that year has none", () => {
    expect(dupontTree({ periods: ["2025"], rows: [row("dupont_roe", [null])] })).toBeNull();
    const first = dupontTree({ ...part, rows: part.rows.map((r) => ({ ...r, values: [null, null, r.values[2]] })) })!;
    expect(first.before).toBeNull();
    expect(first.nodes[0].then).toBeNull();
    expect(first.nodes[0].move).toBeNull();
  });
});

describe("cashCycle (Biểu đồ chu kỳ tiền, bài Chỉ số hoạt động HPG, 22/12/2026)", () => {
  const row = (key: string, values: (string | null)[]) => ({ key, label: key, kind: "days" as const, indent: 1, values });
  const part = { periods: ["2022", "2023", "2024", "2025"], rows: [row("dio", [null, "115.0", "100.0", "120.5"]), row("dso", [null, "10.9", "12.0", "15.0"]),
    row("dpo", [null, "58.2", "40.0", "80.0"]), row("ccc", [null, "67.7", "72.0", "55.5"])] };
  it("gives each shown year its days as numbers and names the years without them", () => {
    const c = cashCycle(part, [0, 1, 2, 3])!;
    expect(c.years.map((y) => [y.year, y.dio, y.dso, y.dpo, y.ccc])).toEqual([["2022", null, null, null, null], ["2023", 115, 10.9, 58.2, 67.7],
      ["2024", 100, 12, 40, 72], ["2025", 120.5, 15, 80, 55.5]]);
    expect(c.missing).toEqual(["2022"]);
    expect(c.top).toBe(135.5);    // the tallest tồn kho + thu tiền
    expect(c.bottom).toBe(80);    // the longest trả người bán
  });
  it("keeps only the shown years and has nothing when no year has the four", () => {
    expect(cashCycle(part, [2, 3])!.years.map((y) => y.year)).toEqual(["2024", "2025"]);
    expect(cashCycle(part, [0])).toBeNull();
    expect(cashCycle({ periods: ["2025"], rows: [] }, [0])).toBeNull();
  });
});

it("a current ratio over four is marked as idle money apart from the safety floor (Bộ chỉ số thanh khoản, 22/12/2026)", async () => {
  const { breaches, idles } = await import("./financial-tables");
  const band = { side: "min" as const, value: "1", text: "thanh toán hiện thời từ 1 lần", upper: "4", upper_text: "trên 4 lần: vốn ngắn hạn có thể đang đọng" };
  expect([idles("4.01", band), idles("4", band), idles(null, band), idles("9", { side: "min", value: "1", text: "x" })]).toEqual([true, false, false, false]);
  expect([breaches("4.01", band, "CURRENT_RATIO_AQ"), breaches("0.9", band, "CURRENT_RATIO_AQ")]).toEqual([false, true]);
});

it("a year's line the source gave twice says which figure the quarters gave and kept", () => {
  expect(checkedLine({ period: "2023", line: "revenue", values: ["21298000000000", "25892000000000"], kept: "25892000000000", by: "sum4" }))
    .toBe("Năm 2023 · dòng revenue: nguồn ghi 21.298 tỷ và 25.892 tỷ, giữ 25.892 tỷ vì bằng tổng 4 quý đã lưu");
});

it("a company whose year ends in June gets a third view of its own years, named by their end", () => {
  const years = { periods: ["2024", "2025"], rows: [] };
  expect(fiscalPart({ fiscal_years: years, fiscal_end: { ngay: 30, thang: 6 } })?.periods).toEqual(["NTC 06/2024", "NTC 06/2025"]);
  expect(fiscalPart({ fiscal_years: null, fiscal_end: null })).toBeNull();
});
