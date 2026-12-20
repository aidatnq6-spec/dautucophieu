import { loanFromBook, loanSchedule, type BookLoan, type LoanInput } from "./loan-calc";

/** Trục thời gian các mục tiêu lớn (spec 2026-12-20-tra-no-hay-dau-tu): money put by month after month against each goal's day. */
export type Goal = { id: string; name: string; due: string; amount: number; funded: number };
export type GoalRow = { id: string; name: string; due: string; months: number; need: number; have: number; short: number; alone: boolean };
export type Timeline = { rows: GoalRow[]; past: string[]; needed: number | null };

const monthsTo = (from: string, to: string) => (Number(to.slice(0, 4)) - Number(from.slice(0, 4))) * 12 + Number(to.slice(5, 7)) - Number(from.slice(5, 7));

/** The goals in the order of their days. have: what is put by when the goal comes, the goals before it already paid. After a shortfall the count starts
 * again from nothing, as if the missing part came from elsewhere. alone: short only because of the goals before it. needed: the monthly amount that
 * meets every goal on its day, null when one is due this month and what is ready does not cover it. No interest is counted on the money put by. */
export function timeline({ today, start, monthly, goals, loanPayments }: { today: string; start: number; monthly: number; goals: Goal[]; loanPayments: number[] }): Timeline {
  const paid = (months: number) => loanPayments.slice(0, months).reduce((a, v) => a + v, 0);
  const ahead = goals.filter((g) => g.due >= today).sort((a, b) => a.due.localeCompare(b.due));
  const rows: GoalRow[] = [];
  let balance = start, at = 0, total = 0, needed: number | null = 0;
  for (const g of ahead) {
    const months = monthsTo(today, g.due), need = Math.max(g.amount - g.funded, 0);
    balance += monthly * (months - at) - (paid(months) - paid(at));
    at = months;
    const have = balance, short = Math.max(need - have, 0);
    rows.push({ id: g.id, name: g.name, due: g.due, months, need, have, short, alone: short > 0 && start + monthly * months - paid(months) >= need });
    balance = short > 0 ? 0 : have - need;
    total += need;
    const missing = total + paid(months) - start;
    if (months === 0) { if (missing > 0) needed = null; } else if (needed !== null) needed = Math.max(needed, missing / months);
  }
  return { rows, past: goals.filter((g) => g.due < today).map((g) => g.name), needed };
}

const n = (s: string) => Number(s.replace(",", "."));

/** A loan of the book from today on, as the schedule takes it; null without its balance, rate or months left. */
export function bookLoanInput(loan: BookLoan, today: string): LoanInput | null {
  const f = loanFromBook(loan, today)?.fields;
  return f ? { principal: Number(loan.balance), months: Number(f.term), promoMonths: Number(f.promo), promoRate: n(f.promoRate), afterRate: n(f.afterRate), method: f.method, graceMonths: 0 } : null;
}

/** What the loans ask for in each coming month, added up. */
export function paymentsByMonth(loans: LoanInput[]): number[] {
  const out: number[] = [];
  for (const l of loans) loanSchedule(l).rows.forEach((r, i) => { out[i] = (out[i] ?? 0) + r.payment; });
  return out;
}
