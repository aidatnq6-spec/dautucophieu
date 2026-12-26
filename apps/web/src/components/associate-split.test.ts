import { describe, expect, it } from "vitest";
import { type SplitRow, scopeNote, splitReading, ty } from "./associate-split";

const row = (extra: Partial<SplitRow>): SplitRow => ({ symbol: "AAA", quarter: "2026-Q3", reading: "partly", now: { parent: "1", associates: "1" }, base: { parent: "1", associates: "1" },
  change: { parent: "1", associates: "1", own: "0", minority: "0" }, growth: null, part_of_rise: "0.5378", part_of_profit: null, scope: [], ...extra });

describe("associate split", () => {
  it("writes tỷ whole, with the sign on a change and no signed zero", () => {
    expect(ty("2723122579228")).toBe("2.723");
    expect(ty("666070886499", true)).toBe("+666");
    expect(ty("-838299110000", true)).toBe("−838");
    expect(ty("-400000000", true)).toBe("0");
  });
  it("says what share of the rise the associates made, and names a trace as a trace", () => {
    expect(splitReading(row({}))).toBe("Liên kết góp 53,7% mức tăng");
    expect(splitReading(row({ part_of_rise: "0.0038" }))).toContain("dưới 1%");
    expect(splitReading(row({ reading: "only_associates", part_of_rise: null }))).toContain("Chỉ tăng nhờ liên kết");
  });
  it("warns when the scope of consolidation changed, with the day when it was read", () => {
    expect(scopeNote(row({}))).toBeNull();
    expect(scopeNote(row({ scope: [{ kind: "phuong_phap", date: "2026-01-01", text: "x" }, { kind: "ra", date: null, text: "y" }] })))
      .toContain("(đổi cách hợp nhất một công ty từ 01/01/2026; một công ty con rời tập đoàn)");
    const joined = [{ kind: "vao", date: null, text: "x" }];
    expect(scopeNote(row({ scope: joined }))).not.toContain("tự làm ra giảm");
    expect(scopeNote(row({ scope: joined, change: { parent: "1", associates: "2", own: "-1", minority: "0" } }))).toContain("tự làm ra giảm");
  });
});
