import { expect, it } from "vitest";
import { hitText, readLevels } from "./stock-levels";

it("reads the two prices, empty ones as none", () => {
  expect(readLevels({ up: "85.000", up_action: " chốt một phần ", down: "", down_action: "" })).toEqual({ up: "85000", up_action: "chốt một phần", down: null, down_action: "" });
  expect(readLevels({ up: "60.000", up_action: "", down: "60.000", down_action: "" })).toEqual({ error: "Mức trên phải cao hơn mức dưới." });
  expect(readLevels({ up: "0", up_action: "", down: "", down_action: "" })).toHaveProperty("error");
});

it("says which level was reached and what the owner meant to do", () => {
  const levels = { up: "85000", up_action: "chốt một phần", down: "50000", down_action: "" };
  expect(hitText("FPT", { price: "86000", levels, hit: "up" })).toBe("FPT đã lên tới mức 85.000 đ bạn đặt. Bạn định: chốt một phần.");
  expect(hitText("FPT", { price: "49000", levels, hit: "down" })).toBe("FPT đã xuống tới mức 50.000 đ bạn đặt.");
  expect(hitText("FPT", { price: "60000", levels, hit: null })).toBeNull();
});
