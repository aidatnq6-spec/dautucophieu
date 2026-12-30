import { describe, expect, it } from "vitest";
import { alertText, conditionText, type ExitRow, headText, planText } from "./exit-plans";

const row = (over: Partial<ExitRow> = {}): ExitRow => ({ symbol: "FPT", since: "2026-12-01", plan: null, conditions: 0, alerts: [], ready: false, ...over });
const plan = { on: "2026-12-02", stop: "54", stop_on: null, followed: true };

describe("Cách xử lý khi sai", () => {
  it("says what is in place, and that a stop was passed or cannot be followed", () => {
    expect([planText(row()), conditionText(row()), alertText(row())]).toEqual(["Chưa lưu", "Chưa có", "Chưa đặt"]);
    expect(planText(row({ plan }))).toBe("54,00, lưu ngày 02/12/2026");
    expect(planText(row({ plan: { ...plan, stop_on: "2026-12-10" } }))).toBe("54,00, lưu ngày 02/12/2026; đã đóng cửa dưới mức này ngày 10/12/2026");
    expect(planText(row({ plan: { ...plan, followed: false } }))).toContain("chưa theo dõi được");
    expect([conditionText(row({ conditions: 2 })), alertText(row({ alerts: ["50", "48.5"] }))]).toEqual(["2 điều kiện", "50,00; 48,50"]);
  });
  it("counts the tickers with nothing in place", () => {
    expect(headText([row(), row({ symbol: "HPG", ready: true })])).toBe("1 trong 2 mã đang nắm chưa có cách nào.");
    expect(headText([row({ ready: true })])).toBe("Cả 1 mã đang nắm đều đã có ít nhất một cách xử lý.");
  });
});
