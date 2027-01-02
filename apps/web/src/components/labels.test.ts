import { expect, it } from "vitest";
import { NOTE_TEXT, priceSource } from "./labels";

it("names VNDirect as the source of the stored prices, whose id keeps its old name", () => {
  expect(priceSource("vnstock_adjusted")).toBe("VNDirect, giá đã điều chỉnh");
  expect(priceSource("vnstock_adjusted", "2026-11-12")).toBe("Vnstock, giá đã điều chỉnh");  // a brief kept from before the change
  expect(priceSource("synthetic")).toBe("synthetic");
  expect(NOTE_TEXT("market_provenance:vnstock_adjusted")).toBe("Nguồn giá: VNDirect, giá đã điều chỉnh");
});
