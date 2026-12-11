import { describe, expect, it } from "vitest";
import { ratesText, ratioText } from "./market-phase";

describe("market phase", () => {
  it("writes a ratio as a Vietnamese percentage", () => {
    expect(ratioText("-0.0697")).toBe("−6,97%");
    expect(ratioText("-0.1547")).toBe("−15,47%");
    expect(ratioText("0.0000")).toBe("0,00%");
  });
  it("reads the rate direction without a verdict", () => {
    expect(ratesText({ basis: "vietnam", phase: "flat" })).toContain("chưa có dấu hiệu chính sách đảo chiều theo thước đo này");
    expect(ratesText({ basis: "us_reference", phase: "up" })).toContain("Lãi suất Mỹ (tham chiếu");
    expect(ratesText({ basis: null, phase: null })).toBe("Chưa đủ 6 tháng số liệu lãi suất để xem chiều chính sách.");
  });
});
