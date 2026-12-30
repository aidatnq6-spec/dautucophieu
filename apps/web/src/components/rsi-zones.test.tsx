import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { rsiLevels, rsiScale } from "./trend-board";
import { type RsiStory, RsiZones, type Strength, agreeRecord, awayText, outOfBand, rsiNotes, strengthText } from "./rsi-zones";

const frame = { rsi: 38.2, zone: "down" as const, bar: "2026-12-25", levels: [{ level: 20, price: null, away: null }, { level: 40, price: 51.3, away: 0.012 }, { level: 60, price: 58.1, away: 0.1461 }, { level: 80, price: 70, away: 0.3807 }] };
const story: RsiStory = { symbol: "FPT", index: false, reason: null, bar: "2026-12-25", close: 50.7, trend: "down", strength: { day: { rsi: 38.2, fast: 41.5, base: 48.3, side: "down", layers: "down", bar: "2026-12-25" }, week: null }, hours: { rsi: 38.2, bar: "2026-12-25", sessions: 125, since: "2026-06-29" }, frames: { day: frame, week: { ...frame, rsi: 47, zone: "both" }, month: null } };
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
  it("reads the four-hour RSI only while the daily one is between 40 and 60, and says it is not measured (Elliott, Bài 10)", () => {
    const middle = { ...story, frames: { ...story.frames, day: { ...frame, rsi: 52.3, zone: "both" as const } } };
    expect(text(story)).not.toContain("RSI 4 giờ");
    expect(text(middle)).toContain("RSI ngày đang ở vùng giữa nên bài xem thêm khung nhỏ hơn: RSI 4 giờ 38,2 (phiên 25/12/2026), dưới 40, bài coi là RSI ngày sắp rời vùng giữa để đi xuống. Chưa đo: kho nến giờ mới có 125 phiên, từ 29/06/2026.");
    expect(text({ ...middle, hours: { ...story.hours!, rsi: 40 } })).toContain("RSI 4 giờ 40,0 (phiên 25/12/2026), chưa dưới 40, bài coi là vẫn trong vùng giữa.");
    expect(text({ ...middle, hours: null })).toContain("chưa có đủ nến giờ của mã này để tính RSI 4 giờ.");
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
  it("says whether RSI over its own MA9 and EMA45 and the averages of the price agree (Elliott, Bài 22)", () => {
    const s = (side: Strength["side"], layers: Strength["layers"]) => strengthText({ rsi: 62, fast: 58.4, base: 54, side, layers, bar: "2026-12-25" }).split("; ")[1];
    expect(strengthText({ rsi: 62, fast: 58.4, base: 54, side: "up", layers: "up", bar: "2026-12-25" })).toBe("RSI 62,0, MA9 58,4, EMA45 54,0; đồng thuận tăng");
    expect([s("down", "down"), s("up", null), s(null, "down"), s("up", "down"), s(null, null)])
      .toEqual(["đồng thuận giảm", "RSI xếp lớp tăng, giá chưa xếp lớp", "giá xếp lớp giảm, RSI chưa xếp lớp", "RSI xếp lớp tăng, giá xếp lớp giảm: ngược chiều", "giá và RSI đều chưa xếp lớp"]);
  });
  it("puts the measured record beside an agreement, never for an index", () => {
    expect(text(story)).toContain("Cường độ khung ngày: RSI 38,2, MA9 41,5, EMA45 48,3; đồng thuận giảm. Đã đo: kém thường 0,8 điểm %");
    expect(text(story)).toContain("Cường độ khung tuần: chưa đủ nến cho EMA45 của RSI.");
    expect(text({ ...story, index: true })).not.toContain("Đã đo: kém thường");
    expect(agreeRecord("week", "up")).toContain("không hơn thường rõ");
    expect(renderToStaticMarkup(<>{rsiNotes(story)}</>)).toContain("RSI trên MA9, MA9 trên EMA45");
  });
  it("greys only a ticker's daily closes past the 7% band", () => {
    expect([outOfBand("day", false, 0.071), outOfBand("day", false, -0.07), outOfBand("week", false, 0.2), outOfBand("day", true, 0.2)]).toEqual([true, false, false, false]);
    expect(awayText(-0.031)).toBe("−3,1%");
  });
});
