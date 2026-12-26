import { describe, expect, it } from "vitest";
import { conditionText, levelHeadline, type Condition, type LevelView } from "./financial-level";

const c = (over: Partial<Condition>): Condition => ({ level: 3, state: "met", value: "100000000", need: "60000000", gap: null, reason: null, ...over });
const v = (over: Partial<LevelView>): LevelView => ({ version: 0, level: 5, status: "ok", next: 6, in_debt: false, conditions: [], years_covered: null, milestone: null, independent_from: "own",
  spending_from: null, rent: "0", rent_missing: [], property_missing: [], unpriced: [], gives: false, change: null, history: [], ...over });

describe("Cấp độ tài chính", () => {
  it("names the level and says the debt beside it", () => {
    expect(levelHeadline(v({}))).toBe("Cấp 5: An toàn tài chính");
    expect(levelHeadline(v({ in_debt: true }))).toBe("Cấp 5: An toàn tài chính (còn nợ)");
  });
  it("says why there is no level instead of guessing one", () => {
    expect(levelHeadline(v({ level: null, status: "outside" }))).toContain("tài liệu không xếp cấp");
    expect(levelHeadline(v({ level: null, status: "unknown", conditions: [c({ level: 2, state: "unknown", reason: "no_cashflow" })] }))).toContain("chưa có Thu chi hằng tháng");
  });
  it("says how much is missing, a month where the figure is monthly", () => {
    expect(conditionText(c({ state: "short", value: "45000000", gap: "15000000" }))).toMatch(/có 45\.000\.000.*cần 60\.000\.000.*thiếu 15\.000\.000/);
    expect(conditionText(c({ level: 6, state: "short", value: "2000000", need: "10000000", gap: "8000000" }))).toMatch(/thiếu 8\.000\.000.*\/tháng$/);
    expect(conditionText(c({ level: 4, state: "debt", gap: "300000000", need: null }))).toMatch(/còn nợ 300\.000\.000/);
    expect(conditionText(c({ level: 4, state: "unknown", value: null, reason: "no_property_book" }))).toContain("lưu ngưỡng trả nợ");
  });
});
