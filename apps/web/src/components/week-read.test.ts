import { describe, expect, it } from "vitest";
import { type WeekRow, changesOf, indexText, weekRecords, weekText } from "./week-read";

const row = (more: Partial<WeekRow> = {}): WeekRow => ({ symbol: "FPT", week: "2026-12-21", close: 98.4, change: -0.031, layers: ["up", "open"], macd: ["pos_up", "pos_down"], high: null, low: null, fell: null, back: null, changed: true, ...more });

describe("Đọc biểu đồ cuối tuần", () => {
  it("names each change of the week and nothing that stayed", () => {
    expect(changesOf(row())).toEqual(["từ xác nhận tăng sang chưa xác nhận", "MACD tuần: từ dương, trên Signal sang dương, dưới Signal"]);
    expect(changesOf(row({ layers: ["up", "up"], macd: [null, "pos_up"], high: { level: 97, level_on: "2026-10-05", on: "2026-12-22" }, back: { top: 97, top_on: "2026-10-05", on: "2026-12-22" } })))
      .toEqual(["đóng cửa vượt đỉnh cũ 97,00 (22/12/2026)", "về lại đỉnh cao nhất 97,00 (22/12/2026)"]);
    expect(changesOf(row({ layers: ["down", "down"], macd: ["neg_down", "neg_down"], low: { level: 99, level_on: "2026-11-05", on: "2026-12-24" }, fell: { floor: 0.2, top: 125, top_on: "2026-06-01" } })))
      .toEqual(["đóng cửa dưới đáy cũ 99,00 (24/12/2026)", "lần đầu thấp hơn đỉnh 125,00 (01/06/2026) từ 20%"]);
  });
  it("dates the week and always speaks of the index", () => {
    expect(weekText("2026-12-21")).toBe("Tuần 21/12 đến 25/12/2026");
    expect(indexText(row({ symbol: "VNINDEX", close: 1850.5, change: 0.012, changed: false, layers: ["up", "up"], macd: ["pos_up", "pos_up"] })))
      .toBe("VN-Index 1.850,50, tuần này +1,2%: xác nhận tăng, MACD tuần dương, trên Signal. Không có gì đổi so với tuần trước.");
    expect(indexText(row({ symbol: "VNINDEX", macd: ["pos_up", "pos_up"] }))).toContain("Thay đổi: từ xác nhận tăng sang chưa xác nhận.");
    expect(indexText(null)).toBe("Chưa có giá tuần này của VN-Index.");
  });
  it("keeps the measured result beside the changes it speaks of", () => {
    const h = { n: 9, windows: 9, median: 0, usual: 0, won: 0, usual_won: 0, gap: -0.01, verdict: "yes" as const };
    const rule = { id: "week_down", lesson: "Bài 03", scope: "stocks" as const, expect: "worse" as const, text: "x", h: { "20": h, "60": h }, verdict: "yes" as const };
    expect(weekRecords({ week_up: null, week_down: rule, high_closed: null, low_closed: null })).toBe("tuần xác nhận giảm: kém hơn thường sau 20 phiên");
    expect(weekRecords({ week_up: null, week_down: null, high_closed: null, low_closed: null })).toBeNull();
  });
});
