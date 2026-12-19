import { describe, expect, it } from "vitest";
import { shockText, type Shock } from "./macro-shocks";

describe("Bốn cú sốc cung – cầu (MAI buổi 3, 19/12/2026)", () => {
  const quarter: Shock = { ky: "2026-Q2", ten: "quý II/2026", gdp: "6.81", cpi: "5.05", doi_gdp: "0.66", doi_cpi: "1.94", loai: "cầu tích cực", ly_do: null };
  it("names the shock with both moves", () => {
    expect(shockText(quarter)).toBe("Quý II/2026: GDP tăng trưởng 6,81% (+0,66 điểm so với quý trước), CPI 5,05% (+1,94 điểm). Dấu hiệu của sốc cầu tích cực.");
  });
  it("says why a quarter is unclear or cannot be compared", () => {
    expect(shockText({ ...quarter, doi_cpi: "-0.45", loai: "không rõ", ly_do: "CPI đổi dưới 0,5 điểm" })).toContain("(−0,45 điểm). Không rõ: CPI đổi dưới 0,5 điểm.");
    expect(shockText({ ...quarter, cpi: null, doi_gdp: null, doi_cpi: null, loai: null, ly_do: "Thiếu CPI quý II/2026" }))
      .toBe("Quý II/2026: GDP 6,81%, CPI thiếu. Thiếu CPI quý II/2026.");
  });
});
