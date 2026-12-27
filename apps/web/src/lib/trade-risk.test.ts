import { describe, expect, it } from "vitest";
import { lossPerShare, sharesWithin } from "./trade-risk";

describe("trade risk", () => {
  it("loses the way from the price to the level, and says nothing at or over the price", () => {
    expect(lossPerShare(100_000, "85.50")).toBe(14_500);
    expect(lossPerShare(100_000, "100")).toBeNull();
    expect(lossPerShare(100_000, "120")).toBeNull();
    expect(lossPerShare(100_000, "x")).toBeNull();
  });
  it("rounds down to whole lots and never over the limit", () => {
    expect(sharesWithin(5_000_000, 14_500)).toEqual({ shares: 344, lots: 300 });
    expect(sharesWithin(1_450_000, 14_500)).toEqual({ shares: 100, lots: 100 });
    expect(sharesWithin(1_000_000, 14_500)).toEqual({ shares: 68, lots: 0 });
  });
});
