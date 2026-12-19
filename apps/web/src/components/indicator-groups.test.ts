import { describe, expect, it } from "vitest";
import { indicatorCells, type Indicator } from "./indicator-groups";

const base: Indicator = { ma: "vn_pmi", ten: "PMI sản xuất (S&P Global)", don_vi: "điểm", gia_tri: "52.1", ngay: "2026-11-30", truoc: "53.4",
  huong: "giam", ghi_chu: "Trên 50 là mở rộng.", ly_do: null };

describe("Chỉ báo Dẫn dắt / Trùng / Trễ (MAI buổi 1, 19/12/2026)", () => {
  it("shows the figure, its date, the one before and the direction", () => {
    expect(indicatorCells(base)).toEqual({ value: "52,1 điểm", date: "30/11/2026", before: "53,4", direction: "↓ giảm" });
    expect(indicatorCells({ ...base, ma: "chenh_lech_ngan_dai", don_vi: "điểm %", gia_tri: "-3.01", truoc: "-2.6", ngay: "2026-12-17" }))
      .toEqual({ value: "−3,01 điểm %", date: "17/12/2026", before: "−2,6", direction: "↓ giảm" });
    expect(indicatorCells({ ...base, ma: "gdp", don_vi: "%", gia_tri: "8.02", ngay: "2025", truoc: "7.04", huong: "tang" }))
      .toEqual({ value: "8,02%", date: "năm 2025", before: "7,04", direction: "↑ tăng" });
  });
  it("writes a large figure in billions and a missing one with its reason", () => {
    expect(indicatorCells({ ...base, don_vi: "USD", gia_tri: "5479614971.72", truoc: null, huong: null }).value).toBe("5,48 tỷ USD");
    expect(indicatorCells({ ...base, gia_tri: null, ngay: null, truoc: null, huong: null, ly_do: "Chưa có nguồn" }))
      .toEqual({ value: "Thiếu: Chưa có nguồn", date: "", before: "", direction: "" });
  });
});
