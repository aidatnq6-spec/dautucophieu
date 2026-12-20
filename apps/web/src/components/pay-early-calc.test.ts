import { describe, expect, it } from "vitest";
import { breakEven, payEarly } from "./pay-early-calc";

const LOAN = { principal: 1_200_000_000, months: 240, promoMonths: 0, promoRate: 10.8, afterRate: 10.8, method: "declining" as const, graceMonths: 0 };
const NO_FEE = { percent: 0, months: null };

describe("Trả nợ sớm hay đầu tư", () => {
  it("leaves the schedule as it is when nothing extra goes to the loan", () => {
    const p = payEarly(LOAN, 95e6, 0, NO_FEE, 0);
    expect(p.cleared).toBe(240);
    expect(p.interest).toBeCloseTo(1_301_400_000, -3);
    expect(p.value).toBeCloseTo(95e6 * 240, -3);
  });
  it("clears the loan in about a year when all the extra goes to it, and invests the whole payment from then on", () => {
    const all = payEarly(LOAN, 95e6, 1, NO_FEE, 0), half = payEarly(LOAN, 95e6, 0.5, NO_FEE, 0);
    expect(all.cleared).toBe(12);
    expect(half.cleared!).toBeGreaterThan(all.cleared!);
    expect(half.interest).toBeGreaterThan(all.interest);
    // the same money in, so at 0% the gap in the end is the interest saved
    const none = payEarly(LOAN, 95e6, 0, NO_FEE, 0);
    expect(all.value! - none.value!).toBeCloseTo(none.interest - all.interest, -3);
  });
  it("breaks even at the loan's own rate without a fee, for both ways of repaying, and lower with one", () => {
    expect(breakEven(LOAN, 95e6, NO_FEE)).toBeCloseTo(10.8, 2);
    expect(breakEven({ ...LOAN, method: "annuity" }, 95e6, NO_FEE)).toBeCloseTo(10.8, 2);
    expect(breakEven(LOAN, 95e6, { percent: 3, months: null })!).toBeLessThan(10.8);
  });
  it("charges the fee only while it applies, on what is repaid early", () => {
    const p = payEarly(LOAN, 95e6, 1, { percent: 2, months: 6 }, null);
    expect(p.fee).toBeGreaterThan(0);
    expect(p.fee).toBeLessThan(payEarly(LOAN, 95e6, 1, { percent: 2, months: null }, null).fee);
    expect(p.value).toBeNull();  // no rate typed: no end value, never a guessed one
  });
  it("has no break-even without extra money", () => {
    expect(breakEven(LOAN, 0, NO_FEE)).toBeNull();
  });
});
