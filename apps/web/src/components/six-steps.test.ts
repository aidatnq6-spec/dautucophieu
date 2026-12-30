import { describe, expect, it } from "vitest";
import { choiceText, isDip, levelsText, placeText, signsRecord, signsText, type Steps, waitText, wayText } from "./six-steps-text";

const base: Steps = { on: "2026-12-25", close: 100, above: { level: 110, on: "2026-11-02", away: 0.1 }, below: { level: 98, on: "2026-10-01", away: -0.02 }, room: 0.1224, week: "down", week_on: "2026-12-21",
  dow: "mixed", macd_week: "pos_down", signs: { week_down: true, under_ma50: true, near_low: true, narrow: true }, count: 4, unknown: 0 };

describe("Sáu bước trước khi mua", () => {
  it("says the levels, the way and the place in words", () => {
    expect(levelsText(base)).toBe("Kháng cự gần nhất 110,00 (02/11/2026), cao hơn 10,0%. Hỗ trợ gần nhất 98,00 (01/10/2026), thấp hơn 2,0%.");
    expect(levelsText({ ...base, above: null, below: null })).toBe("Không có đỉnh cũ nào phía trên. Không có đáy cũ nào phía dưới.");
    expect(wayText(base)).toContain("tuần xác nhận giảm");
    expect(placeText({ ...base, macd_week: null })).toBe("Chưa đủ tuần để tính MACD.");
  });
  it("counts the signs, tells the ones it cannot say, and never calls few signs a reason to buy", () => {
    expect(signsText(base)).toBe("4/4 dấu hiệu xấu: tuần xác nhận giảm, giá dưới MA50, giá trong 3% trên đáy cũ, dư địa giá dưới 15%.");
    const few: Steps = { ...base, signs: { week_down: null, under_ma50: null, near_low: false, narrow: false }, count: 0, unknown: 2 };
    expect(signsText(few)).toBe("0/4 dấu hiệu xấu. Chưa đủ giá để xét: tuần xác nhận giảm, giá dưới MA50.");
    expect(signsRecord(few)).toContain("không phải là lý do để mua");
    expect(signsRecord(base)).toContain("375 lần");
    expect(signsRecord({ ...base, count: 3 })).toContain("915 lần");
  });
  it("warns that the lesson's dip did badly only when the week falls over a positive MACD", () => {
    expect([isDip(base), isDip({ ...base, week: "up" }), isDip({ ...base, macd_week: "neg_down" }), isDip({ ...base, macd_week: null })]).toEqual([true, false, false, false]);
  });
  it("tells what waiting cost only when waiting is chosen just after a close over an old high", () => {
    const over = { level: 98.5, level_on: "2026-10-02", on: "2026-12-25", ago: 0 };
    expect(waitText({ ...base, over }, "wait_buy")).toMatch(/^Vừa đóng cửa vượt đỉnh cũ 98,50 \(25\/12\/2026, phiên gần nhất\)\..*30%.*1,8%, rõ.*Không phải lý do để mua/);
    expect(waitText({ ...base, over: { ...over, ago: 2 } }, "wait_buy")).toContain("2 phiên trước");
    expect([waitText({ ...base, over }, "buy_now"), waitText({ ...base, over }, ""), waitText({ ...base, over: null }, "wait_buy"), waitText(base, "wait_buy")]).toEqual([null, null, null, null]);
  });
  it("tells a kept choice with the signs of that day", () => {
    expect(choiceText({ frame: "week", strategy: "stay_out", on: "2026-12-25", signs: ["near_low"], unknown: 0 })).toBe("Kết luận: Đứng ngoài, khung Tuần (trung hạn). Theo giá 25/12/2026: 1/4 dấu hiệu xấu (giá trong 3% trên đáy cũ).");
    expect(choiceText({ frame: "day", strategy: "wait_buy", on: null, signs: [], unknown: 0 })).toContain("chưa có giá đã lưu");
  });
});
