import { describe, expect, it } from "vitest";
import { type Year, gainTone, readDebt, sourceText, stepText, strategyText } from "./portfolio-process";

const YEAR: Year = { year: 2026, reason: null, from: "2025-12-31", to: "2026-12-31", partial: false, gain: "2000", net: "2000", bought: "20000", sold: "20000", traded: "20000", average: "15000",
  own: "10000", margin: "0.1000", turnover: "1.3333", leverage: "1.5000", portfolio_return: "0.1333", own_return: "0.2000", fast: false, strategy: "leverage", debt: { average: "5000", interest: "0" },
  debt_problem: null, trade_days: 2 };

describe("Lợi nhuận của bạn đến từ đâu", () => {
  it("writes the lesson's product out", () => {
    expect(sourceText(YEAR)).toBe("Biên lãi 10,0% × vòng quay 133,3% × đòn bẩy 150,0% = 20,0% trên vốn tự có.");
  });
  it("stops at the portfolio while borrowing is undeclared", () => {
    expect(sourceText({ ...YEAR, debt: null, leverage: null, own: null, own_return: null, strategy: null }))
      .toBe("Biên lãi 10,0% × vòng quay 133,3% = 13,3% trên danh mục bình quân. Chưa khai vay ký quỹ nên chưa tính được đòn bẩy và lợi tức trên vốn tự có.");
  });
  it("names a year without orders and a debt larger than the portfolio", () => {
    expect(sourceText({ ...YEAR, margin: null, turnover: "0.0000", debt: { average: "0", interest: "0" }, leverage: "1.0000", own_return: "0.1333" }))
      .toBe("Không có lệnh mua bán nào: lợi tức 13,3% trên vốn tự có đến từ cổ phiếu đang giữ và cổ tức.");
    expect(sourceText({ ...YEAR, debt_problem: "too_large", leverage: null, own_return: null })).toContain("lớn hơn hoặc bằng danh mục bình quân");
  });
  it("says which of the four strategies the year followed", () => {
    expect(strategyText(YEAR)).toBe("Nắm giữ, có vay ký quỹ");
    expect(strategyText({ ...YEAR, strategy: "margin", partial: true })).toBe("Nắm giữ dài hạn, không vay (đến nay)");
    expect(strategyText({ ...YEAR, strategy: null, fast: true })).toBe("Mua bán năng động; chưa khai vay ký quỹ");
  });
});

describe("vay ký quỹ", () => {
  it("reads both amounts and refuses a debt without its interest", () => {
    expect(readDebt("50.000.000", "4.000.000")).toEqual({ ok: { average: "50000000", interest: "4000000" } });
    expect(readDebt("50.000.000", "")).toHaveProperty("error");
    expect(readDebt("0", "0")).toHaveProperty("error");
    expect(readDebt("abc", "0")).toHaveProperty("error");
  });
});

describe("Bảng 8 bước", () => {
  const step = { id: "macro", name: "Dựng kịch bản vĩ mô", href: "/macro", what: "Sổ dự báo", last: "2026-12-01", months: 6, due: "2027-06-01", status: "ok" as const };
  it("says when, by what, and until when", () => {
    expect(stepText(step)).toBe("01/12/2026 (Sổ dự báo), hạn làm lại 01/06/2027");
    expect(stepText({ ...step, months: null, due: null })).toBe("01/12/2026 (Sổ dự báo)");
    expect(stepText({ ...step, last: null, what: null, due: null, status: "never" })).toBe("chưa thấy lần nào");
  });
});

it("a year's gain is green, a loss red, a zero plain", () => {
  expect([gainTone("2000"), gainTone("-314000000"), gainTone("0"), gainTone("-0")]).toEqual(["positive", "negative", "", ""]);
});
