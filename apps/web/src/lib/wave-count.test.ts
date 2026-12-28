import { describe, expect, it } from "vitest";
import { type CountBar, type Pick, addPick, countChecks, readPicks } from "./wave-count";

const bar = (i: number, h: number, l: number, v = 100): CountBar => ({ t: `2026-01-${String(i + 1).padStart(2, "0")}`, o: String(l), h: String(h), l: String(l), c: String(h), v });
/** One candle every three sessions at the given price, quiet ones on the way: turns stay apart, so nothing near a press outdoes them. */
function chart(turns: number[], volumes: number[] = []): CountBar[] {
  const bars: CountBar[] = [];
  turns.forEach((p, k) => {
    if (k > 0) for (const part of [1 / 4, 1 / 2, 3 / 4]) { const mid = turns[k - 1] + (p - turns[k - 1]) * part; bars.push(bar(bars.length, mid, mid, volumes[k - 1] ?? 100)); }
    bars.push(bar(bars.length, p, p, volumes[k - 1] ?? 100));
  });
  return bars;
}
function picked(turns: number[], volumes?: number[]) {
  const bars = chart(turns, volumes);
  let picks: Pick[] = [];
  turns.forEach((p, k) => { const got = addPick(bars, picks, { t: bars[k * 4].t, p }, turns[1] > turns[0]); if ("why" in got) throw new Error(got.why); picks = got.picks; });
  return { bars, picks };
}
const told = (turns: number[], volumes?: number[]) => { const { bars, picks } = picked(turns, volumes); return countChecks(bars, picks); };
const rule = (turns: number[], id: string) => told(turns).checks.find((c) => c.id === id);
const GOOD = [100, 120, 105, 150, 130, 160];

describe("the owner's own count", () => {
  it("keeps the three rules, and says the share the second and fourth waves give back", () => {
    const out = told(GOOD);
    expect([out.broken, out.rising, out.checks.filter((c) => c.kind === "rule").map((c) => c.state)]).toEqual([0, true, ["ok", "ok", "ok"]]);
    expect(rule(GOOD, "second")!.text).toBe("Sóng 2 lùi lại 75% sóng 1, chưa qua điểm đầu sóng 1.");
    expect(rule(GOOD, "back4")!.text).toContain("Sóng 4 lùi lại 44% sóng 3");
  });
  it("names each broken rule", () => {
    expect(rule([100, 120, 99], "second")).toMatchObject({ state: "bad" });
    expect(rule([100, 130, 110, 135, 131, 160], "third")).toMatchObject({ state: "bad" });
    expect(rule([100, 120, 105, 150, 118], "fourth")).toMatchObject({ state: "bad" });
    expect(told([100, 120, 105, 150, 118]).broken).toBe(1);
  });
  it("does not judge a rule before its points are there", () => {
    expect(rule([100, 120, 105, 150], "third")).toMatchObject({ state: "wait" });
    expect(rule([100, 120, 105, 150], "fourth")).toMatchObject({ state: "wait" });
    expect(told([100, 120]).checks.filter((c) => c.kind === "rule").every((c) => c.state === "wait")).toBe(true);
  });
  it("counts a fall the same way, turned over", () => {
    const fall = told([200, 180, 195, 150, 170, 140]);
    expect([fall.rising, fall.broken]).toEqual([false, 0]);
    expect(told([200, 180, 195, 150, 181, 140]).broken).toBe(1);
    expect(fall.checks.some((c) => c.kind === "volume")).toBe(false);  // the lesson's volume table is for a rise
  });
  it("compares the average volume of the waves, and is silent when a candle has none", () => {
    const state = (v: number[]) => told(GOOD, v).checks.filter((c) => c.kind === "volume").map((c) => c.state);
    expect(state([100, 80, 200, 90, 150])).toEqual(["ok", "ok", "ok", "ok"]);
    expect(state([100, 120, 200, 90, 250])).toEqual(["off", "ok", "ok", "off"]);
    const { bars, picks } = picked(GOOD);
    const none = countChecks(bars.map((b) => ({ ...b, v: undefined })), picks);
    expect(none.checks.filter((c) => c.kind === "volume").map((c) => c.text)).toEqual(["Nến của mã này không đủ khối lượng để so."]);
  });
  it("points out a candle further than a turn inside the two waves beside it", () => {
    const { bars, picks } = picked(GOOD);
    const spiked = bars.map((b, i) => (i === 6 ? { ...b, h: "125" } : b));
    expect(countChecks(spiked, picks).checks.find((c) => c.id === "past1")!.text).toContain("cao hơn điểm 1");
  });
});

describe("picking the points", () => {
  const bars = chart(GOOD);
  it("takes the furthest candle within two of the press, high and low in turn", () => {
    const first = addPick(bars, [], { t: bars[1].t, p: 104 });
    expect(first).toEqual({ picks: [{ t: bars[0].t, side: "low" }] });
    const second = addPick(bars, (first as { picks: Pick[] }).picks, { t: bars[5].t, p: 90 });
    expect((second as { picks: Pick[] }).picks[1]).toEqual({ t: bars[4].t, side: "high" });
  });
  it("refuses a point before the last one, one the wrong way, and a seventh", () => {
    const { picks } = picked(GOOD);
    expect(addPick(bars, picks.slice(0, 3), { t: bars[2].t, p: 150 })).toEqual({ why: "Điểm 3 phải nằm sau điểm 2 (09/01/2026)." });
    const flat = [bar(0, 100, 100), bar(1, 99, 99), bar(2, 98, 98), bar(3, 97, 97)];
    expect(addPick(flat, [{ t: String(flat[0].t), side: "low" }], { t: flat[3].t, p: 97 })).toEqual({ why: "Điểm 1 phải cao hơn điểm 0." });
    expect(addPick(bars, picks, { t: bars[20].t, p: 1 })).toEqual({ why: "Đã đủ 6 điểm." });
  });
  it("forgets a kept count whose candles are gone from the chart or whose shape is not one", () => {
    const { picks } = picked(GOOD);
    expect(readPicks(JSON.stringify(picks), bars)).toEqual(picks);
    expect([readPicks(JSON.stringify(picks), bars.slice(3)), readPicks("{", bars), readPicks('[{"t":1}]', bars), readPicks(null, bars)]).toEqual([[], [], [], []]);
  });
});
