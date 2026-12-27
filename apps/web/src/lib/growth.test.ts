import { expect, it } from "vitest";
import { growthText } from "./growth";

it("growth is a percentage, and a number of times once it is above 1.000%", () => {
  expect(growthText("0.1984")).toBe("+19,8%");
  expect(growthText("-0.387")).toBe("−38,7%");
  expect(growthText("0")).toBe("0,0%");
  expect(growthText("10")).toBe("+1000,0%");
  expect(growthText("19.039")).toBe("gấp 20 lần");
  expect(growthText("270.0541")).toBe("gấp 271 lần");
  expect(growthText("-27.5")).toBe("−2750,0%");  // a fall below a loss is never "times"
  expect(growthText(null)).toBe("—");
});
