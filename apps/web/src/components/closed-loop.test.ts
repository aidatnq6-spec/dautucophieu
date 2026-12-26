import { describe, expect, it } from "vitest";
import { leftText, monthText, readShare, shareSummary, type LoopMonth, type LoopYear } from "./closed-loop";

const m = (over: Partial<LoopMonth>): LoopMonth => ({ month: "2026-11", income: "20000000", due: "8000000", put_in: "8000000", gap: "0", status: "met", untagged: "0", ...over });
const y = (over: Partial<LoopYear>): LoopYear => ({ year: 2026, taken: "5000000", left: "2000000", untagged: "0", by: { asset: "3000000", accumulation: "0", spend: "2000000", debt: "0" }, ...over });

describe("Vòng lặp khép kín", () => {
  it("says where a month stands, and holds back when a withdrawal has no reason yet", () => {
    expect(monthText(m({}))).toBe("đủ");
    expect(monthText(m({ gap: "1000000" }))).toBe("đủ, dư 1.000.000 đ");
    expect(monthText(m({ status: "short", gap: "-3000000" }))).toBe("thiếu 3.000.000 đ");
    expect(monthText(m({ status: "unknown", gap: "-3000000" }))).toContain("chưa kết luận");
    expect(monthText(m({ status: "no_income" }))).toBe("tháng không có thu nhập");
    expect(monthText(m({ status: null, due: null, gap: null }))).toBe("chưa đặt tỷ lệ");
  });
  it("counts the months met out of those judged", () => {
    expect(shareSummary([m({}), m({ status: "short" }), m({ status: "unknown" }), m({ status: "no_income" })])).toBe("1/2 tháng đủ tỷ lệ; 1 tháng chưa kết luận.");
    expect(shareSummary([m({ status: null })])).toBeNull();
  });
  it("names the money that left and the part still without a reason", () => {
    expect(leftText(y({}))).toBe("Năm 2026: rút 5.000.000 đ, trong đó 2.000.000 đ rời vòng đầu tư (chi tiêu 2.000.000 đ).");
    expect(leftText(y({ left: "0", by: { asset: "3000000", accumulation: "0", spend: "0", debt: "0" }, untagged: "2000000" }))).toBe("Năm 2026: rút 5.000.000 đ, chưa thấy khoản nào rời vòng đầu tư; 2.000.000 đ chưa chọn mục đích.");
  });
  it("reads a share above 0 and up to 100, or blank", () => {
    expect(readShare("40")).toEqual({ ok: "40" });
    expect(readShare("32,5")).toEqual({ ok: "32.5" });
    expect(readShare(" ")).toEqual({ ok: null });
    for (const bad of ["0", "101", "abc"]) expect(readShare(bad)).toHaveProperty("error");
  });
});
