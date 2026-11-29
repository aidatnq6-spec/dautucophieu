import { describe, expect, it } from "vitest";
import { changeText, proposalFields, proposalSource, shareText, signedTy } from "./commitment-book";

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


describe("lease proposals", () => {
  it("fills only the schedule's own fields, with the terms it has", () => {
    expect(proposalFields("lease_recv", { lt1: "24.96", "1to5": "69.804", gt5: "48.315", total: "143.079" }))
      .toEqual({ lease_recv_lt1: "24.96", lease_recv_1to5: "69.804", lease_recv_gt5: "48.315", lease_recv_total: "143.079" });
    expect(proposalFields("lease_pay", { lt1: "13.136", "1to5": "16.556", total: "29.693" }))
      .toEqual({ lease_pay_lt1: "13.136", lease_pay_1to5: "16.556", lease_pay_total: "29.693" });
  });
  it("names the statement and pages the figures were read from", () => {
    expect(proposalSource("BCTC bán niên 2026", [64, 65])).toBe("BCTC bán niên 2026, trang 64–65 (đọc giúp từ văn bản đã lưu, đã đối chiếu tổng)");
  });
});
