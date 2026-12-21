import { describe, expect, it } from "vitest";
import { since } from "./macro-chain";

describe("what a link's move is measured against", () => {
  it("names the base, and its distance when there is no point near a month back", () => {
    expect(since({ from: "2026-11-12", short_history: false, span_days: 35, long_span: false })).toBe("so với 12/11");
    expect(since({ from: "2026-10-22", short_history: false, span_days: 56, long_span: true })).toBe("so với 22/10, cách 56 ngày");
    expect(since({ from: "2026-12-01", short_history: true, span_days: 16, long_span: false })).toBe("chỉ có số từ 01/12");
  });
});
