import { describe, expect, it } from "vitest";
import { type Break, COLD_RECORD, DOUBLE_RECORD, groupShort, isHot, lineText, isLoud, BUY_WAIT_RECORD, MARKS_RECORD, marksText, placeText, RSI_RECORD, VOLUME_RECORD, WAIT_RECORD } from "./old-levels";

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
  it("keeps one conclusion over each table, from the month's result, and none for the group never measured", () => {
    const h = { n: 1, windows: 1, median: 0, usual: 0, won: 0, usual_won: 0, gap: -0.01, verdict: "yes" as const };
    const rule = { id: "low_closed", lesson: "Bài 04", scope: "stocks" as const, expect: "worse" as const, text: "x", h: { "20": h, "60": h }, verdict: "yes" as const };
    expect(groupShort("low_closed", rule)).toBe("kém hơn thường sau 20 phiên; thủng đáy đôi thì kém hơn thường rõ sau 20 và 60 phiên, nhưng riêng từ giữa 2021 không còn rõ; chờ hồi rồi bán không hơn bán ngay, với đáy đôi thì kém hơn rõ");
    expect(DOUBLE_RECORD).toMatch(/Tính riêng từ giữa 2021 .*không còn rõ/);
    expect(groupShort("high_closed", null)).toMatch(/^nhóm RSI từ 70 không kém hơn.*không còn rõ; chờ lùi rồi mới mua thì kém mua ngay, rõ$/);
    expect(groupShort("low_wick", null)).toBeNull();
  });
  it("sets waiting for a bounce beside selling at once, and beside an ordinary session", () => {
    expect(WAIT_RECORD).toMatch(/0,7% .*không rõ.*đáy đôi.*2,1%, rõ.*phiên bất kỳ.*Chưa trừ phí/);
    expect(COLD_RECORD).toContain("không ủng hộ");
  });
  it("sets waiting for a dip beside buying at the close over an old high, and beside an ordinary session", () => {
    expect(BUY_WAIT_RECORD).toMatch(/1\.669 lần.*70%.*1,8%, rõ.*từ giữa 2021.*1,6%.*10,4%.*phiên bất kỳ.*0,4%.*Chưa trừ phí/);
    expect(BUY_WAIT_RECORD).toContain("không nói mã nào nên mua");
  });
  it("says where the price is now, and when it has come back", () => {
    expect(placeText(row)).toBe("123,00, cao hơn mức cũ 2,5%");
    expect(placeText({ ...row, close: 118, away: -0.0167, holds: false })).toBe("118,00, thấp hơn mức cũ 1,7%, đã lùi về dưới");
    expect(placeText({ ...row, kind: "low", close: 121, away: 0.0083, holds: false })).toContain("đã hồi lên trên");
    expect(placeText({ ...row, how: "wick", close: 118, away: -0.0167, holds: false })).not.toContain("đã lùi");
  });
  it("tells one break in one short line for a narrow screen", () => {
    const b = { symbol: "FPT", kind: "low", how: "close", on: "2026-12-24", ago: 1, level: 20, level_on: "2026-09-06", volume_ratio: null, rsi: null, close: 19.5, away: -0.025, holds: true } as Break;
    expect(lineText(b)).toBe("24/12 · thấp hơn mức cũ 2,5%");
    expect(lineText({ ...b, close: 20.4, away: 0.02, holds: false })).toBe("24/12 · cao hơn mức cũ 2,0%, đã hồi lên trên");
    expect(lineText({ ...b, away: 0 })).toBe("24/12 · đúng ở mức cũ");
  });
});
