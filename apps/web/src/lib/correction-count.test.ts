import { describe, expect, it } from "vitest";
import { type CountBar, type Pick, addPick } from "./wave-count";
import { CORRECTION_LABELS, correctedWave, correctionChecks, waveBefore, triangleEntries, triangleLines, triangleVolume } from "./correction-count";

/** A candle at each turn and three on the way, so that nothing beside a press outdoes a turn. */
function picked(turns: number[], tail: number[] = []) {
  const levels = turns.flatMap((p, k) => (k === 0 ? [p] : [1, 2, 3, 4].map((i) => turns[k - 1] + ((p - turns[k - 1]) * i) / 4)));
  const bars: CountBar[] = [...levels, ...tail].map((p, i) => ({ t: new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10), o: String(p), h: String(p), l: String(p), c: String(p), v: 100 }));
  let picks: Pick[] = [];
  turns.forEach((p, k) => { const got = addPick(bars, picks, { t: bars[k * 4].t, p }, turns[1] > turns[0], CORRECTION_LABELS); if ("why" in got) throw new Error(got.why); picks = got.picks; });
  return { bars, picks };
}
const kind = (turns: number[]) => { const { bars, picks } = picked(turns); return correctionChecks(bars, picks).kind; };
const text = (turns: number[], id: string) => { const { bars, picks } = picked(turns); return correctionChecks(bars, picks).checks.find((c) => c.id === id)?.text; };
const down = (turns: number[]) => turns.map((v) => 400 - v);

describe("the name of a correction (Bài 03)", () => {
  // a rise from 100 to 200, then A at 160: 40 long
  const THREE: [string, number[]][] = [["regular", [100, 200, 160, 198, 158]], ["running", [100, 200, 160, 210, 165]], ["expanded", [100, 200, 160, 210, 150]],
    ["elongated", [100, 240, 210, 238, 155]], ["zigzag", [100, 200, 160, 180, 130]], ["none", [100, 200, 160, 180, 165]], ["none", [100, 200, 160, 194, 150]], ["none", [100, 200, 160, 198, 175]]];
  const FIVE: [string, number[]][] = [["contracting", [100, 200, 150, 190, 160, 180]], ["contracting", [100, 200, 150, 190, 160, 180, 168]], ["resistance", [100, 200, 150, 190, 165, 191]], ["support", [100, 200, 150, 190, 152, 175]],
    ["expanding", [100, 200, 170, 190, 160, 205]], ["running-triangle", [100, 200, 170, 210, 180, 200]], ["none", [100, 200, 150, 190, 151, 191]], ["none", [100, 200, 150, 190, 160, 180, 155]], ["none", [100, 200, 170, 190, 160, 205, 175]]];
  it.each(THREE)("three legs: %s", (name, turns) => { expect(kind(turns)).toBe(name); expect(kind(down(turns))).toBe(name); });
  it.each(FIVE)("five legs: %s", (name, turns) => {
    expect(kind(turns)).toBe(name);
    const turned = { resistance: "support", support: "resistance" }[name] ?? name;  // in a fall the flat edge is on the other side
    expect(kind(down(turns))).toBe(turned);
  });
  it("is not told before C, and is none once the whole wave before is given back", () => {
    expect(kind([100, 200, 160, 180])).toBeNull();
    expect(kind([100, 200, 160, 180, 95])).toBe("none");
    expect(text([100, 200, 160, 180, 95], "depth")).toContain("lùi hết sóng trước");
  });
  it("tells the depth and the lengths of B and C against the lesson", () => {
    const zigzag = [100, 200, 160, 180, 130];
    expect(text(zigzag, "depth")).toBe("Nhịp chỉnh lùi lại 70% sóng trước; bài nêu 50% đến 79% cho zigzag.");
    expect(text(zigzag, "lengths")).toBe("Sóng B dài 0,50 lần sóng A, sóng C dài 1,25 lần sóng A.");
    expect(text([100, 200, 160, 210, 150], "lengths")).toContain("1,618");
  });
});

describe("a triangle's edges and entries", () => {
  const turns = [100, 200, 150, 190, 160, 180];
  it("runs A-C and B-D straight by candles to the last candle, and only for a triangle", () => {
    const { bars, picks } = picked(turns, [178, 176]);
    const lines = triangleLines(bars, picks);
    expect(lines.map((l) => l[0].p)).toEqual([150, 190]);
    expect(lines.map((l) => l[1].p)).toEqual([150 + (10 / 8) * 14, 190 - (10 / 8) * 10]);
    expect(triangleLines(...(Object.values(picked([100, 200, 160, 180, 130])) as [CountBar[], Pick[]]))).toEqual([]);
  });
  it("names the first close past each entry, or the level still waited for", () => {
    const wait = picked(turns, [170, 172]);
    expect(triangleEntries(wait.bars, wait.picks)).toEqual({ side: "above", line: { price: 177.5, on: null }, top: { price: 180, on: null } });
    const done = picked(turns, [170, 179, 185]);
    const got = triangleEntries(done.bars, done.picks)!;
    expect([got.line.on, got.top.on]).toEqual([done.bars[22].t, done.bars[23].t]);
    const fall = picked(down(turns), [230, 228, 226, 215]);
    expect(triangleEntries(fall.bars, fall.picks)).toMatchObject({ side: "below", top: { price: 220, on: fall.bars[24].t } });
    const none = picked([100, 200, 160, 180, 130]);
    expect(triangleEntries(none.bars, none.picks)).toBeNull();
  });
});

describe("the volume at the end of a triangle (Bài 04)", () => {
  const turns = [100, 200, 150, 190, 160, 180];                    // 21 candles; the edge B-D falls 1,25 a candle
  const quiet = Array.from({ length: 40 }, (_, i) => 150 - i);     // stays under the edge
  const volumes = (bars: CountBar[], of: (i: number) => number | undefined) => bars.map((b, i) => ({ ...b, v: of(i) }));
  it("compares the last 5 candles with the last 50, the 5 among them", () => {
    const { bars, picks } = picked(turns, quiet), n = bars.length;
    const got = triangleVolume(volumes(bars, (i) => (i >= n - 5 ? 50 : i >= n - 50 ? 100 : 9999)), picks)!;
    expect(got.before).toBeNull();
    expect(got.ratio).toBeCloseTo(50 / 95, 10);
  });
  it("stops right before the first close past the edge B-D", () => {
    const { bars, picks } = picked(turns, [...quiet, 300, 300]), out = bars.length - 2;
    const got = triangleVolume(volumes(bars, (i) => (i >= out ? 9999 : i >= out - 5 ? 50 : 100)), picks)!;
    expect(got.before).toBe(bars[out].t);
    expect(got.ratio).toBeCloseTo(50 / 95, 10);
  });
  it("does not guess with fewer than 50 candles or one without volume", () => {
    const { bars, picks } = picked(turns, quiet);
    expect(triangleVolume(volumes(bars, (i) => (i === 30 ? undefined : 100)), picks)!.ratio).toBeNull();
    expect(triangleVolume(volumes(bars, (i) => (i === 2 ? undefined : 100)), picks)!.ratio).toBe(1);   // older than the 50
    const short = picked(turns, quiet.slice(0, 28));
    expect([short.bars.length, triangleVolume(short.bars, short.picks)!.ratio]).toEqual([49, null]);
  });
  it("is for triangles only", () => {
    const { bars, picks } = picked([100, 200, 160, 180, 130], quiet);
    expect(triangleVolume(bars, picks)).toBeNull();
  });
});

describe("which wave of Đếm sóng is being corrected (Bài 09)", () => {
  const day = (i: number) => `2026-01-0${i + 1}`;
  const waves = (n: number): Pick[] => Array.from({ length: n }, (_, i) => ({ t: day(i), side: i % 2 ? "high" : "low" }));
  it("hands over the wave before wave 2 or 4 once its two ends are counted", () => {
    expect(waveBefore(waves(1), 2)).toBeNull();
    expect(waveBefore(waves(2), 2)).toEqual(waves(2));
    expect(waveBefore(waves(3), 4)).toBeNull();
    expect(waveBefore(waves(6), 4)).toEqual(waves(4).slice(2));
  });
  it("knows the wave by the two points both counts share, and is silent otherwise", () => {
    const later: Pick[] = [{ t: "2026-01-20", side: "low" }, { t: "2026-01-21", side: "high" }];
    expect(correctedWave(waves(5), [...waves(2), later[0]])).toBe(2);
    expect(correctedWave(waves(5), [...waves(4).slice(2), later[0]])).toBe(4);
    expect(correctedWave(waves(3), waves(4).slice(2))).toBeNull();   // point 3 was taken off again
    expect(correctedWave(waves(5), later)).toBeNull();
    expect(correctedWave(waves(5), waves(1))).toBeNull();
    expect(correctedWave([], [])).toBeNull();
  });
  it("forbids a triangle in wave 2 only, allows it in wave 4, and warns when the wave is not known", () => {
    const { bars, picks } = picked([100, 200, 150, 190, 160, 180]), told = (wave: 2 | 4 | null) => correctionChecks(bars, picks, wave).checks.find((c) => c.id === "second")!;
    expect(told(2)).toMatchObject({ state: "bad", text: expect.stringContaining("Đây là sóng 2 trong Đếm sóng") });
    expect(told(4)).toMatchObject({ state: "ok", text: expect.stringContaining("Đây là sóng 4 trong Đếm sóng") });
    expect(told(null)).toMatchObject({ state: "info", text: expect.stringContaining("nếu sóng trước là sóng 1") });
    const zigzag = picked([100, 200, 160, 180, 130]);
    expect(correctionChecks(zigzag.bars, zigzag.picks, 2).checks.some((c) => c.id === "second")).toBe(false);
  });
});
