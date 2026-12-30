import { describe, expect, it } from "vitest";
import { addRisk, lossPerShare, measuredReach, neededWins, rewardRisk, sharesWithin } from "./trade-risk";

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
  it("sets the gain to a target over the loss to a stop", () => {
    expect(rewardRisk(100_000, "112", "94")).toEqual({ gain: 0.12, loss: 0.06, ratio: 2 });
    expect(rewardRisk(100_000, "100", "94")).toBeNull();
    expect(rewardRisk(100_000, "112", "101")).toBeNull();
  });
  it("asks for fewer wins the higher the ratio", () => {
    expect([1, 3, 0.25].map(neededWins)).toEqual([0.5, 0.25, 0.8]);
  });
  it("reads the measured distances nearest to an order's, never between two, and nothing far from all of them", () => {
    expect(measuredReach(0.15, 0.07)).toEqual({ gain: 0.15, loss: 0.07, won: 38, lost: 56 });
    expect(measuredReach(0.16, 0.075)).toEqual({ gain: 0.15, loss: 0.07, won: 38, lost: 56 });
    expect(measuredReach(0.29, 0.145)).toEqual({ gain: 0.3, loss: 0.15, won: 28, lost: 40 });
    expect([measuredReach(0.02, 0.07), measuredReach(0.9, 0.07), measuredReach(0.15, 0.01), measuredReach(0.15, 0.4)]).toEqual([null, null, null, null]);
  });
  it("rounds down to whole lots and never over the limit", () => {
    expect(sharesWithin(5_000_000, 14_500)).toEqual({ shares: 344, lots: 300 });
    expect(sharesWithin(1_450_000, 14_500)).toEqual({ shares: 100, lots: 100 });
    expect(sharesWithin(1_000_000, 14_500)).toEqual({ shares: 68, lots: 0 });
  });
});
