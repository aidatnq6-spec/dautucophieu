import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { type MacdState, MacdStateLine, caseText, spellText } from "./macd-state";
import { histAlpha } from "./trend-board";

const now = { case: "neg_down" as const, since: "2026-12-08", bar: "2026-12-25", line: -1, signal: -0.5 };
const view: MacdState = { symbol: "FPT", reason: null, day: now, week: now, month_rising: true, spell: { from: "2026-03-01", open: true, weeks: 2 }, record: null, tired: null };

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
  it("draws a MACD bar strong while it grows away from zero and pale while it shrinks", () => {
    expect([histAlpha(2, 1), histAlpha(1, 2), histAlpha(-2, -1), histAlpha(-1, -2), histAlpha(1, -3), histAlpha(1, undefined)]).toEqual([0.8, 0.3, 0.8, 0.3, 0.8, 0.8]);
  });
});
