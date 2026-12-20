import { describe, expect, it } from "vitest";
import { limitText, rangeText, roomText } from "./public-debt";

describe("Nợ công (20/12/2026)", () => {
  it("shows a figure as published, both ends of a range, or a dash", () => {
    expect(rangeText(["34.0"])).toBe("34,0%");
    expect(rangeText(["35", "36"])).toBe("35,0–36,0%");
    expect(rangeText(null)).toBe("—");
  });
  it("gives the room under the ceiling in points", () => {
    expect(roomText(["26"])).toBe("26,0 điểm");
    expect(roomText(["24", "25"])).toBe("24,0–25,0 điểm");
    expect(roomText(["-2"])).toBe("vượt trần 2,0 điểm");
  });
  it("names the ceiling, the warning level and the resolution of a period", () => {
    expect(limitText({ tu: 2026, den: 2030, no_cong: "60", canh_bao: "50", nguon: { ten: "Nghị quyết thử", link: "https://x.vn" } }))
      .toBe("2026–2030: trần 60% GDP, cảnh báo từ 50%");
  });
});
