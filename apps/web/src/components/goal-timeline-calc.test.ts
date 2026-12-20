import { describe, expect, it } from "vitest";
import { bookLoanInput, paymentsByMonth, timeline } from "./goal-timeline-calc";
import shared from "./goal-timeline-cases.json";

const M = 1e6;
const goal = (id: string, due: string, amount: number, funded = 0) => ({ id, name: id, due, amount, funded });
const run = (goals: ReturnType<typeof goal>[], more = {}) => timeline({ today: "2026-12-20", start: 0, monthly: 10 * M, loanPayments: [], goals, ...more });

describe("Trục thời gian các mục tiêu lớn", () => {
  it("takes each goal out of the money put by until its month, less what is already set aside", () => {
    const { rows } = run([goal("nhà", "2028-12-15", 200 * M), goal("con", "2027-12-01", 100 * M, 20 * M)]);
    expect(rows.map((r) => [r.id, r.months, r.need / M, r.have / M, r.short / M])).toEqual([["con", 12, 80, 120, 0], ["nhà", 24, 200, 160, 40]]);
  });
  it("says a goal falls short only because of the ones before it", () => {
    const { rows } = run([goal("con", "2027-12-01", 100 * M), goal("nhà", "2028-12-01", 200 * M)]);
    expect(rows[1].short / M).toBe(60);
    expect(rows[1].alone).toBe(true);  // 240 triệu by then would have been enough on its own
    expect(run([goal("nhà", "2028-12-01", 300 * M)]).rows[0].alone).toBe(false);
  });
  it("gives the monthly amount that meets every goal on time", () => {
    const r = run([goal("con", "2027-12-01", 100 * M), goal("nhà", "2028-12-01", 200 * M)]);
    expect(r.needed! / M).toBeCloseTo(12.5, 6);
    expect(run([goal("con", "2027-12-01", 100 * M), goal("nhà", "2028-12-01", 200 * M)], { monthly: r.needed! }).rows.every((x) => x.short < 1)).toBe(true);
  });
  it("takes loan payments out while they last, and starts again from nothing after a shortfall", () => {
    const { rows } = run([goal("a", "2027-02-01", 50 * M), goal("b", "2027-06-01", 10 * M)], { loanPayments: [4 * M, 4 * M, 4 * M] });
    expect(rows.map((r) => [r.have / M, r.short / M])).toEqual([[12, 38], [36, 0]]);
  });
  it("leaves out a goal already past and cannot promise one due this month", () => {
    const r = run([goal("cũ", "2026-12-01", 1 * M), goal("nay", "2026-12-31", 5 * M)]);
    expect(r.past).toEqual(["cũ"]);
    expect(r.rows[0].short / M).toBe(5);
    expect(r.needed).toBeNull();
  });
  it("reads a loan of the book, and none that lacks a figure", () => {
    const loan = { name: "Vay", balance: "120000000", rate: "12", promo_ends: null, after_rate: null, months_left: 12, method: "declining" };
    expect(bookLoanInput(loan, "2026-12-20")).toMatchObject({ principal: 120 * M, months: 12, promoMonths: 0, afterRate: 12, method: "declining" });
    expect(bookLoanInput({ ...loan, rate: null }, "2026-12-20")).toBeNull();
    expect(bookLoanInput({ ...loan, rate: "8.5", promo_ends: "2027-03-20", after_rate: "11" }, "2026-12-20")).toMatchObject({ promoMonths: 3, promoRate: 8.5, afterRate: 11 });
  });
  it.each(shared.cases)("gives the figures the server reminds with: $name", (c) => {
    const r = timeline({ today: shared.today, start: Number(c.start), monthly: Number(c.monthly), goals: c.goals.map((g) => ({ ...g, amount: Number(g.amount), funded: Number(g.funded) })),
      loanPayments: paymentsByMonth(c.loans.map((l) => bookLoanInput(l, shared.today)!)) });
    expect(r.rows.map((x) => [x.id, x.months, Math.round(x.need), Math.round(x.have), Math.round(x.short)])).toEqual(c.rows);
    expect(r.needed === null ? null : Math.round(r.needed)).toBe(c.needed);
  });
});
