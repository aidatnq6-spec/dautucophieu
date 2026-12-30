import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { earlyText, type Pair, type Pairs, DivergenceLine, type Source, pairNotes, pairOverlay, pairShort, pairsOverlay } from "./price-divergence";

const low: Pair = { kind: "low", known: "2026-10-20", passed: null, passed_t: null, confirm: { t: "2026-08-31", on: "2026-09-03", price: "25.40" },
  points: [{ t: "2026-08-03", on: "2026-08-05", price: 21, value_t: "2026-08-10", value: -1.2 }, { t: "2026-10-05", on: "2026-10-07", price: 20.5, value_t: "2026-10-05", value: -0.7 }] };
const high: Pair = { ...low, kind: "high", points: [{ ...low.points[0], price: 60, value: 74.12 }, { ...low.points[1], price: 62, value: 66 }] };
const none = { high: null, low: null }, both = { macd: true, rsi: true };
const view = (over: Partial<Pairs>): Pairs => ({ symbol: "FPT", interval: "1W", index: false, reason: null, bar: "2026-10-23", last: "2026-10-19", macd: none, rsi: none, ...over });
const text = (data: Pairs, on = both) => renderToStaticMarkup(<DivergenceLine pairs={{ on, choose: () => {}, data, failed: false }} interval={data.interval} onAlert={() => {}} />).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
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
  it("tells hours on hourly candles, and what six months of them showed", () => {
    const hour: Pair = { kind: "low", known: "2026-12-29T10:00:00", passed: null, passed_t: null, confirm: { t: 1798200000, on: "2026-12-25T14:00:00", price: "25.40" },
      points: [{ t: 1798100000, on: "2026-12-24T09:00:00", price: 21, value_t: 1798100000, value: -1.2 }, { t: 1798500000, on: "2026-12-28T13:00:00", price: 20.5, value_t: 1798500000, value: -0.7 }] };
    const data = view({ interval: "1H", bar: "2026-12-29T14:00:00", last: 1798600000, macd: { high: null, low: hour } }), told = text(data);
    expect(told).toContain("đáy giá lúc 13:00 ngày 28/12/2026 (20,50) thấp hơn đáy lúc 09:00 ngày 24/12/2026 (21,00) mà MACD 1 giờ lại cao hơn");
    expect(told).toContain("chưa có nến nào đóng cửa trên mốc này");
    expect(told).toContain("Đã đo: phân kỳ MACD 1 giờ không khác lúc bình thường rõ, cả ở đỉnh lẫn đáy; mới đo được 6 tháng");
    expect(told).toContain("Vào sớm dễ bị quét lỗ: 51% trong 187 lần phân kỳ MACD 1 giờ ở đáy có đáy mới trước khi đóng cửa trên Confirm.");
    expect(noted(data)).toContain("đảo chiều 3,5%");
    expect(noted(data)).toMatch(/89 lần phân kỳ MACD 1 giờ ở đỉnh và 203 lần ở đáy.*29\/06\/2026.*chỉ thấy được khác biệt lớn/);
    expect(noted(data)).not.toMatch(/từ 2016|chưa có số đo/);
    expect(noted(view({ ...data, macd: none, rsi: { high: null, low: hour } }), "rsi")).toContain("77 lần phân kỳ RSI 1 giờ ở đỉnh và 173 lần ở đáy");
    const index = { ...data, index: true };
    expect(text(index)).toContain("chưa đo cho chỉ số");
    expect(text(index) + noted(index)).not.toMatch(/Vào sớm|203 lần/);
    expect(pairsOverlay(data, both)!.segments.find((s) => s.key === "div-low-confirm")!.points[1].t).toBe(1798600000);
  });
  it("says how often a new low or high came before Confirm, until it is passed (Elliott, Bài 17)", () => {
    expect(earlyText(["macd-week"], "low")).toBe("Vào sớm dễ bị quét lỗ: 43% trong 297 lần phân kỳ MACD tuần ở đáy có đáy mới trước khi đóng cửa trên Confirm.");
    expect(earlyText(["macd-day", "rsi-day"], "high")).toContain("43% trong 375 lần phân kỳ MACD ngày, 51% trong 368 lần phân kỳ RSI ngày ở đỉnh có đỉnh mới trước khi đóng cửa dưới Confirm");
    expect(text(view({ macd: { high: null, low }, rsi: { high: null, low } }))).toContain("43% trong 297 lần phân kỳ MACD tuần, 38% trong 143 lần phân kỳ RSI tuần");
    expect(text(view({ macd: { high: null, low: { ...low, passed: "2026-10-22", passed_t: "2026-10-19" } } }))).not.toContain("Vào sớm");
    expect(text(view({ index: true, macd: { high: null, low } }))).not.toContain("Vào sớm");
  });
  it("asks for the close above the high between two lows, beside what was measured, and offers no alert once passed", () => {
    const data = view({ macd: { high: null, low } });
    expect(text(data)).toContain("đáy giá ngày 07/10/2026 (20,50) thấp hơn đáy ngày 05/08/2026 (21,00) mà MACD tuần lại cao hơn (−1,20 rồi −0,70)");
    expect(text(data)).toMatch(/chưa có phiên nào đóng cửa trên mốc này\. Đặt cảnh báo/);
    expect(noted(data)).toContain("Đã đo 152 lần");
    expect(noted(data, "macd", { macd: false, rsi: true })).toBe("");  // hidden on the chart, so not told
    expect([pairShort(low), pairShort({ ...low, passed: "2026-10-22" })]).toEqual(["chưa vượt Confirm thì không khác thường", "tốt hơn thường sau 20 phiên"]);
    const passed = text(view({ macd: { high: null, low: { ...low, passed: "2026-10-22", passed_t: "2026-10-19" } } }));
    expect(passed).toContain("đóng cửa trên mốc này, lần đầu ngày 22/10/2026");
    expect(passed).not.toContain("Đặt cảnh báo");
  });
  it("tells MACD and RSI in one line, the Confirm level and its alert once", () => {
    const day = text(view({ interval: "1D", macd: { high: null, low }, rsi: { high: null, low: { ...low, points: [{ ...low.points[0], value: 16.7 }, { ...low.points[1], value: 20.1 }] } } }));
    expect(day).toContain("MACD và RSI, ở đáy · Confirm 25,40, chưa qua");
    expect(day).toContain("mà MACD ngày lại cao hơn (−1,20 rồi −0,70), RSI ngày lại cao hơn (16,7 rồi 20,1).");
    expect([day.split("Mốc Confirm").length, day.split("Đặt cảnh báo").length]).toEqual([2, 2]);
    expect(day).toContain("Đã đo: phân kỳ MACD, RSI ngày không khác ngày thường rõ");
  });
  it("tells highs and lows apart, and only what is drawn", () => {
    const day = view({ interval: "1D", macd: { high: null, low }, rsi: { high, low: null } });
    expect(text(day)).toContain("RSI, ở đỉnh · Confirm 25,40, chưa qua; MACD, ở đáy · Confirm 25,40, chưa qua");
    expect(text(day)).toContain("mà RSI ngày lại thấp hơn (74,1 rồi 66,0)");
    expect(text(day, { macd: false, rsi: true })).not.toContain("MACD");
    expect(text(day, { macd: false, rsi: false })).toBe("");
    expect(noted(day, "rsi")).toContain("Đã đo 372 lần");
    expect(noted(day)).toContain("Đã đo 373 lần");
  });
  it("names the weekly MACD record, which is clear, beside the one of RSI, which is not", () => {
    const week = text(view({ macd: { high: null, low }, rsi: { high: null, low } }));
    expect(week).toContain("MACD tuần ở đáy: chưa vượt Confirm thì không khác thường; phân kỳ RSI tuần không khác ngày thường rõ");
  });
  it("tells no record for an index, which was not measured, and says when there is none", () => {
    const index = view({ index: true, macd: { high: null, low } });
    expect(noted(index)).not.toContain("Đã đo 152");
    expect(text(index)).toContain("chưa đo cho chỉ số");
    expect(text(view({}))).toMatch(/không có ở MACD và RSI.*không có phân kỳ/);
    expect(text(view({}))).not.toContain("Đã đo");
  });
});
