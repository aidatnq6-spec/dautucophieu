import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { type Pair, type Pairs, PriceDivergence, type Source, pairNotes, pairOverlay, pairShort, pairsOverlay } from "./price-divergence";

const low: Pair = { kind: "low", known: "2026-10-20", passed: null, passed_t: null, confirm: { t: "2026-08-31", on: "2026-09-03", price: "25.40" },
  points: [{ t: "2026-08-03", on: "2026-08-05", price: 21, value_t: "2026-08-10", value: -1.2 }, { t: "2026-10-05", on: "2026-10-07", price: 20.5, value_t: "2026-10-05", value: -0.7 }] };
const high: Pair = { ...low, kind: "high", points: [{ ...low.points[0], price: 60, value: 74.12 }, { ...low.points[1], price: 62, value: 66 }] };
const none = { high: null, low: null }, both = { macd: true, rsi: true };
const view = (over: Partial<Pairs>): Pairs => ({ symbol: "FPT", interval: "1W", index: false, reason: null, bar: "2026-10-23", last: "2026-10-19", macd: none, rsi: none, ...over });
const text = (data: Pairs, source: Source = "macd") => renderToStaticMarkup(<PriceDivergence pairs={{ on: both, choose: () => {}, data, failed: false }} source={source} interval={data.interval} onAlert={() => {}} />).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
const noted = (data: Pairs, source: Source = "macd", on = both) => renderToStaticMarkup(<>{pairNotes({ data, on }, source)}</>);

describe("Phân kỳ MACD, RSI", () => {
  it("joins the prices, the line's peaks on their own pane, and carries the level to the last bar or to the bar it was passed", () => {
    const [price, macd, confirm] = pairOverlay(low, "macd", "2026-10-19").segments;
    expect([price.pane, macd.pane, macd.points[1]]).toEqual([undefined, 1, { t: "2026-10-05", p: -0.7 }]);
    expect(confirm.points[1].t).toBe("2026-10-19");
    expect(pairOverlay(high, "rsi", "2026-10-19").segments[1]).toMatchObject({ pane: 2, points: [{ t: "2026-08-10", p: 74.12 }, { t: "2026-10-05", p: 66 }] });
    expect(pairOverlay({ ...low, passed: "2026-10-14", passed_t: "2026-10-12" }, "macd", "2026-10-19").segments[2].points[1].t).toBe("2026-10-12");
    expect(pairOverlay({ ...low, passed: "2026-09-04", passed_t: "2026-08-31" }, "macd", "2026-10-19").segments).toHaveLength(2);  // the same week: no line
  });
  it("draws the price and Confirm lines once when MACD and RSI part from the same lows", () => {
    const data = view({ macd: { high: null, low }, rsi: { high: null, low } });
    expect(pairsOverlay(data, both)!.segments.map((s) => s.key).sort()).toEqual(["div-low-confirm", "div-low-macd", "div-low-price", "div-low-rsi"]);
    expect(pairsOverlay(data, { macd: false, rsi: true })!.segments).toHaveLength(3);
    expect([pairsOverlay(data, { macd: false, rsi: false }), pairsOverlay(view({}), both), pairsOverlay(null, both)]).toEqual([null, null, null]);
  });
  it("asks for the close above the high between two lows, beside what was measured, and offers no alert once passed", () => {
    const data = view({ macd: { high: null, low } });
    expect(text(data)).toContain("đáy giá ngày 07/10/2026 (20,50) thấp hơn đáy ngày 05/08/2026 (21,00) mà MACD tuần lại cao hơn (−1,20 rồi −0,70)");
    expect(text(data)).toMatch(/chưa có phiên nào đóng cửa trên mốc này\. Đặt cảnh báo/);
    expect(noted(data)).toContain("Đã đo 152 lần");
    expect(noted(data, "macd", { macd: false, rsi: true })).toBe("");  // hidden on the chart, so not told
    expect([pairShort(low, "macd-week"), pairShort({ ...low, passed: "2026-10-22" }, "macd-week")]).toEqual(["chưa vượt Confirm thì không khác thường", "tốt hơn thường sau 20 phiên"]);
    const passed = text(view({ macd: { high: null, low: { ...low, passed: "2026-10-22", passed_t: "2026-10-19" } } }));
    expect(passed).toContain("đóng cửa trên mốc này, lần đầu ngày 22/10/2026");
    expect(passed).not.toContain("Đặt cảnh báo");
  });
  it("says of daily MACD and of RSI that nothing clear was measured", () => {
    const day = view({ interval: "1D", macd: { high: null, low }, rsi: { high, low: null } });
    expect(text(day, "rsi")).toContain("mà RSI ngày lại thấp hơn (74,1 rồi 66,0)");
    expect(text(day, "rsi")).toContain("phân kỳ RSI ngày không khác ngày thường rõ");
    expect(text(day)).toContain("phân kỳ MACD ngày không khác ngày thường rõ");
    expect(noted(day, "rsi")).toContain("Đã đo 372 lần");
    expect(noted(day)).toContain("Đã đo 373 lần");
  });
  it("tells no record for an index, which was not measured, and says when there is none", () => {
    const index = view({ index: true, macd: { high: null, low } });
    expect(noted(index)).not.toContain("Đã đo 152");
    expect(text(index)).toContain("chưa đo cho chỉ số");
    expect(text(view({}), "rsi")).toContain("không có phân kỳ");
  });
});
