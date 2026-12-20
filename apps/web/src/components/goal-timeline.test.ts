import { describe, expect, it } from "vitest";
import { planOf, rowText } from "./goal-timeline";

const G = { id: "a", name: "Sinh con", due: "2028-06-01", amount: "200.000.000", funded: "" };
const D = { goals: [G], available: "", monthly: "", loans_apart: false };

describe("Kế hoạch mục tiêu lớn", () => {
  it("keeps a blank monthly amount as the average, and names what cannot be read", () => {
    expect(planOf(D)).toEqual({ ok: { goals: [{ ...G, amount: "200000000", funded: "0" }], available: "0", monthly: null, loans_apart: false } });
    expect(planOf({ ...D, goals: [{ ...G, due: "" }] })).toEqual({ error: "Sinh con: chưa có ngày cần tiền." });
    expect(planOf({ ...D, goals: [{ ...G, name: " " }] })).toEqual({ error: "Mục tiêu 1: chưa có tên." });
    expect(planOf({ ...D, goals: [{ ...G, amount: "abc" }] })).toEqual({ error: "Sinh con: số tiền cần là số đồng lớn hơn 0." });
    expect(planOf({ ...D, monthly: "x" })).toHaveProperty("error");
  });
  it("says why a goal is short", () => {
    const r = { id: "a", name: "Nhà", due: "2028-12-01", months: 24, need: 200e6, have: 140e6, short: 60e6, alone: true };
    expect(rowText(r)).toMatch(/^thiếu 60\.000\.000\sđ, vì tiền đã dùng cho mục tiêu trước$/);
    expect(rowText({ ...r, have: 250e6, short: 0, alone: false })).toMatch(/^đủ, còn dư 50\.000\.000\sđ$/);
  });
});
