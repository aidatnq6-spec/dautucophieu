import { describe, expect, it } from "vitest";
import { RETEST_RECORD, type Retest, stateText } from "./retests";

const row: Retest = { symbol: "FPT", state: "waiting", low: { price: 100, on: "2026-06-01" }, top: { price: 120, on: "2026-08-03" }, test: { price: 98, on: "2026-10-05" }, out: null, close: 108,
  to_top: 0.1111, to_test: -0.0926, volume_share: 0.52 };

describe("the quiet retest", () => {
  it("says how far both levels are, or the day one was passed", () => {
    expect(stateText(row)).toBe("Đang chờ: vượt đỉnh hồi cần tăng 11,1%, thủng đáy vừa thử nếu giảm quá 9,2%");
    expect(stateText({ ...row, state: "passed", out: "2026-12-21" })).toBe("Đã đóng cửa vượt đỉnh hồi ngày 21/12/2026");
    expect(stateText({ ...row, state: "lost", out: "2026-12-21" })).toContain("dưới đáy vừa thử ngày 21/12/2026");
  });
  it("tells how often the low was lost and what the few best times did to the mean", () => {
    expect(RETEST_RECORD).toMatch(/92 lần thủng đáy.*còn 2,4%.*sau giữa 2021/);
    expect(RETEST_RECORD).not.toMatch(/nên mua|hãy /);
  });
});
