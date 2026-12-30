import { describe, expect, it } from "vitest";
import { entryRecord } from "./entry-record";

describe("Số đo công thức vào lệnh (Elliott, Bài 20)", () => {
  it("tells a finished count what the lesson's entries did beside a session like it", () => {
    expect(entryRecord("impulse", true)).toMatch(/42% đến 61%.*38% đến 58%.*chưa phải lý do để bán/);
    expect(entryRecord("narrowing", true)).toMatch(/36%.*33%.*27%.*33%/);
    expect(entryRecord("widening", true)).toBe(entryRecord("narrowing", true));
    expect(entryRecord("narrowing", false)).toMatch(/29%.*35%.*40%.*26%/);
  });
  it("tells each correction its own numbers", () => {
    for (const flat of ["regular", "running", "expanded"] as const) expect(entryRecord(flat, true)).toMatch(/59%.*61%/);
    expect(entryRecord("zigzag", true)).toMatch(/56%.*53%/);
    expect(entryRecord("contracting", true)).toMatch(/33%.*29%.*30 lần/);
  });
  it("says so where nothing was measured, and is silent while there is no pattern", () => {
    for (const [kind, rising] of [["impulse", false], ["zigzag", false], ["elongated", true]] as const) expect(entryRecord(kind, rising)).toContain("chưa đo");
    expect([entryRecord("none", true), entryRecord(null, true)]).toEqual([null, null]);
  });
});
