import { describe, expect, it } from "vitest";
import { downSummary, groupResult, type AverageDowns } from "./average-down";
import { thesisText } from "./buy-check";

const group = { count: 2, matured: 2, enough: false, mean: null, mean_diff: null };
const none: AverageDowns = { under: "0.05", rows: [], unknown: 0, groups: { first: group, down: group, other: group }, unexplained: 0, broken: 0 };

describe("mua thêm khi đang lỗ", () => {
  it("concludes nothing under five buys that have reached six months", () => {
    expect(groupResult(group)).toBe("chưa đủ 5 lần đủ 6 tháng (có 2)");
    expect(groupResult({ ...group, enough: true, mean: "-0.0500", mean_diff: "0.0100" })).toBe("−5,0%, so với VN-Index +1,0%");
  });
  it("says what the thesis was that day", () => {
    expect(thesisText({ state: "broken", label: "Lỗ so với giá vốn", on: "2025-03-01" })).toBe("luận điểm đã bị phá từ 01/03/2025 (lỗ so với giá vốn)");
    expect(downSummary(none)).toBe("Chưa có lần nào mua thêm khi đang lỗ.");
  });
});
