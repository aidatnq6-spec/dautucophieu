import { describe, expect, it } from "vitest";
import { HELD_MODES, heldMatch } from "./held-filter";

describe("heldMatch", () => {
  it("keeps every ticker, the held ones or the others", () => {
    expect(HELD_MODES.map(([, label]) => label)).toEqual(["Tất cả", "Đang nắm", "Chưa nắm"]);
    expect([true, false].map((h) => heldMatch(h, "all"))).toEqual([true, true]);
    expect([true, false].map((h) => heldMatch(h, "held"))).toEqual([true, false]);
    expect([true, false].map((h) => heldMatch(h, "not_held"))).toEqual([false, true]);
  });
});
