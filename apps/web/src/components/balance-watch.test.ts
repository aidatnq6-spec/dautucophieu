import { describe, expect, it } from "vitest";
import { auditGapText, compareCell, compareWhy, coverThinningText, grossLossText, hasProgress, priceCheckText } from "./balance-watch";

describe("compareCell", () => {
  it("says how Q4 stood against the year, and that it could not be compared before the source updated the year (review 23/11/2026)", () => {
    expect([compareCell(true), compareCell(false), compareCell(null)]).toEqual(["lệch", "khớp", "chưa so được"]);
    // each reason as it is (review 23/11/2026 (4)), and a source already in the label not named twice
    expect([compareWhy("no_q4"), compareWhy("no_dates"), compareWhy("not_updated")]).toEqual(["Không có số dư quý 4 tự lập: chưa so được",
      "Chưa biết ngày cập nhật của nguồn: chưa so được", "Số năm chưa được cập nhật sau quý 4: chưa so được"]);
  });
});

describe("priceCheckText", () => {
  const base = { quarter: "2026-Q3", indicator: "com_urea", label: "Giá urê thế giới", price: "340", price_year_ago: "400", price_date: "2026-09-01",
    price_year_ago_date: "2025-09-01", change: "-0.1500", coverage: "0.0385", coverage_year_ago: "0.0500", flag: true, why_not: null };
  it("names the price against a year before and both shares provided for, says when there is no history, and the price alone otherwise", () => {
    // the dates and source of both prices (review 23/11/2026): a price up to 75 days before its day is never passed off as the quarter's end
    expect(priceCheckText({ ...base, source: "World Bank" })).toBe("Q3/2026: Giá urê thế giới 340 ngày 01/09/2026 (cùng kỳ 400 ngày 01/09/2025, giảm 15,0%; "
      + "nguồn World Bank); tỷ lệ trích lập dự phòng tồn kho 3,9% (cùng kỳ 5,0%). "
      + "Giá bán giảm mà dự phòng không tăng: giá trị thuần có thể thu hồi của hàng tồn có thể đã thấp hơn giá ghi sổ, xem thuyết minh.");
    expect(priceCheckText({ ...base, label: "Giá urê thế giới (Trung Đông, World Bank)", source: "World Bank" })).not.toContain("nguồn World Bank");
    expect(priceCheckText({ ...base, flag: false, change: "0.0500", price: "420" })).toBe("Q3/2026: Giá urê thế giới 420 ngày 01/09/2026 (cùng kỳ 400 "
      + "ngày 01/09/2025, tăng 5,0%); tỷ lệ trích lập dự phòng tồn kho 3,9% (cùng kỳ 5,0%).");
    expect(priceCheckText({ ...base, flag: null, price: null, change: null, why_not: "Chưa đủ lịch sử giá: cần giá của cả cuối quý này và cùng kỳ năm trước." }))
      .toBe("Giá urê thế giới: Chưa đủ lịch sử giá: cần giá của cả cuối quý này và cùng kỳ năm trước.");
  });
});

describe("auditGapText", () => {
  const row = { year: "2025", change: "178000000000", q4_change: "152000000000", q4_share: "0.8539", q4_balance: "600000000000",
    year_balance: "682000000000", updated_on: "2026-04-01", gap: true, spike: false };
  it("names both balances and when the source updated the year, never 'đã kiểm toán', and nothing when Q4 matched", () => {
    expect(auditGapText({ rows: [row], year: "2025", flag: true }))
      .toBe("Năm 2025: dự phòng giảm giá tồn kho cuối quý 4 tự lập 600 tỷ; số năm VNDirect cập nhật ngày 01/04/2026 là 682 tỷ (thêm 82 tỷ). "
        + "Đối chiếu thuyết minh hàng tồn kho trên báo cáo năm đã kiểm toán.");
    expect(auditGapText({ rows: [{ ...row, spike: true }], year: "2025", flag: true }))
      .toContain("Số năm nhảy vọt so với các quý quanh đó: đối chiếu thuyết minh (có thể do hợp nhất kinh doanh, thoái vốn, hoặc lỗi dữ liệu nguồn).");
    expect(auditGapText({ rows: [{ ...row, gap: false, q4_balance: "682000000000" }], year: "2025", flag: false })).toBeNull();
  });
});

describe("coverThinningText", () => {
  const base = { quarter: "2026-Q3", days: 228, days_year_ago: 173, coverage: "0.0385", coverage_year_ago: "0.0500", share: "0.2500", flag: true };
  it("says the days and both shares provided for when it is a sign, and nothing otherwise", () => {
    expect(coverThinningText(base)).toBe("Q3/2026: tồn kho đủ 228 ngày giá vốn (cùng kỳ 173 ngày) trong khi tỷ lệ trích lập dự phòng còn 3,9% (cùng kỳ 5,0%). "
      + "Hàng nằm kho lâu hơn mà phần dự phòng cho nó mỏng đi: xem thuyết minh hàng tồn kho theo tuổi hoặc theo loại.");
    expect(coverThinningText({ ...base, flag: false })).toBeNull();
  });
});

describe("grossLossText", () => {
  const base = { quarter: "2026-Q3", gross_profit: "-5000000000", coverage: "0.0188", coverage_prev: "0.0200", share: "0.3140", flag: true };
  it("names the loss and both shares provided for when it is a sign, and says nothing for a quarter with a gross profit", () => {
    expect(grossLossText(base)).toMatch(/^Q3\/2026: lỗ gộp 5 tỷ \(bán dưới giá vốn\), tỷ lệ trích lập dự phòng tồn kho 1,9% \(quý trước 2,0%\)/);
    expect(grossLossText(base)).toContain("Giá trị thuần có thể thu hồi đã thấp hơn giá ghi sổ");
    expect(grossLossText({ ...base, gross_profit: "20000000000", flag: false })).toBeNull();
    expect(grossLossText({ ...base, flag: false, coverage: "0.0300" })).toMatch(/dự phòng đã tăng/);
  });
});
import { advancesText, borrowingText, coverageText, inventoryFlowText, inventoryPaceText, inventoryText, lendingText, provisionFlowText, carryText, dsoText, otherSectorText, prepayDaysText, provisionText, raiseText, revisionText, sectorText, type Carry } from "./balance-watch";

describe("otherSectorText", () => {
  it("sets the ticker's other receivables and loans against the sector, and says when it stands out", () => {
    expect(otherSectorText({ quarter: "2026-Q3", share: "0.2700", sector_median: "0.0600", sector_count: 3, high: true, with_loans: true }))
      .toBe("Phải thu khác và cho vay Q3/2026 bằng 27,0% tổng tài sản; trung vị ngành 6,0% (3 mã theo dõi khác). Cao hơn hẳn các mã cùng ngành: "
        + "không phải đặc thù ngành, nên đọc thuyết minh xem phải thu của ai.");
    expect(otherSectorText({ quarter: "2026-Q3", share: "0.1900", sector_median: null, sector_count: 0, high: null, with_loans: true })).toContain("chưa có mã cùng ngành");
    expect(otherSectorText({ quarter: "2026-Q3", share: "0.2700", sector_median: "0.0600", sector_count: 3, high: false, with_loans: false }))
      .toBe("Phải thu khác Q3/2026 bằng 27,0% tổng tài sản (chưa kể cho vay: từ 2026 nguồn không tách riêng); trung vị ngành 6,0% (3 mã theo dõi khác).");
  });
});

describe("prepayment readings", () => {
  it("sets the days of prepayment against a year before and the sector", () => {
    expect(prepayDaysText({ quarter: "2026-Q3", days: "477", year_ago: "160", change: "317", sector_median: "236", sector_count: 5 }))
      .toBe("Số ngày ứng trước nhà cung cấp Q3/2026: 477 ngày, dài hơn 317 ngày so với cùng kỳ năm trước (160 ngày); trung vị ngành 236 ngày (5 mã theo dõi khác).");
  });
  it("names a raise whose money went out as prepayments, and one that did not", () => {
    const e = { issue_date: "2025-08-20", quarter: "2025-Q3", capital_added: "50000000000", prepay_before: "10000000000", prepay_after: "40000000000",
      after_quarter: "2025-Q4", prepay_added: "30000000000", flag: true };
    expect(raiseText(e)).toContain("Đợt huy động vốn ngày 20/08/2025 thêm 50 tỷ vốn điều lệ (Q3/2025); ngay sau đó trả trước người bán từ 10 tỷ (trước đợt) lên 40 tỷ (Q4/2025), tăng 30 tỷ");
    expect(raiseText({ ...e, prepay_after: "11000000000", prepay_added: "1000000000", flag: false })).toContain("thấp hơn một nửa số vốn vừa góp");
  });
});

describe("dsoText", () => {
  it("sets the days to collect against a year before and the sector", () => {
    expect(dsoText({ quarter: "2026-Q3", days: "70", year_ago: "55", change: "15", sector_median: "48", sector_count: 3 }))
      .toBe("Số ngày thu tiền Q3/2026: 70 ngày, chậm hơn 15 ngày so với cùng kỳ năm trước (55 ngày); trung vị ngành 48 ngày (3 mã theo dõi khác).");
    expect(dsoText({ quarter: "2026-Q3", days: "40", year_ago: null, change: null, sector_median: null, sector_count: 0 })).toBe("Số ngày thu tiền Q3/2026: 40 ngày.");
    expect(dsoText({ quarter: "2026-Q3", days: null, year_ago: null, change: null, sector_median: null, sector_count: 0 })).toContain("Chưa đủ");
  });
});

describe("provisionText", () => {
  it("names the provision, its share, and a jump", () => {
    expect(provisionText({ quarter: "2026-Q3", amount: "20000000000", share: "0.1333", year_ago: "10000000000", kind: "jump" }))
      .toBe("Q3/2026: dự phòng phải thu ngắn hạn khó đòi 20 tỷ, bằng 13,3% phải thu ngắn hạn trước dự phòng. Tăng mạnh so với cùng kỳ năm trước (10 tỷ): "
        + "doanh nghiệp vừa thừa nhận thêm khoản khó thu; đọc thuyết minh xem của khách hàng nào.");
    expect(provisionText({ quarter: "2026-Q3", amount: "0", share: "0.0000", year_ago: "0", kind: "none" })).toBe("Q3/2026: không trích dự phòng phải thu ngắn hạn khó đòi.");
    expect(provisionText({ quarter: null, amount: null, share: null, year_ago: null, kind: null })).toContain("chưa có dòng dự phòng");
  });
});

const C: Carry = { quarter: "2026-Q3", kind: "carry", missing: [], fin_income: "28000000000", interest: "8000000000", net: "20000000000",
  avg_cash_like: "400000000000", avg_debt: "200000000000", yield: "0.0700", cost: "0.0400", spread: "0.0300" };

describe("carryText", () => {
  it("sets the yield on cash against the cost of borrowing and names borrowing cheap to deposit dear", () => {
    expect(carryText(C)).toBe("Bốn quý đến Q3/2026: doanh thu tài chính 28 tỷ trên tiền và đầu tư ngắn hạn bình quân 400 tỷ (khoảng 7,0%/năm); "
      + "lãi vay 8 tỷ trên nợ vay bình quân 200 tỷ (khoảng 4,0%/năm). Chênh lệch +3,0 điểm %. Doanh nghiệp vừa vay vừa giữ nhiều tiền và thu từ tiền "
      + "nhiều hơn trả lãi vay: kiểu \"vay rẻ, gửi đắt\".");
  });
  it("says when it costs more than it earns, when there is no borrowing, and what is missing", () => {
    expect(carryText({ ...C, kind: null, spread: "-0.1300" })).toContain("Chênh lệch −13,0 điểm %. Thu từ tiền thấp hơn chi phí vay.");
    expect(carryText({ ...C, kind: "no_debt", cost: null, spread: null })).toBe(
      "Bốn quý đến Q3/2026: không vay; doanh thu tài chính 28 tỷ trên tiền và đầu tư ngắn hạn bình quân 400 tỷ (khoảng 7,0%/năm).");
    expect(carryText({ ...C, missing: ["2025-Q3", "2026-Q1"] })).toBe("Chưa đủ bốn quý liên tiếp đến Q3/2026 để tính: thiếu số của Q3/2025, Q1/2026.");
    expect(carryText({ ...C, quarter: null })).toContain("chưa có doanh thu tài chính");
    expect(carryText({ ...C, kind: "unusual_income", yield: "0.2340" })).toContain("không coi là lãi gửi");
    expect(carryText({ ...C, kind: "low_interest", cost: "0.0027" })).toContain("vốn hóa vào dự án");
  });
});

describe("borrowingText", () => {
  it("names how many times borrowing grew in two years when it is flagged", () => {
    expect(borrowingText({ kind: "fast_borrowing", quarter: "2026-Q3", debt: "450000000000", debt_2y_ago: "200000000000", ratio: "2.2500" }))
      .toBe("Nợ vay Q3/2026 là 450 tỷ, gấp 2,25 lần hai năm trước (200 tỷ). Vay tăng nhanh làm tăng chi phí lãi và rủi ro khi lãi suất lên: đọc thuyết minh xem vay cho dự án nào.");
  });
  it("says when borrowing started from nothing, and is silent otherwise", () => {
    expect(borrowingText({ kind: "fast_borrowing", quarter: "2026-Q3", debt: "50000000000", debt_2y_ago: "0", ratio: null })).toContain("hai năm trước không vay");
    expect(borrowingText({ kind: null, quarter: "2026-Q3", debt: "1", debt_2y_ago: "1", ratio: "1.0000" })).toBeNull();
  });
});

describe("advancesText", () => {
  const base = { quarter: "2026-Q3", advances_yoy: "-0.4167", profit_yoy: "11.5000" };
  it("reads handing over homes already paid for", () => {
    expect(advancesText({ ...base, kind: "handover" })).toContain("lợi nhuận tăng 1.150% so cùng kỳ trong khi tiền khách trả trước giảm 42%");
  });
  it("reads money collected ahead of handover", () => {
    expect(advancesText({ ...base, kind: "collecting", advances_yoy: "0.5000" })).toContain("tăng 50% so cùng kỳ");
  });
  it("gives the change with the thresholds when there is no clear reading, and says when the figure is missing", () => {
    expect(advancesText({ ...base, kind: null, advances_yoy: "0.0500" })).toContain("tăng 5% so cùng kỳ: chưa rõ chiều nào");
    expect(advancesText({ ...base, kind: null, advances_yoy: null })).toContain("Chưa đủ số");
  });
});

describe("sectorText", () => {
  it("adds up the sector and compares two years on the tickers that have both ends", () => {
    expect(sectorText("Bất động sản", { members: 7, growth_2y: "0.3500", compared: 6, top: "VHM",
      quarters: [{ quarter: "2026-Q3", count: 7, debt: "1200000000000000", net_debt: "900000000000000", net_count: 7 }] }))
      .toBe("Ngành Bất động sản (7 mã theo dõi, 7 mã có số Q3/2026): tổng nợ vay 1.200.000 tỷ, nợ vay ròng 900.000 tỷ. So với hai năm trước: tăng 35% trên 6 mã có đủ số, tăng nhiều nhất là VHM.");
  });
});

describe("revisionText", () => {
  it("says the period, the line, the old and new figure and the day seen", () => {
    expect(revisionText({ kind: "years", period: "2024", line: "npat_parent", label: "LNST công ty mẹ", old: "100000000000", new: "80000000000", seen_on: "2026-11-22" }))
      .toMatch(/^Năm 2024, LNST công ty mẹ: 100.* → 80.* \(thấy 22\/11\/2026\)$/);
    expect(revisionText({ kind: "quarters", period: "2025-Q2", line: "pbt", label: "LNTT", old: "1", new: "2", seen_on: "2026-12-01" })).toMatch(/^Quý 2\/2025, LNTT:/);
  });
});

describe("lendingText", () => {
  it("sets lending against equity, says why it is flagged, and never fills a blank", () => {
    expect(lendingText({ quarter: "2026-Q1", share: "0.35", year_ago: "0.1", flag: "high", partial: false })).toMatch(/35.*vốn chủ; cùng kỳ năm trước 10.*Từ 30% vốn chủ/);
    expect(lendingText({ quarter: "2026-Q1", share: "0.21", year_ago: "0.1", flag: "rising", partial: false })).toMatch(/Tăng từ 10 điểm/);
    expect(lendingText({ quarter: "2026-Q1", share: null, year_ago: null, flag: null, partial: false })).toMatch(/^Chưa tính được/);
  });
  it("from 2026 calls the share a floor, and does not say lending fell", () => {
    expect(lendingText({ quarter: "2026-Q3", share: "0.102", year_ago: "0.669", flag: null, partial: true }))
      .toBe("Q3/2026: riêng phải thu khác bằng 10,2% vốn chủ; cùng kỳ năm trước 66,9% gồm cả cho vay. Từ 2026 nguồn không tách riêng khoản cho vay "
        + "(Thông tư 99, nằm trong đầu tư giữ đến ngày đáo hạn) nên chưa đánh giá được cho vay có lớn hay không.");
    expect(lendingText({ quarter: "2026-Q3", share: "0.8", year_ago: null, flag: "high", partial: true })).toMatch(/riêng phải thu khác bằng 80,0% vốn chủ.*Từ 30% vốn chủ/);
  });
});

describe("provisionFlowText", () => {
  const row = (change: string | null, pbt: string | null, share: string | null) => ({ quarter: "2026-Q1", balance: "1", change, pbt, share, release: false });
  it("says the quarter's change against its profit, and that a fall cannot be told apart", () => {
    expect(provisionFlowText({ rows: [row("19000000000", "160000000000", "0.1188")], flag: false, quarter: "2026-Q1" })).toMatch(/tăng .* bằng 11,9% LNTT của quý\.$/);
    const fall = provisionFlowText({ rows: [row("-40000000000", "200000000000", "0.2")], flag: true, quarter: "2026-Q1" });
    expect(fall).toMatch(/giảm .* bằng 20,0% LNTT.*hoàn nhập.*xóa nợ/);
    expect(provisionFlowText({ rows: [row("-4000000000", "-5000000000", null)], flag: false, quarter: "2026-Q1" })).toMatch(/không dương/);
    expect(provisionFlowText({ rows: [row(null, null, null)], flag: false, quarter: "2026-Q1" })).toMatch(/^Chưa tính được/);
  });
});

describe("coverageText", () => {
  const r = (quarter: string, coverage: string | null) => ({ quarter, customers: null, prepay: null, loans: null, other: null, provision: null, total: "487000000000",
    gross: "553000000000", coverage, total_share: null, other_share: null, dso: null, prepay_days: null });
  it("sets the latest coverage against a year before and the first of the twelve quarters", () => {
    const rows = [r("2023-Q1", "0.05"), r("2024-Q4", "0.085"), r("2025-Q4", "0.1193")];
    expect(coverageText(rows)).toMatch(/^Q4\/2025: dự phòng bằng 11,9% phải thu trước dự phòng .*; cùng kỳ năm trước 8,5%; Q1\/2023 5,0%\.$/);
    expect(coverageText([r("2025-Q4", null)])).toMatch(/^Chưa tính được/);
  });
});

describe("inventoryText", () => {
  const row = (quarter: string, net: string | null, share: string | null, gross: string | null = null, provision: string | null = null, coverage: string | null = null) =>
    ({ quarter, gross, provision, net, coverage, share });
  it("says the latest net, its share of assets and the provision, against a year before", () => {
    const text = inventoryText({ rows: [row("2020-Q4", "19422000000000", "0.4222"), row("2021-Q4", "29167000000000", "0.4632", "29850000000000", "683000000000", "0.0229")] });
    expect(text).toMatch(/^Q4\/2021: tồn kho thuần .* bằng 46,3% tổng tài sản; dự phòng giảm giá .* bằng 2,3% giá gốc .*Cùng kỳ năm trước: .*\(42,2% tổng tài sản\)\.$/);
    expect(inventoryText({ rows: [row("2021-Q4", "1", null)] })).toMatch(/chưa có giá gốc và dự phòng/);
    expect(inventoryText({ rows: [] })).toBe("Báo cáo đã lưu chưa có dòng hàng tồn kho.");
  });
});

describe("inventoryPaceText", () => {
  const p = { quarter: "2025-Q4", days: "249", year_ago: "183", change: "66", sector_median: "91", sector_count: 3, inventory_growth: "0.5", cogs_growth: "0.1", flag: true };
  it("says the days against a year before and the sector, the growth, and why it is flagged", () => {
    expect(inventoryPaceText(p)).toMatch(/^Q4\/2025: tồn kho đủ 249 ngày giá vốn; cùng kỳ năm trước 183 ngày; trung vị ngành 91 ngày \(3 mã\)\. Tồn kho tăng 50,0% .* 10,0%\. Hàng nhập về/);
    expect(inventoryPaceText({ ...p, flag: false })).not.toMatch(/Hàng nhập về/);
    expect(inventoryPaceText({ ...p, flag: false, share: "0.02" })).toMatch(/Tồn kho chỉ 2,0% tổng tài sản: không ghi cờ\.$/);
    expect(inventoryPaceText({ ...p, days: null })).toMatch(/^Chưa tính được/);
  });
});

describe("inventoryFlowText", () => {
  const f = (change: string | null, pbt: string | null, share: string | null, kind: "release" | "charge" | null) =>
    ({ rows: [{ quarter: "2026-Q1", balance: "1", change, pbt, share, kind }], quarter: "2026-Q1", kind });
  it("says the quarter's change against profit, both ways, and that a fall cannot be told apart", () => {
    expect(inventoryFlowText(f("178000000000", "800000000000", "0.2225", "charge"))).toMatch(/tăng .* 22,3% LNTT của quý\. Trích thêm lớn/);
    expect(inventoryFlowText(f("-200000000000", "1000000000000", "0.2", "release"))).toMatch(/giảm .* 20,0% LNTT.*hoàn nhập.*đã bán, đã hủy/);
    expect(inventoryFlowText(f(null, null, null, null))).toMatch(/^Chưa tính được/);
  });
});

describe("hasProgress", () => {
  it("shows the construction progress column only when a quarter has such receivables (13/12/2026)", () => {
    expect(hasProgress([{ progress: null }, { progress: "0" }])).toBe(false);
    expect(hasProgress([{ progress: "0" }, { progress: "4735000000000" }])).toBe(true);
    expect(hasProgress([{}])).toBe(false);
  });
});

import { stressText, type InterestStress } from "./balance-watch";

describe("stressText", () => {
  const S: InterestStress = { quarter: "2026-Q3", kind: "ok", missing: [], ebit: "240000000000", interest: "40000000000", debt: "500000000000", cost: "0.0800",
    cover: "6.0000", fall_to_4: "0.3333", fall_to_1: "0.8333", rates: ["0", "1", "2", "3"], grid: [] };
  it("says how far EBIT can fall before it covers interest four times and once", () => {
    expect(stressText(S)).toBe("Bốn quý đến Q3/2026: EBIT 240 tỷ bằng 6 lần lãi vay 40 tỷ. EBIT giảm 33,3% thì còn 4 lần; giảm 83,3% thì chỉ vừa đủ trả lãi.");
    expect(stressText({ ...S, cover: "3.0000", fall_to_4: null })).toContain("Đã không quá mốc 4 lần; giảm 83,3%");
    expect(stressText({ ...S, cost: "0.0100" })).toContain("vốn hóa");
  });
  it("says why it cannot be read", () => {
    expect(stressText({ ...S, kind: null, missing: ["2026-Q1"] })).toContain("của Q1/2026");
    expect(stressText({ ...S, kind: "loss", ebit: "-110000000000" })).toContain("không dương");
    expect(stressText({ ...S, kind: "no_debt" })).toContain("không có nợ vay");
    expect(stressText({ ...S, kind: "no_interest" })).toContain("không ghi chi phí lãi vay");
  });
});
