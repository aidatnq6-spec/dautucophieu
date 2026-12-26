import { describe, expect, it } from "vitest";
import { chartPoints, planHeadline, readTerms, type PlanRow } from "./wealth-plan";

const row = (over: Partial<PlanRow>): PlanRow => ({ month: "2027-01", plan: "1020000", actual: "1030000", taken_on: "2027-01-31", gap: "10000", ratio: "0.0098", state: "closed", ...over });

describe("Kế hoạch và thực tế", () => {
  it("reads the terms, a blank yearly raise being none", () => {
    expect(readTerms({ monthly: "10.000.000", raise: "", rate: "8,5" })).toEqual({ ok: { monthly: "10000000", raise_yearly: "0", rate: "8.5" } });
    expect(readTerms({ monthly: "", raise: "", rate: "8" })).toEqual({ error: "Góp mỗi tháng: nhập số đồng, 0 nếu không góp." });
    expect(readTerms({ monthly: "0", raise: "", rate: "120" })).toEqual({ error: "Lợi suất và mức tăng góp: nhập số từ 0 đến 100." });
  });
  it("speaks of the last closed month only", () => {
    expect(planHeadline([row({}), row({ month: "2027-02", state: "running", gap: null })])).toBe("Cuối tháng 01/2027: cao hơn kế hoạch 10.000 đ (0,9%).");
    expect(planHeadline([row({ gap: "-20000", ratio: "-0.0196" })])).toBe("Cuối tháng 01/2027: thấp hơn kế hoạch 20.000 đ (1,9%).");
    expect(planHeadline([row({ gap: "0", ratio: "0.0000" })])).toBe("Cuối tháng 01/2027: đúng bằng kế hoạch.");
    expect(planHeadline([row({ state: "start", gap: null })])).toBe("Chưa có tháng nào đã xong sau ngày chốt để so.");
  });
  it("breaks the actual line at a month without a snapshot", () => {
    const p = chartPoints([row({}), row({ month: "2027-02", actual: null, state: "missing" }), row({ month: "2027-03" })], [{ month: "2027-04", plan: "1050000" }]);
    expect(p.months).toEqual(["2027-01", "2027-02", "2027-03", "2027-04"]);
    expect(p.actual).toEqual([1030000, null, 1030000, null]);
    expect(p.plan[3]).toBe(1050000);
  });
});
