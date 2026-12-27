import { describe, expect, it } from "vitest";
import { type Averages, averageOverlay, awayText, crossText } from "./average-lines";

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
});
