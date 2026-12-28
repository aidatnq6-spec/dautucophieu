import { describe, expect, it } from "vitest";
import { type HingeView, hingeOverlay, hingeRecord, hingeSummary, hingeText } from "./hinge-candle";
import { mergeOverlays } from "./swing-marks";

const view: HingeView = { symbol: "FPT", index: false, reason: null, bar: "2026-12-21", close: 100, hinge: { state: "inside", from: "2026-11-16", high: 106, low: 96, range: 0.1042, weeks: 5, out: null } };
const up: HingeView = { ...view, hinge: { ...view.hinge!, state: "up", out: "2026-12-14", weeks: 3 } };

describe("the weekly hinge", () => {
  it("tells the range and the weeks inside, or the week that left it", () => {
    expect(hingeText(view)).toBe("FPT đã 5 tuần nằm trong vùng 96,00 đến 106,00 (rộng 10,4%) của nến tuần 16/11/2026. Giá đóng cửa tuần gần nhất: 100,00.");
    expect(hingeText(up)).toBe("FPT đóng cửa vượt lên trên vùng 96,00 đến 106,00 (rộng 10,4%) của nến tuần 16/11/2026 ở tuần 14/12/2026, sau 3 tuần nằm trong.");
    expect(hingeText({ ...view, hinge: null })).toContain("Không có nến bản lề");
  });
  it("sums it up in a line", () => {
    expect(hingeSummary(view)).toBe("trong vùng 96,00 đến 106,00, đã 5 tuần");
    expect(hingeSummary(up)).toBe("vượt lên trên vùng 96,00 đến 106,00 ở tuần 14/12/2026");
    expect(hingeSummary({ ...view, hinge: { ...up.hinge!, state: "down" } })).toBe("xuống dưới vùng 96,00 đến 106,00 ở tuần 14/12/2026");
    expect(hingeSummary({ ...view, hinge: null })).toBe("không có");
  });
  it("says a break up did worse than usual, and gives an index no record measured on stocks", () => {
    expect(hingeRecord(up)).toContain("kém ngày thường khoảng 1,8 điểm %");
    expect(hingeRecord({ ...up, index: true })).toBeNull();
    expect(hingeRecord({ ...view, hinge: null })).toBeNull();
  });
  it("shades the range to the last finished week or to the week that left it, and survives a merge", () => {
    expect(hingeOverlay(view)!.bands![0]).toMatchObject({ from: "2026-11-16", to: "2026-12-21", low: 96, high: 106 });
    expect(hingeOverlay(up)!.bands![0].to).toBe("2026-12-14");
    expect(hingeOverlay({ ...view, hinge: null })).toBeNull();
    expect(mergeOverlays({ segments: [], markers: [] }, hingeOverlay(view))!.bands).toHaveLength(1);
  });
});
