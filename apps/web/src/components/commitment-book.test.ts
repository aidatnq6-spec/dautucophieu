import { describe, expect, it } from "vitest";
import { changeText, shareText, signedTy } from "./commitment-book";

describe("commitment book", () => {
  it("signs a lease balance in tỷ", () => {
    expect(signedTy("715")).toBe("+715 tỷ");
    expect(signedTy("-8813")).toBe("−8.813 tỷ");
    expect(signedTy(null)).toBe("—");
  });
  it("says what the capital commitments changed against", () => {
    expect(changeText({ pct: "0.1462", against: "đầu năm (cùng thuyết minh)", before: "24773" })).toBe("+14,6% so với đầu năm (cùng thuyết minh): 24.773 tỷ");
    expect(changeText(null)).toBe("—");
  });
  it("puts related sales over the year's revenue, or says why not", () => {
    expect(shareText({ pct: "0.0120", revenue: "125306" })).toBe("1,2% doanh thu thuần (125.306 tỷ)");
    expect(shareText({ pct: null, revenue: null, reason: "Chưa có doanh thu thuần năm 2021" })).toBe("Chưa có doanh thu thuần năm 2021");
  });
});
