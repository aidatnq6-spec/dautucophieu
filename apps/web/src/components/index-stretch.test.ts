import { describe, expect, it } from "vitest";
import { type Stretch, stretchNow, stretchTexts } from "./index-stretch";

const spell = { from: "2016-07", to: "2018-04", open: false, months: 22, change: 0.6103, after3: 0.0361, after12: 0.2013 };
const view: Stretch = { since: "2001-10", month: "2026-11", now: 43.4, line: 85, count: 2, longest: 22, spells: [{ ...spell, from: "2007-01", to: "2007-03", months: 3, change: -0.02, after12: -0.1894 }, spell],
  hot: { n: 86, median: 0.0192, rose: 0.5814 }, usual: { n: 299, median: 0.0123, rose: 0.5619 } };

describe("the months of a high Stochastic", () => {
  it("say where the index is now", () => {
    expect(stretchNow(view)).toBe("Hết tháng 11/2026, Stochastic tháng của VN-Index là 43,4, ngoài vùng từ 85.");
    expect(stretchNow({ ...view, now: 91, spells: [{ ...spell, open: true, months: 5 }] })).toContain("trong vùng từ 85 đã 5 tháng");
  });
  it("set the lesson beside what happened, counting only what is known", () => {
    const [ran, year, near] = stretchTexts(view);
    expect(ran).toContain("2 đợt kéo dài đến 22 tháng, VN-Index cao hơn trong 1 đợt");
    expect(year).toContain("1/2 đợt");
    expect(near).toContain("+1,9%, 58% số lần cao hơn (86 tháng); mọi tháng: +1,2%, 56%");
    expect(stretchTexts({ ...view, spells: [view.spells[0], { ...spell, after12: null }] })[1]).toContain("0/1 đợt");
    expect(stretchTexts({ ...view, spells: [], count: 0, longest: null })).toEqual(["Chưa có đợt nào."]);
  });
});
