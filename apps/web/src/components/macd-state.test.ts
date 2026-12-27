import { describe, expect, it } from "vitest";
import { type MacdState, caseText, spellText } from "./macd-state";
import { histAlpha } from "./trend-board";

const now = { case: "neg_down" as const, since: "2026-12-08", bar: "2026-12-25", line: -1, signal: -0.5 };
const view: MacdState = { symbol: "FPT", reason: null, day: now, week: now, month_rising: true, spell: { from: "2026-03-01", open: true, weeks: 2 }, record: null };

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
  it("draws a MACD bar strong while it grows away from zero and pale while it shrinks", () => {
    expect([histAlpha(2, 1), histAlpha(1, 2), histAlpha(-2, -1), histAlpha(-1, -2), histAlpha(1, -3), histAlpha(1, undefined)]).toEqual([0.8, 0.3, 0.8, 0.3, 0.8, 0.8]);
  });
});
