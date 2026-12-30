import { describe, expect, it } from "vitest";
import { type Averages, averageOverlay, awayText, crossText, sides } from "./average-lines";

const line = (n: number, points: number, away: number | null) => ({ n, points: Array.from({ length: points }, (_, i) => ({ t: `2026-12-${10 + i}`, p: 100 })), now: away === null ? null : 100, away });
const view: Averages = { symbol: "FPT", frame: "1D", reason: null, bar: "2026-12-25", close: 96, lines: [line(20, 3, -0.04), line(50, 2, 0.021), line(200, 0, null)], state: null, since: null,
  cross: { kind: "down", on: "2026-09-07" }, record: null };

describe("average lines", () => {
  it("draws only the averages that have closes enough", () => {
    expect(averageOverlay(view).segments.map((s) => [s.key, s.points.length])).toEqual([["ma-20", 3], ["ma-50", 2]]);
  });
  it("says how far the price is, and that a short history has no average", () => {
    expect(view.lines.map(awayText)).toEqual(["MA20 100,00: giá thấp hơn 4,0%", "MA50 100,00: giá cao hơn 2,1%", "MA200: chưa đủ 200 nến"]);
    expect(crossText(view.cross!)).toBe("MA50 cắt xuống dưới MA200 ngày 07/09/2026 và vẫn ở dưới đến nay.");
  });
  it("tells the hour of a cross on hourly candles", () => {
    expect(crossText({ kind: "up", on: "2026-12-25T14:00:00" })).toBe("MA50 cắt lên trên MA200 lúc 14:00 ngày 25/12/2026 và vẫn ở trên đến nay.");
  });
  it("groups the averages by the side the price is on", () => {
    const line = (n: number, away: number | null) => ({ n, points: [], now: away === null ? null : 10, away });
    expect(sides([line(20, 0.1), line(50, -0.1), line(200, -0.2)])).toEqual([["giá trên", [20]], ["giá dưới", [50, 200]]]);
    expect(sides([line(20, 0), line(200, null)])).toEqual([["giá đúng ở", [20]], ["chưa đủ nến cho", [200]]]);
  });
});
