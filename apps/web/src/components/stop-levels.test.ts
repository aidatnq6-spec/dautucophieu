import { afterEach, describe, expect, it, vi } from "vitest";
import { HELD_RECORD, levelText, PASSED_RECORD, readStop, STOP_RECORD } from "./stop-levels";

afterEach(() => vi.unstubAllGlobals());

describe("Điểm dừng lỗ", () => {
  it("tells the level, how far it is and the money lost there", () => {
    expect(levelText("Đáy cũ", { level: "85.00", on: "2026-12-04", away: "-0.1500", loss: "7500000" })).toMatch(/^Đáy cũ 04\/12\/2026: 85,00, thấp hơn 15,0%, lỗ khoảng 7\.500\.000/);
  });
  it("gives both sides of cutting and no advice", () => {
    expect(STOP_RECORD).toMatch(/82%.*35%.*29%.*6%/);
    expect(STOP_RECORD).not.toMatch(/nên |hãy /);
  });
  it("sets the passed high against the old low, both ways", () => {
    expect(PASSED_RECORD).toMatch(/dưới đỉnh cũ: 76%.*27%.*8,7%.*Dưới đáy cũ: 29%.*4%.*20,7%/);
    expect(PASSED_RECORD).not.toMatch(/nên |hãy /);
  });
  it("tells what holding on past the level did, and gives no advice (Elliott, Bài 18)", () => {
    expect(HELD_RECORD).toMatch(/38%.*49%.*11,5%.*18,6%.*9,4%.*29,3%/);
    expect(HELD_RECORD).not.toMatch(/nên |hãy /);
  });
  it("reads back only a plain level", () => {
    const kept: Record<string, string> = { "thesis-stop-FPT": "85.00", "thesis-stop-ACB": "x" };
    vi.stubGlobal("window", { localStorage: { getItem: (k: string) => kept[k] ?? null } });
    expect([readStop("FPT"), readStop("ACB"), readStop("VCB")]).toEqual(["85.00", null, null]);
  });
});
