import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { rsiLevels, rsiScale } from "./trend-board";
import { type RsiStory, RsiZones, awayText, outOfBand, rsiNotes } from "./rsi-zones";

const frame = { rsi: 38.2, zone: "down" as const, bar: "2026-12-25", levels: [{ level: 20, price: null, away: null }, { level: 40, price: 51.3, away: 0.012 }, { level: 60, price: 58.1, away: 0.1461 }, { level: 80, price: 70, away: 0.3807 }] };
const story: RsiStory = { symbol: "FPT", index: false, reason: null, bar: "2026-12-25", close: 50.7, trend: "down", frames: { day: frame, week: { ...frame, rsi: 47, zone: "both" }, month: null }, divergence: null };
const text = (d: RsiStory) => renderToStaticMarkup(<RsiZones rsi={{ data: d, failed: false }} />).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");

describe("RSI theo bài", () => {
  it("names the zone by frame and says when a frame is too short", () => {
    const seen = text(story);
    expect(seen).toContain("Tháng: chưa đủ nến");
    expect(seen).toContain("Khung ngày: RSI 38,2, vùng 20 đến 40 (chỉ thuộc vùng giảm của bài).");
    expect(seen).toContain("Khung tuần: RSI 47,0, vùng 40 đến 60 (thuộc cả vùng tăng và vùng giảm của bài).");
    expect(seen).toContain("MA50 đang dưới MA200");
  });
  it("tells the closes with how far they are, a dash where none does it, and the measured record beside them", () => {
    const seen = text(story);
    expect(seen).toContain("51,30 +1,2%");
    expect(seen).toContain("20 — — —");
    expect(seen).toContain("không phải dự báo");
    expect(seen).toContain("mốc 40 và mức từ 80 không khác thường rõ");
    expect(renderToStaticMarkup(<>{rsiNotes(story)}</>)).toContain("Mốc 40 không đặc biệt");
  });
  it("draws the lesson's pair for the trend, and 70 and 30 with labels only when no trend is known", () => {
    const labelled = (t: "up" | "down" | null) => rsiLevels(t).filter((l) => l.main).map((l) => l.level);
    expect([labelled("up"), labelled("down"), labelled(null)]).toEqual([[80, 40], [60, 20], [70, 30]]);
    expect(rsiLevels("up").map((l) => l.level)).toEqual([80, 40, 70, 30]);
  });
  it("keeps the RSI pane at 0 to 100, so every level is in sight whatever the data shown", () => {
    const { minValue, maxValue } = rsiScale().priceRange;
    expect([minValue, maxValue]).toEqual([0, 100]);
  });
  it("greys only a ticker's daily closes past the 7% band", () => {
    expect([outOfBand("day", false, 0.071), outOfBand("day", false, -0.07), outOfBand("week", false, 0.2), outOfBand("day", true, 0.2)]).toEqual([true, false, false, false]);
    expect(awayText(-0.031)).toBe("−3,1%");
  });
});
