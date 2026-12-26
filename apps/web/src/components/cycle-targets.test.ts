import { describe, expect, it } from "vitest";
import { changeText, figureText, reasonWanted } from "./cycle-targets";

const A = { deposit: "20", bond: "5", gold: "15", stocks: "55", crypto: "5" }, B = { ...A, deposit: "30", stocks: "45" };
const NONE = { up: null, down: null, flat: null };

describe("lý do đổi tỷ trọng", () => {
  it("is needed for a changed or cleared mix, offered for a first one, not asked otherwise", () => {
    expect(reasonWanted({ ...NONE, down: A }, { ...NONE, down: B })).toBe("needed");
    expect(reasonWanted({ ...NONE, down: A }, NONE)).toBe("needed");
    expect(reasonWanted(NONE, { ...NONE, down: A })).toBe("optional");
    expect(reasonWanted({ ...NONE, down: A }, { ...NONE, down: { ...A, stocks: "55.00" } })).toBeNull();
  });
  it("names only the layers that moved", () => {
    expect(changeText({ phase: "down", before: A, after: B })).toBe("Lãi suất giảm: tiền gửi 20% → 30%, cổ phiếu 55% → 45%");
    expect(changeText({ phase: "up", before: null, after: A })).toBe("Lãi suất tăng: đặt lần đầu, tiền gửi 20%, trái phiếu 5%, vàng 15%, cổ phiếu 55%, tiền số 5%");
    expect(changeText({ phase: "up", before: A, after: null })).toBe("Lãi suất tăng: xóa mục tiêu");
  });
  it("sets that day's figure beside today's", () => {
    const f = { id: "M:deposit_12m", label: "Lãi tiền gửi", unit: "%/năm", date: "2026-06-26", value: "5.6", now: { date: "2026-12-26", value: "6.1" } };
    expect(figureText(f.value, f.unit)).toBe("5,6%/năm");
    expect(figureText("1573.25", "điểm")).toBe("1.573,25 điểm");
  });
});
