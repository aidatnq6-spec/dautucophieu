import { describe, expect, it } from "vitest";
import { HELD_MODES, heldMatch, inHeld } from "./held-filter";

describe("heldMatch", () => {
  it("keeps every ticker, the held ones or the others", () => {
    expect(HELD_MODES.map(([, label]) => label)).toEqual(["Tất cả", "Đang nắm", "Chưa nắm"]);
    expect([true, false].map((h) => heldMatch(h, "all"))).toEqual([true, true]);
    expect([true, false].map((h) => heldMatch(h, "held"))).toEqual([true, false]);
    expect([true, false].map((h) => heldMatch(h, "not_held"))).toEqual([false, true]);
  });
});

describe("inHeld", () => {
  it("narrows by the ledger's tickers, and keeps every ticker when the ledger could not be read", () => {
    expect(["MBB", "FPT"].filter((s) => inHeld(s, ["MBB"], "held"))).toEqual(["MBB"]);
    expect(["MBB", "FPT"].filter((s) => inHeld(s, ["MBB"], "not_held"))).toEqual(["FPT"]);
    expect(["MBB", "FPT"].filter((s) => inHeld(s, null, "held"))).toEqual(["MBB", "FPT"]);
  });
});
