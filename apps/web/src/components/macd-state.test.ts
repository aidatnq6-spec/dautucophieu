import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { GOLD_RECORD, type MacdState, MacdStateLine, macdNotes, caseText, spellText } from "./macd-state";
import { histAlpha } from "./trend-board";

const now = { case: "neg_down" as const, since: "2026-12-08", bar: "2026-12-25", line: -1, signal: -0.5 };
const view: MacdState = { symbol: "FPT", reason: null, day: now, week: now, month_rising: true, spell: { from: "2026-03-01", open: true, weeks: 2 }, record: null, tired: null, ambush: null, gold: null, index: false };

describe("MACD state", () => {
  it("counts weekly spells only inside a monthly one whose start is on file", () => {
    expect(spellText(view)).toBe("Khung tháng: nhịp tăng bắt đầu từ tháng 03/2026, đến nay đã có 2 nhịp tăng tuần.");
    expect(spellText({ ...view, month_rising: false, spell: null })).toContain("không có nhịp tăng nào đang chạy");
    expect(spellText({ ...view, spell: null })).toContain("không đếm được");
    expect(spellText({ ...view, month_rising: null, spell: null })).toContain("chưa đủ nến");
  });
  it("says what the lines do and since when", () => {
    expect(caseText("Tuần", now)).toBe(", MACD âm và dưới Signal, từ tuần 08/12/2026.");
  });
  it("tells a rise that tires with its first day and what was measured, never as an order to sell (Elliott, Bài 12)", () => {
    const h = { n: 4899, windows: 130, median: -0.01, usual: -0.0046, won: 0.45, usual_won: 0.47, gap: -0.005, verdict: "yes" as const, rose: 0.5, usual_rose: 0.52 };
    const record = { id: "ell_macd_tired", lesson: "Elliott, Bài 12", scope: "stocks" as const, expect: "worse" as const, text: "x", h: { "20": h, "60": { ...h, gap: -0.012 } }, verdict: "yes" as const };
    const text = (d: MacdState) => renderToStaticMarkup(createElement(MacdStateLine, { macd: { data: d, failed: false } })).replace(/<[^>]+>/g, "");
    const seen = text({ ...view, tired: { since: "2026-12-22", record } });
    expect(seen).toContain("Xu hướng tăng đang suy yếu từ 22/12/2026: đỉnh, đáy giá còn tăng mà MACD ngày dưới Signal và đi xuống. Bài: rủi ro giảm mạnh. Đã đo: kém hơn thường sau 20 phiên, kém hơn thường sau 60 phiên. Lúc xem lại, không phải lệnh bán.");
    expect(text({ ...view, tired: { since: "2026-12-22", record: null } })).toContain("Bài: rủi ro giảm mạnh. Chưa có số đo cho mã này. Lúc xem lại");
    expect(text(view)).not.toContain("suy yếu");
  });
  it("sets what was measured beside the two pieces of advice of Bài 12, only where each applies", () => {
    const h = { n: 2773, windows: 130, median: -0.01, usual: -0.0046, won: 0.45, usual_won: 0.47, gap: -0.004, verdict: "none" as const, rose: 0.5, usual_rose: 0.52 };
    const ambush = { id: "macd_ambush", lesson: "Bài 04", scope: "stocks" as const, expect: "better" as const, text: "x", h: { "20": h, "60": h }, verdict: "none" as const };
    const text = (d: MacdState) => renderToStaticMarkup(createElement(MacdStateLine, { macd: { data: d, failed: false } })).replace(/<[^>]+>/g, "");
    const up = { ...now, case: "pos_up" as const };
    expect(text({ ...view, day: up, ambush })).toContain("Bài coi MACD cắt lên Signal ở vùng dương là điểm mua tốt nhất; đã đo: không khác thường rõ sau 20 phiên, không khác thường rõ sau 60 phiên, nên riêng điểm cắt chưa phải lý do để mua.");
    const half = (gap: number, verdict: "yes" | "opposite") => ({ "20": { n: 9, windows: 60, gap, verdict }, "60": { n: 9, windows: 20, gap: 0, verdict: "none" as const } });
    const turned = { ...ambush, periods: { before: half(0.0095, "yes"), since: half(-0.0167, "opposite") } };
    expect(text({ ...view, day: up, ambush: turned, split: "2021-07-01" })).toContain("không khác thường rõ sau 60 phiên; hai giai đoạn trái nhau: sau 20 phiên, trước 7/2021 hơn ngày thường 1,0 điểm %, từ đó kém 1,7. Riêng điểm cắt chưa phải lý do để mua.");
    expect(text({ ...view, day: up, ambush: null })).not.toContain("điểm mua tốt nhất");
    expect(text({ ...view, week: { ...now, case: "neg_up" } })).toContain("Bài nói MACD tuần vừa cắt lên thì khung ngày phải chỉnh; đã đo: 44% số lần lùi từ 3% trong 10 phiên, tuần bất kỳ cũng 44%, nên không cần chờ nhịp chỉnh đó.");
    expect(text(view)).not.toMatch(/điểm mua tốt nhất|phải chỉnh/);
  });
  it("says the lesson's golden buy with what followed it before and since 7/2021 (Elliott, Bài 15)", () => {
    const text = (d: MacdState) => renderToStaticMarkup(createElement(MacdStateLine, { macd: { data: d, failed: false } })).replace(/<[^>]+>/g, "");
    const gold = { ...view, gold: { on: "2026-12-22" } };
    expect(text(gold)).toContain("Điểm mua vàng theo bài ngày 22/12/2026: khung tháng và tuần tăng, MACD ngày cắt lên Signal. Đã đo, hai giai đoạn trái nhau: từ 7/2021 kém ngày thường 2,0 điểm % sau 20 phiên và 2,2 sau 60 phiên, rõ, ngược bài; trước đó thì hơn 2,5 và 2,4. Không phải lý do để mua.");
    expect(text({ ...gold, index: true })).toContain("MACD ngày cắt lên Signal. Chưa đo cho chỉ số. Không phải lý do để mua.");
    expect(text(view)).not.toContain("mua vàng");
    const noted = (d: MacdState) => renderToStaticMarkup(macdNotes(d));
    expect(noted(gold)).toContain(GOLD_RECORD);
    expect(noted({ ...gold, index: true }) + noted(view)).not.toContain(GOLD_RECORD);
  });
  it("draws a MACD bar strong while it grows away from zero and pale while it shrinks", () => {
    expect([histAlpha(2, 1), histAlpha(1, 2), histAlpha(-2, -1), histAlpha(-1, -2), histAlpha(1, -3), histAlpha(1, undefined)]).toEqual([0.8, 0.3, 0.8, 0.3, 0.8, 0.8]);
  });
});
