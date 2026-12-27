import { describe, expect, it } from "vitest";
import { lowRisk, lowRiskText, NARROW_RECORD, NEAR_LOW_RECORD, narrowText, nearLowText, type Room } from "./price-room";

const side = (level: string, away: string) => ({ level, on: "2026-12-04", away, money: "1" });
const r: Room = { on: "2026-12-25", close: "102.00", above: side("112.00", "0.0980"), below: side("100.00", "-0.0196"), room: "0.1200", narrow: true, near_low: true };

describe("Dư địa giá", () => {
  it("names both levels and the room between them", () => {
    expect(narrowText("FPT", r)).toBe("FPT có dư địa hẹp: từ đáy cũ 100,00 đến đỉnh cũ 112,00 chỉ 12,0%. Bài học đặt mức tối thiểu 15%.");
    expect(nearLowText("FPT", r)).toBe("FPT đang sát đáy cũ 100,00 (04/12/2026), chỉ cao hơn mức đó 2,0%.");
  });
  it("reads how often a price this far over its low went under it", () => {
    expect([lowRisk("0.0000"), lowRisk("0.0300"), lowRisk("0.2999"), lowRisk("0.4500")].map((x) => [x.broke, x.band])).toEqual([[81, "dưới 3%"], [63, "từ 3% đến dưới 6%"], [17, "từ 20% đến dưới 30%"], [8, "từ 30% trở lên"]]);
    expect(lowRiskText({ level: "90.00", on: "2026-12-04", away: "0.0400" })).toContain("cao hơn 4,0%. Trong 1.069 lần cách đáy từ 3% đến dưới 6%, 63% có phiên đóng cửa thấp hơn đáy trong 60 phiên sau, 29%");
    expect(lowRiskText({ level: "90.00", on: "2026-12-04", away: "0.0000" })).toContain("giá đang ở đúng mức đó.");
  });
  it("says that both results faded after 2021 and gives no advice", () => {
    for (const t of [NARROW_RECORD, NEAR_LOW_RECORD]) { expect(t).toMatch(/không còn rõ/); expect(t).not.toMatch(/nên |hãy /); }
  });
});
