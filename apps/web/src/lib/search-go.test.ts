import { describe, expect, it } from "vitest";
import { matches } from "./search-go";

describe("matching a heading on the page with a title of the index", () => {
  it("prefers the same words, then a longer heading, then words known only while running in between", () => {
    expect(matches(" Sổ  rủi ro ", "Sổ rủi ro")).toBe(3);
    expect(matches("Kế hoạch giải ngân (3 đợt)", "Kế hoạch giải ngân")).toBe(2);
    expect(matches("Chi phí 12 tháng qua", "Chi phí tháng qua")).toBe(1);
    expect(matches("Sổ giao dịch", "Sổ rủi ro")).toBe(0);
  });
});
