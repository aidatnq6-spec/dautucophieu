import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { type Break, breakRecord, breakText, hotText, middleText, overText, type Channel20, DonchianChannel, type DonchianView, type Middle, donchianNotes, donchianOverlay, donchianSummary, levelText, outText, shownFrom, sizeText } from "./donchian-channel";

const line = (p: number) => [{ t: "2026-12-14", p }, { t: "2026-12-21", p }];
const channel: Channel20 = { upper: 60, middle: 55, lower: 50, width: 0.2, narrower: 0.12, size: "narrow", out: null, out_size: null, lines: { upper: line(60), middle: line(55), lower: line(50) } };
const view: DonchianView = { symbol: "FPT", index: false, frame: "1W", reason: null, bar: "2026-12-21", close: 58, channel, level: null, break: null, middle: null };
const text = (data: DonchianView) => renderToStaticMarkup(<DonchianChannel donchian={{ frame: data.frame, on: true, choose: () => {}, data, failed: false }} />).replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");

const noted = (data: DonchianView) => renderToStaticMarkup(<>{donchianNotes(data)}</>);

describe("Kênh Donchian 20 tuần", () => {
  it("draws three lines, the middle one dashed", () => {
    expect(donchianOverlay(view)!.segments.map((s) => [s.key, s.style])).toEqual([["dc-upper", 0], ["dc-middle", 2], ["dc-lower", 0]]);
    expect(donchianOverlay({ ...view, channel: null })).toBeNull();
  });
  it("says how wide the channel is, or that two years are not there yet", () => {
    expect(sizeText(channel, "1W")).toBe("Kênh đang hẹp: 12% số tuần trong 2 năm trước có kênh hẹp hơn.");
    expect(sizeText({ ...channel, narrower: null, size: null }, "1W")).toContain("Chưa đủ 2 năm");
  });
  it("says when the newest week closed past the channel before it", () => {
    expect(outText(channel, "1W")).toBeNull();
    expect(outText({ ...channel, out: "up", out_size: "narrow" }, "1W")).toBe("Tuần gần nhất đóng cửa trên cạnh trên của 20 tuần trước đó, lúc ấy kênh hẹp.");
    expect(outText({ ...channel, out: "down", out_size: "wide" }, "1W")).toBe("Tuần gần nhất đóng cửa dưới cạnh dưới của 20 tuần trước đó.");
  });
  it("sums the channel up in a line: its edges, its size, and a close past it", () => {
    expect(donchianSummary(channel, "1W")).toBe("50,00 đến 60,00 · đang hẹp");
    expect(donchianSummary({ ...channel, size: "wide", out: "down", out_size: "wide" }, "1W")).toBe("50,00 đến 60,00 · đang rộng · tuần gần nhất dưới cạnh dưới");
    expect(donchianSummary({ ...channel, size: null, narrower: null, out: "up" }, "1W")).toBe("50,00 đến 60,00 · tuần gần nhất trên cạnh trên");
    expect(text(view)).toContain("đường giữa 55,00");  // nothing is dropped, only folded
  });
  it("is gone with its drawing when switched off", () => {
    expect(renderToStaticMarkup(<DonchianChannel donchian={{ frame: "1W", on: false, choose: () => {}, data: view, failed: false }} />)).toBe("");
  });
  it("warns that the middle line is no support, and tells no stock record for an index", () => {
    expect(noted(view)).toContain("Đường giữa không phải chỗ đỡ");
    expect(text(view)).toContain("đường giữa không phải chỗ đỡ");  // the conclusion stays beside the channel, the numbers do not
    expect(text(view)).not.toContain("2.862");
    expect(text({ ...view, index: true }) + noted({ ...view, index: true })).not.toContain("chỗ đỡ");
    expect(text({ ...view, channel: null })).toContain("Chưa đủ 20 tuần");
  });
});

describe("Kênh Donchian 20 phiên, the daily chart (29/12/2026)", () => {
  const day: DonchianView = { ...view, frame: "1D", channel: { ...channel, out: "up", out_size: "narrow" } };
  it("speaks of sessions and a year", () => {
    expect(sizeText(channel, "1D")).toBe("Kênh đang hẹp: 12% số phiên trong 250 phiên trước có kênh hẹp hơn.");
    expect(sizeText({ ...channel, narrower: null, size: null }, "1D")).toContain("Chưa đủ 250 phiên");
    expect(outText(day.channel!, "1D")).toBe("Phiên gần nhất đóng cửa trên cạnh trên của 20 phiên trước đó, lúc ấy kênh hẹp.");
    expect(donchianSummary(day.channel!, "1D")).toBe("50,00 đến 60,00 · đang hẹp · phiên gần nhất trên cạnh trên");
    expect(text({ ...day, channel: null })).toContain("Chưa đủ 20 phiên đã xong");
  });
  it("tells its own record, the opposite of the weekly one, and none for an index", () => {
    expect(text(day)).toContain("vượt kênh hẹp ở khung ngày thì kém hơn thường");
    expect(text(day)).not.toContain("tốt hơn thường");
    expect(noted(day)).toContain("1.149 lần");
    expect(noted(day)).not.toContain("279 lần");
    expect(noted(view)).not.toContain("1.149");
    expect(text({ ...day, index: true }) + noted({ ...day, index: true })).not.toContain("kém hơn thường");
  });
  it("starts hidden, while the weekly one starts shown", () => {
    expect([shownFrom(null, "1D"), shownFrom("1", "1D"), shownFrom(null, "1W"), shownFrom("0", "1W")]).toEqual([false, true, true, false]);
  });
});

describe("Sau khi vượt cạnh kênh, the daily chart (Elliott, Bài 14, 30/12/2026)", () => {
  const up: Break = { way: "up", on: "2026-12-18", ago: 4, edge: 59, level: 12, body: "big", back: null, inside: false, hot: false, rsi: 62 };
  const day: DonchianView = { ...view, frame: "1D", level: { upper: 1, lower: 14 }, break: up };
  it("tells the break, its candle, how long the edge had stood and where the price is now", () => {
    expect(breakText(up)).toBe("Phiên 18/12/2026 đóng cửa trên cạnh trên 59,00, lần đầu trong 20 phiên, thân nến lớn; cạnh đó đã nằm ngang 12 phiên. Từ đó chưa phiên nào đóng cửa lại dưới mức này.");
    expect(breakText({ ...up, ago: 0 })).toMatch(/12 phiên\. Đó là phiên gần nhất\.$/);
    expect(breakText({ ...up, level: 3, body: "small", back: "2026-12-21", inside: true })).toBe("Phiên 18/12/2026 đóng cửa trên cạnh trên 59,00, lần đầu trong 20 phiên, thân nến không lớn. Ngày 21/12/2026 đã đóng cửa lại dưới mức này, nay vẫn ở dưới.");
    expect(breakText({ ...up, body: null, back: "2026-12-21" })).toContain("lần đầu trong 20 phiên; cạnh đó đã nằm ngang 12 phiên. Ngày 21/12/2026 đã đóng cửa lại dưới mức này, nay lại ở trên.");
    expect(breakText({ ...up, way: "down", back: "2026-12-21", inside: true })).toContain("đóng cửa dưới cạnh dưới 59,00");
    expect(breakText({ ...up, way: "down", back: "2026-12-21", inside: true })).toContain("đóng cửa lại trên mức này, nay vẫn ở trên.");
  });
  it("tells how often a break like it came back, by its candle", () => {
    expect(breakRecord(up)).toContain("57% trong 1.824 lần");
    expect(breakRecord({ ...up, body: "small" })).toContain("71% trong 808 lần");
    expect(breakRecord({ ...up, body: null })).toContain("61% trong 2.632 lần");
    expect(breakRecord({ ...up, way: "down" })).toContain("61% trong 1.812 lần");
  });
  it("names an edge that has stood ten sessions, and no shorter one", () => {
    expect(levelText({ upper: 1, lower: 14 })).toBe("Cạnh dưới đã nằm ngang 14 phiên.");
    expect(levelText({ upper: 10, lower: 14 })).toBe("Cạnh trên đã nằm ngang 10 phiên, cạnh dưới 14 phiên.");
    expect(levelText({ upper: 9, lower: 2 })).toBeNull();
    expect(levelText(null)).toBeNull();
  });
  it("stands in the daily box and its summary, with no record for an index", () => {
    expect(text(day)).toContain("Phiên 18/12/2026 đóng cửa trên cạnh trên");
    expect(text(day)).toContain("57% trong 1.824 lần");
    expect(text(day)).toContain("Cạnh dưới đã nằm ngang 14 phiên.");
    expect(text({ ...day, break: { ...up, back: "2026-12-21", inside: true } })).toContain("vượt cạnh trên 18/12, nay đã về dưới");
    expect(text({ ...day, index: true })).toContain("Phiên 18/12/2026");
    expect(text({ ...day, index: true })).not.toContain("1.824");
    expect(noted(day)).toContain("nến thân lớn vượt cạnh nằm ngang");
    expect(noted(view)).not.toContain("318 lần");
  });
  const week: DonchianView = { ...view, level: { upper: 4, lower: 3 }, break: { ...up, on: "2026-12-07", ago: 2, level: 5 } };
  it("tells the weekly break by weeks, named by their Monday", () => {
    expect(breakText(week.break!, "1W")).toBe("Tuần bắt đầu 07/12/2026 đóng cửa trên cạnh trên 59,00, lần đầu trong 20 tuần, thân nến lớn; cạnh đó đã nằm ngang 5 tuần. Từ đó chưa tuần nào đóng cửa lại dưới mức này.");
    expect(breakText({ ...week.break!, ago: 0, level: 3 }, "1W")).toMatch(/thân nến lớn\. Đó là tuần gần nhất\.$/);
    expect(breakText({ ...week.break!, back: "2026-12-14", inside: true }, "1W")).toContain("Tuần bắt đầu 14/12/2026 đã đóng cửa lại dưới mức này, nay vẫn ở dưới.");
    expect(levelText(week.level, "1W")).toBe("Cạnh trên đã nằm ngang 4 tuần.");
  });
  it("says an overbought other frame is no reason to doubt the break, only while it was so (Elliott, Bài 16)", () => {
    expect([hotText(up), hotText({ ...up, hot: null }), hotText({ ...up, way: "down", hot: true })]).toEqual([null, null, null]);
    expect(hotText({ ...up, hot: true })).toContain("53% trong 317 lần, còn khi không quá mua là 63% trong 2.315 lần");
    expect(hotText({ ...up, hot: true }, "1W")).toContain("57% trong 270 lần, còn khi không quá mua là 56% trong 291 lần");
    expect(text({ ...day, break: { ...up, hot: true } })).toContain("Stochastic tuần");
    expect(text({ ...week, break: { ...week.break!, hot: true } })).toContain("Stochastic ngày");
    expect(text(day)).not.toContain("quá mua");
    expect(text({ ...day, index: true, break: { ...up, hot: true } })).not.toContain("quá mua");
  });
  it("tells a big candle over a flat edge while RSI is overbought, and not to mix it with an old high (Chuyên đề Donchian)", () => {
    const trap = { ...up, rsi: 74 };
    expect(overText(up)).toBe("RSI hôm đó là 62.");
    expect(overText({ ...trap, level: 9 })).toBe("RSI hôm đó là 74.");
    expect(overText({ ...trap, body: "small" })).toBe("RSI hôm đó là 74.");
    expect(overText({ ...trap, way: "down" })).toBe("RSI hôm đó là 74.");
    expect([overText({ ...up, rsi: null }), overText({ ...up, rsi: null }, "1W")]).toEqual([null, null]);
    expect(overText(trap)).toMatch(/^RSI hôm đó là 74\. .*đừng mua.*3,\d điểm %.*20 phiên.*Đừng nhầm với vượt đỉnh cũ/);
    expect(text({ ...day, break: { ...trap, hot: true } })).toContain("Đừng nhầm với vượt đỉnh cũ");
    expect(text({ ...day, break: { ...trap, hot: true } })).not.toContain("Đây không phải lý do để bỏ qua");
    expect(text({ ...day, index: true, break: trap })).toContain("RSI hôm đó là 74.");
    expect(text({ ...day, index: true, break: trap })).not.toContain("đừng mua");
    expect(text({ ...day, break: trap })).toContain("RSI 74 lúc vượt cạnh ngang: kém hơn thường");
    expect(noted(day)).toContain("44% trong 80 lần");
  });
  it("tells a close across the middle line with the share measured, not the lesson's 99% (Chuyên đề Donchian)", () => {
    const down: Middle = { way: "down", on: "2026-12-24", ago: 1, middle: 55, upper: 60, lower: 50 };
    expect(middleText(down)).toMatch(/^Phiên 24\/12\/2026 đóng cửa dưới đường giữa 55,00\. Bài nói 99%.*cạnh dưới 50,00.*56% trong 7\.317 lần.*59%/);
    expect(middleText({ ...down, way: "up" })).toMatch(/đóng cửa trên đường giữa 55,00\. .*cạnh trên 60,00.*65% trong 7\.433 lần.*65%/);
    expect(middleText(down, "1D", true)).toBe("Phiên 24/12/2026 đóng cửa dưới đường giữa 55,00.");
    expect(text({ ...day, middle: down })).toContain("56% trong 7.317 lần");
    expect(text(day)).not.toContain("99%");
  });
  it("says weekly overbought is no reason to stay out, unlike the daily one, on few cases (Chuyên đề Donchian)", () => {
    const hot: Break = { ...week.break!, rsi: 72 };
    expect(overText(hot, "1W")).toMatch(/^RSI tuần đó là 72\. .*không phải lý do để tránh.*25 lần.*không phải lý do để mua.*khung Ngày thì ngược lại/);
    for (const other of [{ ...hot, rsi: 69 }, { ...hot, level: 3 }, { ...hot, body: "small" as const }, { ...hot, way: "down" as const }]) expect(overText(other, "1W")).toBe(`RSI tuần đó là ${other.rsi}.`);
    expect(overText(hot, "1W", true)).toBe("RSI tuần đó là 72.");
    expect(text({ ...week, break: hot })).not.toContain("đừng mua");
    expect(text({ ...week, break: hot })).not.toContain("kém hơn thường");
    const under: Middle = { way: "down", on: "2026-12-14", ago: 1, middle: 55, upper: 60, lower: 50 };
    expect(middleText(under, "1W")).toMatch(/^Tuần bắt đầu 14\/12\/2026 đóng cửa dưới đường giữa 55,00\. Bài nói 99%.*cạnh dưới 50,00.*52% trong 1\.968 lần.*cũng cho 52%/);
    expect(middleText({ ...under, way: "up" }, "1W")).toMatch(/cạnh trên 60,00.*66% trong 1\.939 lần.*cũng cho 69%/);
    expect(text({ ...week, middle: under })).toContain("52% trong 1.968 lần");
  });
  it("uses the weekly record, never the daily one", () => {
    expect(breakRecord(week.break!, "1W")).toContain("57% trong 396 lần đóng cửa lại dưới mức cũ trong 10 tuần sau");
    expect(breakRecord({ ...week.break!, way: "down", body: "small" }, "1W")).toContain("79% trong 126 lần");
    expect(text(week)).toContain("57% trong 396 lần");
    expect(text(week)).toContain("vượt cạnh trên tuần 07/12");
    expect(text({ ...week, index: true })).not.toContain("396");
    const notes = renderToStaticMarkup(<>{donchianNotes(week)}</>);
    expect(notes).toContain("177 lần");
    expect(notes).toContain("không còn rõ");
    expect(notes).not.toContain("318 lần");
  });
});
