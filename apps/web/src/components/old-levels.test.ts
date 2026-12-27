import { describe, expect, it } from "vitest";
import { type Break, placeText } from "./old-levels";

const row: Break = { symbol: "FPT", kind: "high", how: "close", on: "2026-12-18", ago: 5, level: 120, level_on: "2026-09-06", volume_ratio: 2.5, close: 123, away: 0.025, holds: true };

describe("old levels", () => {
  it("says where the price is now, and when it has come back", () => {
    expect(placeText(row)).toBe("123,00, cao hơn mức cũ 2,5%");
    expect(placeText({ ...row, close: 118, away: -0.0167, holds: false })).toBe("118,00, thấp hơn mức cũ 1,6%, đã lùi về dưới");
    expect(placeText({ ...row, kind: "low", close: 121, away: 0.0083, holds: false })).toContain("đã hồi lên trên");
    expect(placeText({ ...row, how: "wick", close: 118, away: -0.0167, holds: false })).not.toContain("đã lùi");
  });
});
