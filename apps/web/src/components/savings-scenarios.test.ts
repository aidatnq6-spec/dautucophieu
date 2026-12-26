import { describe, expect, it } from "vitest";
import { growthPath } from "./growth-path";
import { doublingText, incomeFrom, savingsValue } from "./savings-scenarios";

describe("Nếu trích thêm thì sao", () => {
  it("is the growth path's own formula when the share stays", () => {
    const flat = savingsValue({ capital: 100e6, income: 60e6, share: 20, step: 0, rate: 10, years: 40 });
    expect(flat).toBeCloseTo(growthPath({ capital: 100e6, monthly: 12e6, rate: 10, years: 40 }).value[40], 0);
  });
  it("does not repeat the lesson's table: 20% of 60 million at 10% for 40 years is about 76 tỷ, not 8,7", () => {
    expect(savingsValue({ capital: 0, income: 60e6, share: 20, step: 0, rate: 10, years: 40 }) / 1e9).toBeCloseTo(75.9, 1);
  });
  it("raises the share one point from the second year, never past the whole income", () => {
    expect(savingsValue({ capital: 0, income: 100, share: 20, step: 1, rate: 0, years: 3 })).toBeCloseTo(12 * (20 + 21 + 22), 6);
    expect(savingsValue({ capital: 0, income: 100, share: 99, step: 1, rate: 0, years: 4 })).toBeCloseTo(12 * (99 + 100 + 100 + 100), 6);
  });
  it("gives the doubling time exactly, not by the rule of 72", () => {
    expect(doublingText(10)).toBe("khoảng 7 năm");
    expect(doublingText(6)).toBe("khoảng 11 năm 7 tháng");
    expect(doublingText(0)).toBeNull();
  });
  it("takes the income of Thu chi first, then Sức khỏe tài chính, else none", () => {
    const average = { income: "40000000", months: ["2026-09", "2026-10", "2026-11"] };
    expect(incomeFrom({ average }, { inputs: { income: "30000000" } })).toEqual({ income: "40000000", source: "trung bình 3 tháng gần nhất ở Thu chi hằng tháng" });
    expect(incomeFrom({ average: null }, { inputs: { income: "30000000" } })).toEqual({ income: "30000000", source: "Sức khỏe tài chính" });
    expect(incomeFrom({ average: null }, { inputs: null })).toBeNull();
    expect(incomeFrom({ average: { income: "0", months: ["2026-11"] } }, { inputs: null })).toBeNull();
  });
});
