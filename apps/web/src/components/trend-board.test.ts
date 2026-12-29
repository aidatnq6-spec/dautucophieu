import { describe, expect, it } from "vitest";
import { candleLook, hoursNote, periodStart } from "./trend-board";

it("keys a day's price to its week's Monday or its month's first day, like the weekly and monthly candles", () => {
  expect(periodStart("2026-10-30", "1W")).toBe("2026-10-26");  // a Friday
  expect(periodStart("2026-10-26", "1W")).toBe("2026-10-26");  // the Monday itself
  expect(periodStart("2026-11-01", "1W")).toBe("2026-10-26");  // a Sunday belongs to the week before
  expect(periodStart("2026-10-30", "1M")).toBe("2026-10-01");
  expect(periodStart("2026-10-30", "1D")).toBe("2026-10-30");
});

it("draws black and white candles without a red or green anywhere, and leaves the usual colours alone", () => {
  const c = { up: "#0a0", down: "#a00", ink: "#123" };
  const mono = candleLook(true, c);
  expect(Object.values(mono)).not.toContain(c.up);
  expect(Object.values(mono)).not.toContain(c.down);
  expect([mono.up, mono.down, mono.upEdge]).toEqual(["#ffffff", "#000000", c.ink]);
  expect(candleLook(false, c)).toMatchObject({ up: c.up, down: c.down, volUp: c.up, histDown: c.down });
});

describe("what the hourly source lacks", () => {
  const bars = [{ t: Date.UTC(2026, 5, 29, 9) / 1000 }, { t: Date.UTC(2026, 5, 29, 10) / 1000 }];
  it("names the first day held, and the days left out, the five newest at most", () => {
    expect(hoursNote(bars, [])).toContain("ở đây từ 29/06/2026");
    expect(hoursNote(bars, [])).not.toContain("Bỏ");
    expect(hoursNote(bars, ["2026-07-01"])).toContain("Bỏ 1 phiên có nến giờ không khớp nến ngày: 01/07/2026.");
    expect(hoursNote(bars, [1, 2, 3, 6, 7, 8].map((d) => `2026-07-0${d}`))).toContain("Bỏ 6 phiên có nến giờ không khớp nến ngày: 02/07/2026, 03/07/2026, 06/07/2026, 07/07/2026, 08/07/2026 và các phiên trước.");
    expect(hoursNote([], [])).toBe("");
  });
});
