import { describe, expect, it } from "vitest";
import { ownMultiple } from "./fair-value-view";

describe("ownMultiple", () => {
  it("shows today's multiple beside its own five-year median, as the index rows do", () => {
    expect(ownMultiple({ now: "5.72", median_3y: "6.37", median_5y: "6.22", lower_3y: "4/37" }))
      .toEqual({ now: "5,72", median: "trung vị 5 năm 6,22" });
  });
  it("says a loss and a short history instead of leaving a bare dash", () => {
    expect(ownMultiple({ now: null, median_3y: "8", median_5y: "9.5", lower_3y: null })).toEqual({ now: "lỗ 4 quý", median: "trung vị 5 năm 9,50" });
    expect(ownMultiple({ now: "3", median_3y: "2.5", median_5y: null, lower_3y: "1/20" })).toEqual({ now: "3,00", median: "trung vị 3 năm 2,50" });
    expect(ownMultiple(null)).toBeNull();
    expect(ownMultiple(undefined)).toBeNull();
  });
});
