import { describe, expect, it } from "vitest";
import { chainText, historyText, phaseText, yearsText } from "./investment-clock";

const Q3 = { ky: "2026-Q3", ten: "quý III/2026", gdp: "9.95", cpi: "4.8", doi_gdp: "1.14", doi_cpi: "-0.45", pha: null, nghieng: "phục hồi", ly_do: "CPI đổi dưới 0,5 điểm" };

describe("Đồng hồ đầu tư", () => {
  it("never names a phase when a figure moved under the threshold, only what it leans to", () => {
    expect(phaseText(Q3)).toMatch(/^Quý III\/2026: chưa rõ pha, vì CPI đổi dưới 0,5 điểm; nghiêng về phục hồi\. GDP 9,95% \(\+1,14 điểm\), CPI 4,80% \([-−]0,45 điểm\) so với kỳ trước\.$/);
    expect(phaseText({ ...Q3, nghieng: null })).toContain("vì CPI đổi dưới 0,5 điểm. GDP");
    expect(phaseText({ ...Q3, pha: "phục hồi", nghieng: null, ly_do: null })).toContain("Quý III/2026: pha phục hồi. GDP");
  });
  it("marks the years that only leaned to the phase", () => {
    expect(yearsText({ bai_neu: true, hon: 1, so_nam: 2, nam: [{ nam: 2015, chenh: "19.1", ro: true }, { nam: 2025, chenh: "-2", ro: false }] })).toMatch(/^2015 \+19,1; 2025\* [-−]2,0$/);
  });
  it("gives a value chain's current shares and the years a lesson sector beat the market in the phase", () => {
    const c = { ten: "Ngân hàng", da_duyet: true, nhan: "thuan_loi", ty_trong: { tot: "0.6000", xau: "0.2000", trung_tinh: "0.0000", chua_danh_gia: "0.2000" },
      dang_tot: ["Tăng trưởng tín dụng"], dang_xau: [] };
    expect(chainText(c)).toBe("tốt 60% · xấu 20% · trung tính 0% · chưa đánh giá được 20%");
    expect(historyText({ nganh: "Ngân hàng", hon: 2, so_nam: 3, chuoi: [] })).toBe("hơn thị trường 2/3 năm");
    expect(historyText({ nganh: "Bán lẻ", hon: null, so_nam: null, chuoi: [] })).toBe("chưa có năm nào");
    expect(historyText({ nganh: "Bán lẻ", hon: 0, so_nam: 0, chuoi: [] })).toBe("chưa có năm nào");
  });
});
