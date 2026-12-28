import { describe, expect, it } from "vitest";
import { OVERLAY } from "./channel-overlay";
import { type Swings, levelText, levelsSummary, mergeOverlays, recordText, swingOverlay } from "./swing-marks";

const h = { n: 100, windows: 40, median: -0.005, usual: -0.0078, won: 0.5, usual_won: 0.5, gap: -0.0046, verdict: "none" as const };
const view: Swings = { symbol: "FPT", turn: 0.1, reason: null, bar: "2026-12-25", state: "down", since: "2026-11-02", below: null, above: { price: "120.00", state: "mixed" },
  pivots: [{ kind: "high", t: "2026-09-01", price: "130", known: "2026-09-10" }, { kind: "low", t: "2026-10-01", price: "105", known: "2026-10-09" }, { kind: "high", t: "2026-11-01", price: "120", known: "2026-11-09" }],
  record: { id: "dow_down", lesson: "Bài 02", scope: "stocks", expect: "worse", text: "x", h: { "20": h, "60": h }, verdict: "none" } };

describe("swing marks", () => {
  it("marks every turn and runs the last high and low to the last finished candle", () => {
    const o = swingOverlay(view);
    expect(o.markers.map((m) => [m.time, m.position])).toEqual([["2026-09-01", "aboveBar"], ["2026-10-01", "belowBar"], ["2026-11-01", "aboveBar"]]);
    expect(o.segments.map((s) => s.points)).toEqual([[{ t: "2026-11-01", p: 120 }, { t: "2026-12-25", p: 120 }], [{ t: "2026-10-01", p: 105 }, { t: "2026-12-25", p: 105 }]]);
  });
  it("puts two overlays' markers in time order, as the chart needs", () => {
    const other = { segments: [], markers: [{ time: "2026-10-15", position: "belowBar" as const, shape: "arrowUp" as const, color: OVERLAY.zone, text: "d1" }] };
    expect(mergeOverlays(other, swingOverlay(view))!.markers.map((m) => m.time)).toEqual(["2026-09-01", "2026-10-01", "2026-10-15", "2026-11-01"]);
    expect(mergeOverlays(null, null)).toBeNull();
  });
  it("says what a close past the level would do, and what the check found", () => {
    expect(levelText("above", view.above!)).toBe("Đóng cửa trên 120,00: chuyển sang lẫn lộn");
    expect(recordText(view)).toBe("Đã đo: 60 phiên sau khi cổ phiếu có xu hướng giảm, mức đứng giữa so với VN-Index là −0,5%, bình thường −0,7%. Không thấy khác biệt rõ.");
    expect(recordText({ ...view, record: null })).toBeNull();
  });
  it("names the closes that would change the trend in a few words", () => {
    const at = (price: string) => ({ price, state: null });
    expect([levelsSummary(at("13.26"), null), levelsSummary(at("13.26"), at("11")), levelsSummary(null, null)]).toEqual(["trên 13,26 thì đổi", "trên 13,26 hoặc dưới 11,00 thì đổi", "chưa có giá nào làm đổi ở phiên tới"]);
  });
});
