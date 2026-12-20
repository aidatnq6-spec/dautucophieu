import { describe, expect, it } from "vitest";
import { fallsText, untilText } from "./sector-correlation";

describe("Tương quan ngành với VN-Index", () => {
  it("sets the sector's falls beside the index's", () => {
    expect(fallsText({ so_phien: 36, nganh: "-0.38", vn_index: "-1.92" })).toMatch(/^[-−]0,38% \(VN-Index [-−]1,92%, 36 phiên\)$/);
    expect(fallsText(null)).toBe("–");
  });
  it("says the sessions the figures end on when the sectors differ", () => {
    expect(untilText(["2026-12-18", null, "2026-12-15"])).toBe("Số tính đến phiên 15/12/2026 – 18/12/2026 tùy ngành, vì giá các mã được làm mới lần lượt.");
    expect(untilText(["2026-12-18"])).toBe("Số tính đến phiên 18/12/2026.");
    expect(untilText([null])).toBe("");
  });
});
