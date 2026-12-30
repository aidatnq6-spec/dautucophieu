import { describe, expect, it } from "vitest";
import { middleText, ofYears } from "./seasons";

describe("Mùa vụ của một mã", () => {
  it("tells years counted, and that a month has none", () => {
    expect([ofYears(5, 14), ofYears(0, 0)]).toEqual(["5/14 năm", "chưa có"]);
    expect([middleText(0.0312), middleText(-0.02), middleText(0), middleText(null)]).toEqual(["+3,1%", "−2,0%", "0,0%", "chưa có"]);
  });
});
