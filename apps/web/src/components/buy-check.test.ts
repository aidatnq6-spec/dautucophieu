import { describe, expect, it } from "vitest";
import { burstText, type Burst, farText, FAR_RECORD } from "./buy-check";

const b: Burst = { on: "2026-12-18", sessions_ago: 5, change: "0.0650", volume_ratio: "2.3", close: "10700", half: "10350", base: "10000", last: "10200", last_on: "2026-12-25", place: "lower" };

describe("Phiên bùng nổ trước khi mua", () => {
  it("gives the candle's levels and where the price is now", () => {
    expect(burstText("FPT", b)).toBe("FPT vừa có phiên bùng nổ 18/12/2026: tăng 6,5%, khối lượng gấp 2,3 lần trung bình 20 phiên. "
      + "Đóng cửa phiên đó 10.700, nửa nến 10.350, chân nến 10.000. Giá đóng cửa 25/12/2026 là 10.200, đã về nửa dưới cây nến.");
  });
  it("tells how far a week is above its ten-week average, and both sides of the record", () => {
    expect(farText("FPT", { on: "2026-12-25", close: "120.00", average: "102.00", away: "0.1765" }))
      .toBe("FPT đang xa đường trung bình 10 tuần: giá đóng cửa tuần đến 25/12/2026 là 120,00, cao hơn 17,7% so với MA10 tuần 102,00 (nghìn đồng).");
    expect(FAR_RECORD).toMatch(/738 lần.*190 lần/);
  });
  it("never tells the owner to buy or to wait", () => {
    for (const place of ["above", "upper", "lower", "under"] as const) expect(burstText("FPT", { ...b, place })).not.toMatch(/nên|hãy/);
  });
});
