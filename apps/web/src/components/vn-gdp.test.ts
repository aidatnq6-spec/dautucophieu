import { describe, expect, it } from "vitest";
import { placeText } from "./vn-gdp";

describe("placeText", () => {
  it("says the last year at least as high, and the rank since 1996", () => {
    expect(placeText({ rank: 2, of: 31, highest_since: { year: 1996, value: "9.34" }, first: 1985 }))
      .toBe("Nếu đạt: cao nhất kể từ 1996 (9,34%); đứng thứ 2 trong 31 năm từ 1996.");
  });
  it("says when a forecast is above every year given", () => {
    expect(placeText({ rank: 1, of: 31, highest_since: null, first: 1985 })).toBe("Nếu đạt: cao hơn mọi năm có số liệu (từ 1985); đứng thứ 1 trong 31 năm từ 1996.");
  });
});
