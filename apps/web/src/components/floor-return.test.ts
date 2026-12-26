import { describe, expect, it } from "vitest";
import { type FloorYear, annual, PROFILES, fromTargets, mixed, nearestProfile, readWeights, run, worstWindow } from "./floor-return";

const y = (year: number, deposit: number, bond: number, gold: number, stocks: number, keep = 1): FloorYear => ({ year, deposit: String(deposit), bond: String(bond), gold: String(gold), stocks: String(stocks), funds: 3, cpi: "0.03", dividend: "0.02", gold_keep: String(keep) });
const HALF = { deposit: 50, bond: 0, gold: 0, stocks: 50 };
const YEARS = [y(2021, 0, 0, 0, 1), y(2022, 0, 0, 0, -0.5), y(2023, 0.1, 0, 0, 0.1)];

describe("để yên và chia lại", () => {
  it("lets the parts drift when left alone, and sets them back each year when rebalanced", () => {
    const hold = run(YEARS, HALF, false), back = run(YEARS, HALF, true);
    expect(hold.years.map((r) => Number(r.toFixed(4)))).toEqual([0.5, -0.3333, 0.1]);  // 50 + 100, then 50 + 50
    expect(back.years.map((r) => Number(r.toFixed(4)))).toEqual([0.5, -0.25, 0.1]);
    expect(hold.end).toBeCloseTo(1.1, 10);
    expect(hold.shares.stocks).toBeCloseTo(0.5, 10);
  });
  it("averages by compounding, and finds the worst stretch", () => {
    expect(annual(1.21, 2)).toBeCloseTo(0.1, 10);
    expect(worstWindow(YEARS, HALF, 2)).toEqual({ from: 2022, to: 2023, rate: expect.closeTo(Math.sqrt(0.825) - 1, 10), count: 2, lost: 1 });  // 25 + 50, then both up 10%
    expect(worstWindow(YEARS, HALF, 5)).toBeNull();
  });
});

describe("bốn hồ sơ mẫu", () => {
  it("each comes to 100, and the nearest goes by the share of stocks", () => {
    for (const p of PROFILES) expect(Object.values(p.mix).reduce((a, b) => a + b, 0)).toBe(100);
    expect([0, 0.1, 0.25, 0.35, 0.5, 0.6].map(nearestProfile)).toEqual(["Thận trọng", "Thận trọng", "Thận trọng vừa phải", "Cân bằng", "Cân bằng", "Tăng trưởng mạnh"]);
  });
});

describe("bán vàng", () => {
  it("brings the buying price of the last year only, on the gold held by then", () => {
    const r = run([y(2021, 0, 0, 1, 0, 0.5), y(2022, 0, 0, 0, 0, 0.9)], { deposit: 50, bond: 0, gold: 50, stocks: 0 }, false);
    expect([r.end, r.net]).toEqual([1.5, expect.closeTo(1.4, 10)]);
    expect(worstWindow([y(2021, 0, 0, 0, 0, 0.9)], { deposit: 0, bond: 0, gold: 100, stocks: 0 }, 1)?.rate).toBeCloseTo(-0.1, 10);
  });
});

describe("so với sổ", () => {
  const layers = { deposit: "0.01", bond: null, gold: "0.1", stocks: "-0.02", funds: 0, dividend: null };
  it("mixes the layers of one span, and needs only those with a weight", () => {
    expect(mixed(layers, { deposit: 40, bond: 0, gold: 10, stocks: 50 })).toBeCloseTo(0.004, 10);
    expect(mixed(layers, { deposit: 30, bond: 10, gold: 10, stocks: 50 })).toBeNull();
  });
});

describe("tỷ trọng", () => {
  it("must be four numbers coming to 100", () => {
    expect(readWeights({ deposit: "30", bond: "10", gold: "10", stocks: "50" })).toEqual({ ok: { deposit: 30, bond: 10, gold: 10, stocks: 50 } });
    expect(readWeights({ deposit: "33,3", bond: "33,3", gold: "33,4", stocks: "0" })).toHaveProperty("ok");
    expect(readWeights({ deposit: "30", bond: "10", gold: "10", stocks: "40" })).toEqual({ error: "Tổng đang là 90%, cần đúng 100%." });
    expect(readWeights({ deposit: "", bond: "10", gold: "10", stocks: "80" })).toHaveProperty("error");
  });
  it("takes the owner's mix without crypto, which has no figures here", () => {
    expect(fromTargets({ deposit: "20", bond: "5", gold: "15", stocks: "60", crypto: "0" })).toEqual({ deposit: "20", bond: "5", gold: "15", stocks: "60" });
    expect(fromTargets({ deposit: "20", bond: "5", gold: "15", stocks: "55", crypto: "5" })).toBeNull();
  });
});
