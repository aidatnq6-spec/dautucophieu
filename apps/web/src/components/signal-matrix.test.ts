import { describe, expect, it } from "vitest";
import { briefStates, GROUPS, groupState, matrixRows, tone } from "./signal-matrix";

const row = (symbol: string, values: Record<string, string | string[] | null>, sector = "Ngân hàng") => ({ symbol, sector, values, missing: {} });
const [value, fundamental, flow] = GROUPS;

describe("tone", () => {
  it("reads each signal in its own direction, and an overbought RSI as neither", () => {
    expect(tone("verdict", "cheap")).toBe(1);
    expect(tone("verdict", "expensive")).toBe(-1);
    expect(tone("quality", "medium")).toBe(0);
    expect(tone("foreign20", "sell")).toBe(-1);
    expect(tone("rsi_d", "overbought")).toBe(0);
    expect(tone("chain", ["tailwind", "headwind"])).toBe(0);
    expect(tone("chain", ["tailwind"])).toBe(1);
    expect(tone("macd_w", null)).toBeNull();
  });
});

describe("groupState", () => {
  it("is the side with more signals, and none when no signal in the group has data", () => {
    expect(groupState(flow, row("A", { foreign20: "buy", macd_w: "up", macd_d: "down" }).values)).toBe(1);
    expect(groupState(flow, row("A", { foreign20: "buy", macd_w: "down" }).values)).toBe(0);
    expect(groupState(fundamental, row("A", { quality: "weak", chain: null }).values)).toBe(-1);
    expect(groupState(value, row("A", {}).values)).toBeNull();
  });
});

describe("matrixRows", () => {
  const rows = [row("BBB", { verdict: "cheap", quality: "strong", foreign20: "sell" }), row("AAA", { verdict: "cheap", quality: "strong", foreign20: "buy" }),
    row("CCC", { verdict: "expensive" }, "Thép"), row("DDD", {})];
  it("puts the tickers most groups agree on first, the fewest against next, then by name; no score is added up", () => {
    const out = matrixRows(rows, { minGroups: 0, sector: "" });
    expect(out.map((r) => r.symbol)).toEqual(["AAA", "BBB", "DDD", "CCC"]);
    expect(out[0]).toMatchObject({ good: 3, bad: 0 });
    expect(out[1]).toMatchObject({ good: 2, bad: 1 });
  });
  it("narrows to tickers with enough groups agreeing, and to one sector", () => {
    expect(matrixRows(rows, { minGroups: 3, sector: "" }).map((r) => r.symbol)).toEqual(["AAA"]);
    expect(matrixRows(rows, { minGroups: 0, sector: "Thép" }).map((r) => r.symbol)).toEqual(["CCC"]);
  });
  it("narrows to the held tickers or the others, with the other filters", () => {
    const held = [row("AAA", { verdict: "cheap", quality: "strong", foreign20: "buy", held: "yes" }), row("BBB", { held: "no" }), row("CCC", { held: "yes" })];
    expect(matrixRows(held, { minGroups: 0, sector: "", held: "held" }).map((r) => r.symbol)).toEqual(["AAA", "CCC"]);
    expect(matrixRows(held, { minGroups: 0, sector: "", held: "not_held" }).map((r) => r.symbol)).toEqual(["BBB"]);
    expect(matrixRows(held, { minGroups: 3, sector: "", held: "held" }).map((r) => r.symbol)).toEqual(["AAA"]);
  });
});


describe("Chiến lược & vốn (CGBA buổi 4, 15/12/2026)", () => {
  it("shows Ma trận BCG, Cấu trúc vốn and short-term funding with warnings red, counted in no group", () => {
    const strategy = GROUPS.find((g) => g.id === "strategy");
    expect(strategy?.counted).toBe(false);
    expect(strategy?.columns.map((c) => c.key)).toEqual(["bcg", "capital", "short_funds", "roic_wacc"]);
    expect(tone("roic_wacc", "destroy")).toBe(-1);  // ROIC dưới WACC (16/12/2026)
    expect(tone("roic_wacc", "create")).toBe(0);
    expect(tone("capital", "over_risk")).toBe(-1);
    expect(tone("capital", "over_dividend")).toBe(-1);
    expect(tone("capital", "room")).toBe(0);
    expect(tone("short_funds", "yes")).toBe(-1);
    expect(tone("bcg", "dog")).toBe(0);
    const out = matrixRows([row("AAA", { verdict: "cheap", capital: "over_risk", short_funds: "yes" })], { minGroups: 0, sector: "" });
    expect(out[0]).toMatchObject({ good: 1, bad: 0 });
  });
});

describe("Bội số lệch ngành in Định giá (owner, 16/12/2026)", () => {
  it("puts P/E and P/B against the group beside the verdict, high red, low and within neutral", () => {
    expect(value.columns.map((c) => c.key)).toEqual(["verdict", "pe_sector", "pb_sector", "implied_growth"]);
    expect(tone("pe_sector", "high")).toBe(-1);
    expect(tone("pb_sector", "high")).toBe(-1);
    expect(tone("pe_sector", "low")).toBe(0);
    expect(tone("pb_sector", "within")).toBe(0);
    expect(tone("pb_sector", "high_roe")).toBe(0);
    expect(tone("pe_sector", "high_drop")).toBe(0);  // P/E high on a sunken profit (16/12/2026)  // P/B high because of a ROE above the group's (16/12/2026)
  });
  it("counts in the Định giá group: a cheap verdict with an abnormally high P/E is neither side", () => {
    expect(groupState(value, row("A", { verdict: "cheap", pe_sector: "high", pb_sector: "within" }).values)).toBe(0);
    expect(groupState(value, row("A", { verdict: "cheap", pe_sector: "low", pb_sector: null }).values)).toBe(1);
  });
});

describe("Tăng trưởng ngầm định in Định giá (owner, 16/12/2026)", () => {
  it("reds a price that needs FCFF to grow above the long-term growth forever, and leaves negative and low neutral", () => {
    expect(tone("implied_growth", "high")).toBe(-1);
    expect(tone("implied_growth", "low")).toBe(0);
    expect(tone("implied_growth", "negative")).toBe(0);
    expect(groupState(value, row("A", { verdict: "cheap", implied_growth: "high" }).values)).toBe(0);
  });
});

it("the counted groups read in one line, with a sign each and a dot when nothing is known", () => {
  expect(briefStates([1, -1, 0]).map((b) => b.text)).toEqual(["Giá +", "Cơ bản −", "Dòng tiền 0"]);
  expect(briefStates([null, 1, 1])[0].text).toBe("Giá ·");
});
