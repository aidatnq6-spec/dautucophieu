import { describe, expect, it } from "vitest";
import { addRisk, lossPerShare, sharesWithin } from "./trade-risk";

describe("trade risk", () => {
  it("loses the way from the price to the level, and says nothing at or over the price", () => {
    expect(lossPerShare(100_000, "85.50")).toBe(14_500);
    expect(lossPerShare(100_000, "100")).toBeNull();
    expect(lossPerShare(100_000, "120")).toBeNull();
    expect(lossPerShare(100_000, "x")).toBeNull();
  });
  it("sets the holding's result at the level before and after a buy side by side", () => {
    const held = { quantity: 1000, average_cost: "80000" };
    expect(addRisk(held, { quantity: 500, price: 100_000 }, "90")).toEqual({ before: 10_000_000, after: 5_000_000, room: { shares: 1000, lots: 1000 } });
    expect(addRisk(held, { quantity: 500, price: 100_000 }, "75")).toEqual({ before: -5_000_000, after: -17_500_000, room: null });
  });
  it("rounds down to whole lots and never over the limit", () => {
    expect(sharesWithin(5_000_000, 14_500)).toEqual({ shares: 344, lots: 300 });
    expect(sharesWithin(1_450_000, 14_500)).toEqual({ shares: 100, lots: 100 });
    expect(sharesWithin(1_000_000, 14_500)).toEqual({ shares: 68, lots: 0 });
  });
});
