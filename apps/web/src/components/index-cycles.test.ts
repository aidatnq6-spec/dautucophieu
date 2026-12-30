import { describe, expect, it } from "vitest";
import { type Cycles, FIBONACCI_RECORD, TIMING_RECORD, nowText, spreadText } from "./index-cycles";

const now: Cycles["now"] = { kind: "rise", from: { date: "2022-11-15", close: 911.9 }, extreme: { date: "2026-05-18", close: 1927.94 }, date: "2026-12-25", close: 1573.14, months: 49, change: 0.7251, off: -0.184, ends_at: 1445.96 };
const v = { turn: 0.25, legs: [], spread: { rise: { count: 4, shortest: 5, longest: 75 }, fall: { count: 4, shortest: 2, longest: 23 } }, low_gaps: [10, 25, 99, 32], now };

describe("index cycles", () => {
  it("places today in the open leg", () => {
    expect(nowText(v)).toBe("Đợt tăng bắt đầu từ đáy 15/11/2022 (911,90) đã được 49 tháng. VN-Index đang ở 1.573,14, thấp hơn 18,4% so với đỉnh 18/05/2026. Đợt này chỉ khép lại khi đóng cửa ở 1.445,96 hoặc thấp hơn (giảm 25% từ đỉnh).");
    expect(nowText({ ...v, now: { ...now, kind: "fall", from: now.extreme, extreme: { date: "2027-02-01", close: 1400 }, close: 1450, off: 0.0357, ends_at: 1750, months: 9 } }))
      .toBe("Đợt giảm bắt đầu từ đỉnh 18/05/2026 (1.927,94) đã được 9 tháng. VN-Index đang ở 1.450,00, cao hơn 3,6% so với đáy 01/02/2027. Đợt này chỉ khép lại khi đóng cửa ở 1.750,00 hoặc cao hơn (tăng 25% từ đáy).");
  });
  it("shows how far apart the past lengths are, instead of an average", () => {
    expect(spreadText(v)).toBe("4 đợt tăng dài từ 5 đến 75 tháng, 4 đợt giảm dài từ 2 đến 23 tháng, khoảng cách giữa hai đáy từ 10 đến 99 tháng. Quá ít lần và quá chênh nhau để đoán thời điểm đỉnh hay đáy kế tiếp.");
    expect(TIMING_RECORD).toContain("17% trong 3.062 lần");
    expect(TIMING_RECORD).toContain("không hơn đoán ngẫu nhiên");
    expect(FIBONACCI_RECORD).toMatch(/20% trong 15 đỉnh.*phiên bất kỳ là 23%.*110 điểm.*27%.*28%.*987.*236.*2022/);
    expect(FIBONACCI_RECORD).toContain("Đừng lấy số Fibonacci làm đích của VN-Index");
    expect(spreadText({ ...v, spread: { rise: null, fall: null }, low_gaps: [] })).toBeNull();
  });
});
