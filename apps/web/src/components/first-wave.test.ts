import { describe, expect, it } from "vitest";
import { type Wave, balanceText, givenText, waveShort, waveState, waveSummary } from "./first-wave";

const wave: Wave = { state: "waiting", before: { t: "2026-09-10", price: 135 }, regained: 0.714, start: { t: "2026-10-01", price: 100 }, top: { t: "2026-10-20", price: 125 }, low: { t: "2026-11-02", price: 105 }, given: 0.8, gap: 0.05, passed: null, sessions: null, fell: false };
const passed: Wave = { ...wave, state: "passed", gap: -0.02, passed: "2026-12-22", sessions: 3 };

describe("sóng 1 và sóng 2", () => {
  it("names the level waited for and how far it is", () => {
    expect([waveSummary(wave), givenText(wave)]).toEqual(["chờ vượt đỉnh sóng 1 ở 125,00", "80%"]);
    expect(waveState(wave)).toMatch(/^Còn cách 5(,0+)?%, chờ đóng cửa trên 125,00$/);
  });
  it("calls the first wave balanced only once it took back the whole fall before it", () => {
    expect([0.714, 0.9999, 1, 1.14].map((regained) => balanceText({ regained }))).toEqual(["71%, chưa cân bằng", "99%, chưa cân bằng", "100%, đã cân bằng", "114%, đã cân bằng"]);
  });
  it("says when it was passed, and that the second low was lost since; then the record no longer stands beside it", () => {
    expect(waveSummary(passed)).toBe("đã vượt đỉnh sóng 1 ngày 22/12/2026");
    expect(waveState({ ...passed, sessions: 0 })).toBe("Đã đóng cửa trên 125,00 ngày 22/12/2026, phiên mới nhất");
    expect(waveState({ ...passed, fell: true })).toBe("Đã đóng cửa trên 125,00 ngày 22/12/2026, 3 phiên trước; sau đó đã thủng đáy sóng 2");
    expect(waveShort(passed)).toContain("từ giữa 2021 không còn rõ");
    expect(waveShort({ ...passed, fell: true })).toBeNull();
  });
});
