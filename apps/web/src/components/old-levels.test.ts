import { describe, expect, it } from "vitest";
import { type Break, isHot, isLoud, MARKS_RECORD, marksText, placeText, RSI_RECORD, VOLUME_RECORD } from "./old-levels";

const row: Break = { symbol: "FPT", kind: "high", how: "close", on: "2026-12-18", ago: 5, level: 120, level_on: "2026-09-06", volume_ratio: 2.5, rsi: 72, close: 123, away: 0.025, holds: true };

describe("old levels", () => {
  it("tells the two marks of the range, which was reached, and a lost base", () => {
    const range = { base: 105, base_lost: false, marks: [{ times: 0.5, price: 127.5, reached: "2026-12-21" }, { times: 1, price: 135, reached: null }] };
    expect(marksText(range)).toBe("Mốc biên độ 0,5 lần: 127,50 (đã tới 21/12/2026) · 1 lần: 135,00");
    expect(marksText({ ...range, base_lost: true })).toMatch(/Đã đóng cửa dưới đáy biên độ 105,00$/);
    expect(MARKS_RECORD).toMatch(/77%.*61%.*69% và 53%/);
  });
  it("marks a close on twice the usual volume, and says the two groups are not clearly apart", () => {
    expect([isLoud(row), isLoud({ ...row, volume_ratio: 1.9 }), isLoud({ ...row, volume_ratio: null }), isLoud({ ...row, how: "wick" })]).toEqual([true, false, false, false]);
    for (const t of Object.values(VOLUME_RECORD)) expect(t).toMatch(/So thẳng hai nhóm .*chưa thấy khác biệt rõ/);
  });
  it("marks a close over an old high with RSI from 70, and says the lead has faded since mid-2021", () => {
    expect([isHot(row), isHot({ ...row, rsi: 69 }), isHot({ ...row, rsi: null }), isHot({ ...row, how: "wick" }), isHot({ ...row, kind: "low" })]).toEqual([true, false, false, false, false]);
    expect(RSI_RECORD).toMatch(/Từ giữa 2021.*không còn rõ/);
    expect(RSI_RECORD).toMatch(/So thẳng.*chưa thấy khác biệt rõ/);
  });
  it("says where the price is now, and when it has come back", () => {
    expect(placeText(row)).toBe("123,00, cao hơn mức cũ 2,5%");
    expect(placeText({ ...row, close: 118, away: -0.0167, holds: false })).toBe("118,00, thấp hơn mức cũ 1,6%, đã lùi về dưới");
    expect(placeText({ ...row, kind: "low", close: 121, away: 0.0083, holds: false })).toContain("đã hồi lên trên");
    expect(placeText({ ...row, how: "wick", close: 118, away: -0.0167, holds: false })).not.toContain("đã lùi");
  });
});
