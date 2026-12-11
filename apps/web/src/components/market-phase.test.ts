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
    // US rates are only a reference: they never stand for Vietnam's policy turning
    const us = ratesText({ basis: "us_reference", phase: "up" });
    expect(us).toBe("Chưa đủ 6 tháng số liệu lãi suất Việt Nam để xem chiều chính sách trong nước. Tham chiếu: lãi suất Mỹ đang tăng trong 6 tháng qua.");
    expect(us).not.toContain("đảo chiều");
    expect(ratesText({ basis: null, phase: null })).toBe("Chưa đủ 6 tháng số liệu lãi suất để xem chiều chính sách.");
  });
});
