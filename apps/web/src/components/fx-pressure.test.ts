import { describe, expect, it } from "vitest";
import { errorsText, gapText, reservesText } from "./fx-pressure";

describe("Áp lực tỷ giá", () => {
  it("says the gap to SOFR of each term with its day", () => {
    expect(gapText({ ky_han: "1 tuần", ngay: "2026-12-17", lai_suat: "3.05", sofr: "4.17", chenh: "-1.12", so_phien: 20, so_phien_am: 2 }))
      .toMatch(/^1 tuần: 3,05% so với SOFR 4,17%, chênh [-−]1,12 điểm ngày 17\/12\/2026; âm 2\/20 phiên\.$/);
  });
  it("sets errors and omissions against their usual size", () => {
    expect(errorsText({ moi_nhat: "-2.809", trung_vi_truoc: "-6.6", so_quy_truoc: 18, so_quy_am: 18, so_quy: 19 }))
      .toMatch(/^Lỗi và sai sót quý mới nhất [-−]2,8 tỷ USD, trung vị 18 quý trước là [-−]6,6 tỷ; âm 18\/19 quý\.$/);
    expect(errorsText({ moi_nhat: "9.283", trung_vi_truoc: null, so_quy_truoc: 0, so_quy_am: 0, so_quy: 1 })).toBe("Lỗi và sai sót quý mới nhất +9,3 tỷ USD; âm 0/1 quý.");
  });
  it("gives the reserves with their month, and the import cover only when it is known", () => {
    const r = { thang: "2026-08", ty_usd: "84.614", thang_truoc: "2026-07", doi: "-0.153", thang_nhap_khau: "1.6", quy_nhap_khau: "2026-Q2" };
    expect(reservesText(r)).toMatch(/^84,6 tỷ USD cuối tháng 08\/2026, [-−]0,2 tỷ so với tháng 07\/2026\. Bằng 1,6 tháng nhập khẩu hàng hóa và dịch vụ\.$/);
    expect(reservesText({ ...r, thang_truoc: null, doi: null, thang_nhap_khau: null })).toBe("84,6 tỷ USD cuối tháng 08/2026.");
  });
});
