import { describe, expect, it } from "vitest";
import { dayText, stepsText } from "./fed-path";

describe("fed path", () => {
  it("names the 0.25-point moves from today's range", () => {
    expect(stepsText(2)).toBe("2 lần tăng 0,25");
    expect(stepsText(-2)).toBe("2 lần giảm 0,25");
    expect(stepsText(0)).toBe("giữ nguyên");
    expect(stepsText(null)).toBe("—");
  });
  it("writes the day the Vietnamese way", () => {
    expect(dayText("2026-12-09")).toBe("09/12/2026");
  });
});
