import { describe, expect, it } from "vitest";
import { NEWS_KIND, draftOf, hintText, nextEntries, yearText, type EsopEntry } from "./esop-book";

const fetched: EsopEntry = { year: "2024", date: "2024-06-03", shares: "25000000", price: "10000", market_price: "110000",
  market_source: "VNDirect, giá đóng cửa chưa điều chỉnh", source: "NQ HĐQT" };

describe("Sổ ESOP nhập tay (13/12/2026)", () => {
  it("sets the year's cost against its profit, or says what is missing", () => {
    expect(yearText({ year: "2024", shares: "25000000", cost: "2500000000000", profit: "4800000000000", after: "2300000000000", share: "0.5208",
      missing: null })).toBe("Chi phí ESOP 2.500 tỷ = 52,1% LNST 4.800 tỷ; LNST nếu ghi vào chi phí 2.300 tỷ");
    expect(yearText({ year: "2023", shares: "1000", cost: null, profit: null, after: null, share: null, missing: "Chưa có thị giá ngày 2023-05-02" }))
      .toBe("Chưa có thị giá ngày 2023-05-02");
    expect(yearText({ year: "2025", shares: "1000", cost: "30000000", profit: null, after: null, share: null, missing: "Chưa có LNST năm 2025 trong kho" }))
      .toBe("Chi phí ESOP 30 triệu; Chưa có LNST năm 2025 trong kho");
  });

  it("re-reads a VNDirect price when an issue is edited but keeps a price typed by hand", () => {
    expect(draftOf(fetched).market_price).toBe("");
    expect(draftOf({ ...fetched, market_price: "100000", market_source: "Nhập tay" }).market_price).toBe("100000");
  });

  it("replaces the edited issue, adds a new one, and leaves the market price out when blank", () => {
    const draft = { ...draftOf(fetched), shares: "1000" };
    expect(nextEntries([fetched], 0, draft)).toEqual([{ year: "2024", date: "2024-06-03", shares: "1000", price: "10000", market_price: null,
      market_source: null, source: "NQ HĐQT" }]);
    expect(nextEntries([fetched], null, { ...draft, market_price: "90000" })).toHaveLength(2);
    expect(nextEntries([fetched], null, { ...draft, market_price: "90000" })[1].market_price).toBe("90000");
  });
});

describe("Gợi ý đợt ESOP từ tin công bố (13/12/2026)", () => {
  it("names the years with a result report on VNDirect and no issue in the book, with the report's date", () => {
    const news = [{ id: "2", ngay: "2026-06-29", tieu_de: "AAA: Báo cáo kết quả phát hành CP ESOP", kind: "ket_qua" as const, url: null, tep: null },
      { id: "6", ngay: "2024-10-14", tieu_de: "AAA: Báo cáo kết quả phát hành cổ phiếu ESOP", kind: "ket_qua" as const, url: null, tep: null }];
    expect(hintText({ nam: "2026", tin: ["2"] }, news)).toBe(
      "Năm 2026: có báo cáo kết quả phát hành ESOP ngày 29/06/2026 trên VNDirect nhưng sổ chưa có đợt nào của năm này.");
    expect(hintText({ nam: "2024", tin: ["6", "9"] }, news)).toBe(
      "Năm 2024: có báo cáo kết quả phát hành ESOP ngày 14/10/2024 trên VNDirect nhưng sổ chưa có đợt nào của năm này.");
    expect(NEWS_KIND.ket_qua).toBe("Kết quả phát hành");
  });

  it("names a year with an ESOP resolution or notice but no result report seen (14/12/2026)", () => {
    const news = [{ id: "1", ngay: "2026-09-18", tieu_de: "AAA: Nghị quyết HĐQT, Thông báo PHCP để trả cổ tức và ESOP", kind: "nghi_quyet" as const,
      url: null, tep: null }];
    expect(hintText({ nam: "2026", tin: ["1"], loai: "chua_ket_qua" }, news)).toBe(
      "Năm 2026: có nghị quyết hoặc thông báo phát hành ESOP ngày 18/09/2026 trên VNDirect nhưng chưa thấy báo cáo kết quả phát hành; "
      + "sổ chưa có đợt nào của năm này. Xem văn bản gốc để biết đợt đã phát hành chưa.");
  });
});
