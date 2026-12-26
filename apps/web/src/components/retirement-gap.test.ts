import { describe, expect, it } from "vitest";
import { gapText, pathText, readForm, type RetirementResult } from "./retirement-gap";

const r = (over: Partial<RetirementResult>): RetirementResult => ({ months: 120, spending: "20000000", pension: "8000000", gap: "12000000", gap_then: "16000000", real_rate: "3.00", forever: "4800000000", for_years: null, need: "4800000000",
  need_then: "6400000000", have: "2000000000", short: "2800000000", extra: "20000000", spare: null, status: "short", ...over });

describe("Khoảng thiếu khi nghỉ hưu", () => {
  it("says the gap at today's prices, or that the pension covers it", () => {
    expect(gapText(r({}))).toBe("Mỗi tháng thiếu 12.000.000 đ theo giá hôm nay: chi tiêu 20.000.000 đ, lương hưu 8.000.000 đ.");
    expect(gapText(r({ status: "covered", spare: "5000000" }))).toBe("Lương hưu đủ cho chi tiêu, dư 5.000.000 đ mỗi tháng theo giá hôm nay.");
  });
  it("says where the capital is heading", () => {
    expect(pathText(r({}), "5000000")).toBe("Vốn hiện có và góp đều 5.000.000 đ mỗi tháng đi tới khoảng 2.000.000.000 đ khi nghỉ: còn thiếu 2.800.000.000 đ, tương đương góp thêm 20.000.000 đ mỗi tháng từ nay.");
    expect(pathText(r({ extra: null }), "0")).toBe("Vốn hiện có và không góp thêm đi tới khoảng 2.000.000.000 đ khi nghỉ: còn thiếu 2.800.000.000 đ.");
    expect(pathText(r({ status: "enough" }), "0")).toContain("đủ mức cần");
    expect(pathText(r({ status: "not_above_inflation" }), "0")).toContain("nhập số năm");
    expect(pathText(r({ status: "covered" }), "0")).toBeNull();
  });
  it("reads the form, empty fields having a meaning", () => {
    const f = { year: "2045", pension: "", pensionIn: "today" as const, spending: "", lasts: "" };
    expect(readForm(f)).toEqual({ ok: { year: 2045, pension: "0", pension_in: "today", spending: null, lasts: null } });
    expect(readForm({ ...f, pension: "8.000.000", lasts: "25" })).toEqual({ ok: { year: 2045, pension: "8000000", pension_in: "today", spending: null, lasts: 25 } });
    for (const bad of [{ year: "45" }, { pension: "abc" }, { spending: "0" }, { lasts: "61" }]) expect(readForm({ ...f, ...bad })).toHaveProperty("error");
  });
});
