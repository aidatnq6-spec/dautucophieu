import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { MacdDivergence, type MacdPairs, type WeekPair, macdPairNotes, macdPairOverlay, pairShort } from "./macd-divergence";

const low: WeekPair = { kind: "low", known: "2026-10-20", passed: null, passed_t: null, confirm: { t: "2026-08-31", on: "2026-09-03", price: "25.40" },
  points: [{ t: "2026-08-03", on: "2026-08-05", price: 21, value_t: "2026-08-10", value: -1.2 }, { t: "2026-10-05", on: "2026-10-07", price: 20.5, value_t: "2026-10-05", value: -0.7 }] };
const view = (over: Partial<MacdPairs>): MacdPairs => ({ symbol: "FPT", index: false, reason: null, bar: "2026-10-23", week: "2026-10-19", high: null, low: null, ...over });
const text = (data: MacdPairs) => renderToStaticMarkup(<MacdDivergence pairs={{ on: true, choose: () => {}, data, failed: false }} onAlert={() => {}} />).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");

const noted = (data: MacdPairs, on = true) => renderToStaticMarkup(<>{macdPairNotes({ data, on })}</>);

describe("Phân kỳ MACD tuần", () => {
  it("joins the prices, the MACD troughs on their own pane, and carries the level to the last week or to the week it was passed", () => {
    const [price, macd, confirm] = macdPairOverlay(low, "2026-10-19").segments;
    expect([price.pane, macd.pane, macd.points[1]]).toEqual([undefined, 1, { t: "2026-10-05", p: -0.7 }]);
    expect(confirm.points[1].t).toBe("2026-10-19");
    expect(macdPairOverlay({ ...low, passed: "2026-10-14", passed_t: "2026-10-12" }, "2026-10-19").segments[2].points[1].t).toBe("2026-10-12");
    expect(macdPairOverlay({ ...low, passed: "2026-09-04", passed_t: "2026-08-31" }, "2026-10-19").segments).toHaveLength(2);  // the same week: no line
  });
  it("asks for the close above the high between two lows, beside what was measured, and offers no alert once passed", () => {
    expect(text(view({ low }))).toContain("đáy giá ngày 07/10/2026 (20,50) thấp hơn đáy ngày 05/08/2026 (21,00) mà MACD tuần lại cao hơn (−1,20 rồi −0,70)");
    expect(text(view({ low }))).toMatch(/chưa có phiên nào đóng cửa trên mốc này\. Đặt cảnh báo/);
    expect(noted(view({ low }))).toContain("Đã đo 152 lần");
    expect(noted(view({ low }), false)).toBe("");  // hidden on the chart, so not told
    expect([pairShort(low), pairShort({ ...low, passed: "2026-10-22" })]).toEqual(["chưa vượt Confirm thì không khác thường", "tốt hơn thường sau 20 phiên"]);
    const passed = text(view({ low: { ...low, passed: "2026-10-22", passed_t: "2026-10-19" } }));
    expect(passed).toContain("đóng cửa trên mốc này, lần đầu ngày 22/10/2026");
    expect(passed).not.toContain("Đặt cảnh báo");
  });
  it("tells no record for an index, which was not measured, and says when there is none", () => {
    expect(noted(view({ index: true, low }))).not.toContain("Đã đo 152");
    expect(text(view({ index: true, low }))).toContain("chưa đo cho chỉ số");
    expect(text(view({}))).toContain("không có phân kỳ");
  });
});
