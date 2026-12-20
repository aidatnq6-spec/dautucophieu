import { loanSchedule, type LoanInput } from "./loan-calc";

/** Trả nợ sớm hay đầu tư (spec 2026-12-20-tra-no-hay-dau-tu): the same money each month over the loan's whole term, split between the two. */
export type Fee = { percent: number; months: number | null };  // of what is repaid early; months: while it applies, null = the whole term
export type Payoff = { share: number; cleared: number | null; interest: number; fee: number; value: number | null };

/** Each month's money is the planned payment plus the extra. What the loan asks for is paid first; `share` of the rest repays it early and the other
 * part is invested at the month's end. Once the loan is cleared all of it is invested. yearly null: no end value, since no rate was given. */
export function payEarly(input: LoanInput, extra: number, share: number, fee: Fee, yearly: number | null): Payoff {
  const plan = loanSchedule({ ...input, prepay: null }).rows;
  let balance = input.principal, invested = 0, interest = 0, fees = 0, cleared: number | null = null;
  for (const row of plan) {
    const due = (balance * row.rate) / 100 / 12;
    const planned = row.principal === 0 ? 0 : input.method === "declining" ? row.principal : Math.max(row.payment - due, 0);
    const principal = row.period === plan.length ? balance : Math.min(balance, planned);
    const left = row.payment + extra - due - principal;
    const rate = fee.months === null || row.period <= fee.months ? fee.percent / 100 : 0;
    const early = Math.min(balance - principal, Math.max(left * share, 0) / (1 + rate));
    interest += due;
    fees += early * rate;
    invested = invested * (1 + (yearly ?? 0) / 100 / 12) + left - early * (1 + rate);
    balance -= principal + early;
    if (balance < 0.5 && cleared === null) { balance = 0; cleared = row.period; }
  }
  return { share, cleared, interest, fee: fees, value: yearly === null ? null : invested };
}

/** The yearly return at which investing all the extra ends level with repaying all of it: above it investing wins. Null without extra money or
 * beyond 100%; 0 when the fee alone makes repaying early no better than keeping the money. */
export function breakEven(input: LoanInput, extra: number, fee: Fee): number | null {
  if (extra <= 0) return null;
  const ahead = (y: number) => payEarly(input, extra, 0, fee, y).value! - payEarly(input, extra, 1, fee, y).value!;
  if (ahead(0) >= 0) return 0;
  let lo = 0, hi = 100;
  if (ahead(hi) < 0) return null;
  for (let i = 0; i < 40; i++) { const mid = (lo + hi) / 2; if (ahead(mid) >= 0) hi = mid; else lo = mid; }
  return hi;
}
