import { describe, expect, it } from "vitest";
import { type PairRow, stateText } from "./divergence-board";
import { HOUR_KINDS, KINDS } from "./price-divergence";

const row = (over: Partial<PairRow>): PairRow => ({ symbol: "FPT", close: 74, gap: 0.0135, kind: "low", known: "2026-10-20", passed: null, passed_t: null, points: [],
  confirm: { t: "2026-08-31", on: "2026-09-03", price: "75.00" }, ...over });

describe("Mã có phân kỳ", () => {
  it("says how far the Confirm level is, and on which side a close is waited for", () => {
    expect(stateText(row({}))).toMatch(/^Còn cách 1,3\d?%, chờ đóng cửa trên mốc$|^Còn cách 1,4%, chờ đóng cửa trên mốc$/);
    expect(stateText(row({ kind: "high", gap: -0.05 }))).toMatch(/^Còn cách 5(,0+)?%, chờ đóng cửa dưới mốc$/);
  });
  it("says when it was passed", () => {
    expect(stateText(row({ passed: "2026-10-22", sessions: 0 }))).toBe("Đã đóng cửa trên mốc ngày 22/10/2026, phiên mới nhất");
    expect(stateText(row({ kind: "high", passed: "2026-10-22", sessions: 4 }))).toBe("Đã đóng cửa dưới mốc ngày 22/10/2026, 4 phiên trước");
  });
  it("counts candles and tells the hour on an hourly line", () => {
    expect(stateText(row({ passed: "2026-12-30T13:00:00", sessions: 4 }))).toBe("Đã đóng cửa trên mốc lúc 13:00 ngày 30/12/2026, 4 nến trước");
    expect(stateText(row({ passed: "2026-12-30T14:00:00", sessions: 0 }))).toBe("Đã đóng cửa trên mốc lúc 14:00 ngày 30/12/2026, nến mới nhất");
    expect(HOUR_KINDS.map((k) => [k.id, k.name])).toEqual([["macd-hour", "MACD 1 giờ"], ["rsi-hour", "RSI 1 giờ"]]);
    for (const k of HOUR_KINDS) expect(k.short).toMatch(/không khác lúc bình thường rõ.*mới đo được 6 tháng/);
  });
  it("says of the three kinds other than weekly MACD that nothing clear was measured", () => {
    expect(KINDS.map((k) => k.name)).toEqual(["MACD tuần", "MACD ngày", "RSI tuần", "RSI ngày"]);
    for (const k of KINDS.slice(1)) {
      expect(k.short).toContain("không khác ngày thường rõ");
      expect(k.record[0]).toMatch(/không khác ngày thường rõ.*qua Confirm.*cũng không rõ/);
    }
    expect(KINDS[3].record[0]).toContain("có thể do may rủi");
  });
});
