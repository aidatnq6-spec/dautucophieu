import { expect, it } from "vitest";
import { hindsight, readPicks } from "./model-portfolios";

it("reads tickers with shares, or spreads evenly without them", () => {
  expect(readPicks("fpt 40; MBB 30%\nREE 30")).toEqual([{ symbol: "FPT", weight: "40" }, { symbol: "MBB", weight: "30" }, { symbol: "REE", weight: "30" }]);
  const even = readPicks("FPT, SSI, HPG") as { weight: string }[];
  expect(even.map((p) => p.weight)).toEqual(["33.34", "33.33", "33.33"]);
  expect(readPicks("FPT 40; MBB 30")).toEqual({ error: "Phần trăm phải cộng thành 100, hiện là 70,0." });
  expect(readPicks("FPT 40; MBB")).toHaveProperty("error");
  expect(readPicks("FPT; FPT")).toEqual({ error: "Có mã bị nhập hai lần." });
  expect(readPicks(" ")).toHaveProperty("error");
});

it("says when a basket was picked knowing how it went", () => {
  const b = { id: "m", name: "x", start: "2026-01-05", created_on: "2026-12-26", picks: [] };
  expect(hindsight(b)).toContain("đã biết kết quả");
  expect(hindsight({ ...b, start: "2026-12-26" })).toBeNull();
});
