import { describe, expect, it } from "vitest";
import { type PairRow, stateText } from "./macd-board";

const row = (over: Partial<PairRow>): PairRow => ({ symbol: "FPT", close: 74, gap: 0.0135, kind: "low", known: "2026-10-20", passed: null, passed_t: null, points: [],
  confirm: { t: "2026-08-31", on: "2026-09-03", price: "75.00" }, ...over });

describe("Mã có phân kỳ MACD tuần", () => {
  it("says how far the Confirm level is, and on which side a close is waited for", () => {
    expect(stateText(row({}))).toMatch(/^Còn cách 1,3\d?%, chờ đóng cửa trên mốc$|^Còn cách 1,4%, chờ đóng cửa trên mốc$/);
    expect(stateText(row({ kind: "high", gap: -0.05 }))).toMatch(/^Còn cách 5(,0+)?%, chờ đóng cửa dưới mốc$/);
  });
  it("says when it was passed", () => {
    expect(stateText(row({ passed: "2026-10-22", sessions: 0 }))).toBe("Đã đóng cửa trên mốc ngày 22/10/2026, phiên mới nhất");
    expect(stateText(row({ kind: "high", passed: "2026-10-22", sessions: 4 }))).toBe("Đã đóng cửa dưới mốc ngày 22/10/2026, 4 phiên trước");
  });
});
