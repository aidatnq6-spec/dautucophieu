import { expect, it } from "vitest";
import { nextSequence, sameLine } from "./transaction-form";

it("numbers a new line after the highest on its day, not after the count (a cancelled line leaves a gap)", () => {
  const events = [{ event_id: "a", type: "buy", effective_at: "2026-06-09", sequence: 1 }, { event_id: "b", type: "buy", effective_at: "2026-06-10", sequence: 0 }];
  expect(nextSequence(events, "2026-06-09")).toBe(2);
  expect(nextSequence(events, "2026-06-11")).toBe(0);
});

it("finds an active line that says the same thing as the new one", () => {
  const buy = { event_id: "a", type: "buy", effective_at: "2026-06-09", sequence: 0, security_id: "FPT", quantity: 100, price: "20000", fee: "30", tax: "0" };
  const deposit = { event_id: "d", type: "deposit", effective_at: "2026-06-09", sequence: 1, amount: "5000000" };
  const events = [buy, deposit];
  expect(sameLine(events, { ...buy, event_id: "b", sequence: 2, price: "20000.0", fee: "0" })?.event_id).toBe("a");  // fee and order may differ
  expect(sameLine(events, { ...deposit, event_id: "e", sequence: 3 })?.event_id).toBe("d");
  expect(sameLine(events, buy)).toBeUndefined();  // the line itself, sent again after a lost answer
  for (const change of [{ quantity: 200 }, { price: "20100" }, { effective_at: "2026-06-10" }, { type: "sell" }, { security_id: "HPG" }])
    expect(sameLine(events, { ...buy, event_id: "b", ...change })).toBeUndefined();
});
