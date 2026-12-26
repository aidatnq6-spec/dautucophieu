import { expect, it } from "vitest";
import { type Falls, edges, fallsText, fromPeak, readLines } from "./index-zones";

const line = (floor: string, stocks: string, reason = "") => ({ floor, stocks, reason });

it("reads the bands downwards, the last without a floor, and names what is wrong", () => {
  expect(readLines([line("1.900", "50", " đắt "), line("1.600", "70"), line("", "90")])).toEqual({ zones: [{ floor: "1900", stocks: 50, reason: "đắt" }, { floor: "1600", stocks: 70, reason: "" }, { floor: null, stocks: 90, reason: "" }] });
  expect(readLines([line("1.600", "50"), line("1.900", "70"), line("", "90")])).toEqual({ error: "Vùng 2: mức điểm phải thấp hơn vùng trên." });
  expect(readLines([line("", "50"), line("", "90")])).toEqual({ error: "Vùng 1: nhập mức điểm thấp nhất." });
  expect(readLines([line("1.600", "50"), line("", "120")])).toEqual({ error: "Vùng 2: tỷ lệ là số nguyên từ 0 đến 100." });
});

it("names a band by its edges and offers floors from the year's peak, never the shares", () => {
  expect([edges({ floor: "1900", ceiling: null }), edges({ floor: "1600", ceiling: "1900" }), edges({ floor: null, ceiling: "1600" })]).toEqual(["Từ 1.900 trở lên", "1.600 đến dưới 1.900", "Dưới 1.600"]);
  expect(fromPeak("1932.4").map((l) => l.floor)).toEqual(["1.740", "1.550", "1.350", ""]);
  expect(fromPeak("1932.4").every((l) => l.stocks === "")).toBe(true);
});

it("counts how often high beta fell behind", () => {
  const r = (low: string, high: string) => ({ date: "2020-03-11", index_level: "811.35", low, high, index: "0.1", count: 28 });
  const f: Falls = { after: 120, stocks: 100, rows: [{ ...r("0.28", "0.18"), bottom: r("0.4", "0.5") }, { ...r("0.01", "0.02"), bottom: null }] };
  expect(fallsText(f)).toContain("thua nhóm beta thấp 1/2 lần");
  expect(fallsText(f)).toContain("Mua đúng đáy: nhóm beta cao hơn 1/1 lần");
});
