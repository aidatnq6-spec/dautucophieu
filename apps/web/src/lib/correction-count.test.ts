import { describe, expect, it } from "vitest";
import { type CountBar, type Pick, addPick } from "./wave-count";
import { CORRECTION_LABELS, correctedWave, correctionLevels, correctionLines, correctionChecks, countInner, degreeCheck, innerChecks, type Legs, type Inner, readInner, structureCheck, structureOf, structuresOf, swapWave, waveBefore, triangleEntries, triangleLines, triangleVolume } from "./correction-count";

/** A candle at each turn and three on the way, so that nothing beside a press outdoes a turn. */
function picked(turns: number[], tail: number[] = [], labels = CORRECTION_LABELS) {
  const levels = turns.flatMap((p, k) => (k === 0 ? [p] : [1, 2, 3, 4].map((i) => turns[k - 1] + ((p - turns[k - 1]) * i) / 4)));
  const bars: CountBar[] = [...levels, ...tail].map((p, i) => ({ t: new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10), o: String(p), h: String(p), l: String(p), c: String(p), v: 100 }));
  let picks: Pick[] = [];
  turns.forEach((p, k) => { const got = addPick(bars, picks, { t: bars[k * 4].t, p }, turns[1] > turns[0], labels); if ("why" in got) throw new Error(got.why); picks = got.picks; });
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

describe("the lesson's three terms and the volume of each wave of a triangle (Bài 09)", () => {
  /** The same turns with the wave before made 16 candles longer: 20 in all, against the 12 of three waves. */
  const slow = (turns: number[]) => {
    const { bars } = picked(turns), long = [bars[0], ...Array.from({ length: 16 }, () => bars[1]), ...bars.slice(1)].map((b, i) => ({ ...b, t: new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10) }));
    return { bars: long, picks: turns.map((_, k): Pick => ({ t: long[k === 0 ? 0 : k * 4 + 16].t, side: k % 2 ? "high" : "low" })) };
  };
  it("sets structure, depth and time side by side", () => {
    expect(text([100, 200, 160, 180, 130], "terms")).toBe("Ba điều kiện của bài: kết cấu khớp zigzag; độ sâu 70% sóng trước, đủ 1/3; thời gian 12 phiên, không ngắn hơn sóng trước (4 phiên).");
    expect(text([100, 200, 160, 180, 165], "terms")).toContain("kết cấu chưa khớp loại nào");
    expect(text([100, 200, 160, 180, 95], "terms")).toBeUndefined();   // the whole wave before is given back
    expect(text([100, 200, 160, 180], "terms")).toBeUndefined();
  });
  it("tells what was measured where the lesson expects more to come: shallow and shorter than the rise", () => {
    const { bars, picks } = slow([100, 200, 185, 193, 175]), told = correctionChecks(bars, picks).checks.find((c) => c.id === "terms")!;
    expect(told.state).toBe("info");
    expect(told.text).toContain("chưa đủ 1/3; thời gian 12 phiên, ngắn hơn sóng trước (20 phiên)");
    expect(told.text).toContain("Bài coi là chưa xong, còn mở rộng; số đo không thấy vậy");
    expect(told.text).toContain("19%");
    expect(text([100, 200, 185, 193, 175], "terms")).not.toContain("còn mở rộng");   // shallow, but long enough
  });
  it("does not lend the measured share to a fall, which was not measured", () => {
    const { bars, picks } = slow([100, 200, 185, 193, 175]);
    const fall = bars.map((b) => ({ ...b, h: String(400 - Number(b.l)), l: String(400 - Number(b.h)), c: String(400 - Number(b.c)) }));
    const told = correctionChecks(fall, picks.map((p) => ({ ...p, side: p.side === "high" ? "low" as const : "high" as const }))).checks.find((c) => c.id === "terms")!;
    expect(told.text).toContain("Bài coi là chưa xong, còn mở rộng; app chỉ đo sau sóng tăng");
    expect(told.text).not.toContain("19%");
  });
  const legs = (volumes: (number | undefined)[], turns = [100, 200, 150, 190, 160, 180, 168]) => {
    const { bars, picks } = picked(turns), filled = bars.map((b, i) => ({ ...b, v: i === 0 ? 1 : volumes[Math.floor((i - 1) / 4)] }));
    return correctionChecks(filled, picks).checks.find((c) => c.id === "legs");
  };
  it("compares each wave's volume with wave A and says whether E is the lowest", () => {
    expect(legs([500, 200, 180, 160, 120, 100])).toMatchObject({ kind: "volume", state: "ok", text: "Khối lượng trung bình một phiên so với sóng A: B 90%, C 80%, D 60%, E 50%; bài: thấp nhất ở sóng E." });
    expect(legs([500, 200, 180, 100, 120, 110])).toMatchObject({ state: "off", text: expect.stringContaining("bài: thấp nhất ở sóng E, ở đây là sóng C") });
    expect(legs([500, 200, 180, undefined, 120, 110])).toMatchObject({ state: "info", text: expect.stringContaining("không đủ khối lượng") });
  });
  it("needs a triangle with its E", () => {
    expect(legs([500, 200, 180, 160, 120], [100, 200, 150, 190, 160, 180])).toBeUndefined();
    expect(legs([500, 200, 180, 160, 120, 100], [100, 200, 150, 190, 160, 180, 155])).toBeUndefined();
  });
});

describe("the three levels after a flat or a zigzag (Bài 11)", () => {
  const ZIGZAG = [100, 200, 160, 180, 130];   // the line 1-B falls 20 in 8 candles; at A it is 190, so the channel is 30 wide
  const read = (turns: number[], tail: number[]) => { const { bars, picks } = picked(turns, tail); return { got: correctionLevels(bars, picks), bars, picks }; };
  it("tells the middle and the upper line at the newest candle and the high B, still waited for", () => {
    expect(read(ZIGZAG, [135, 138]).got).toEqual({ side: "above", first: "edge", middle: { price: 150, on: null }, edge: { price: 165, on: null }, top: { price: 180, on: null }, lost: null });
  });
  it("names the first close past each", () => {
    const { got, bars } = read(ZIGZAG, [153, 170, 175, 185]);
    expect([got!.middle!.on, got!.edge!.on, got!.top.on]).toEqual([17, 18, 20].map((i) => bars[i].t));
  });
  it("stops at a close past C: the correction was not over", () => {
    const { got, bars } = read(ZIGZAG, [131, 131, 131, 131, 129, 185]);   // far enough from C not to be taken for it
    expect([got!.lost, got!.middle!.on, got!.top.on]).toEqual([bars[21].t, null, null]);
  });
  it("tells that B comes first when it is past the point 1, as the channel then runs with the wave before", () => {
    expect(read([100, 200, 160, 210, 150], [155]).got!.first).toBe("top");
    expect(read([100, 200, 160, 210, 165], [170]).got!.first).toBe("top");
  });
  it("draws no channel for a plain flat, as the lesson says, only its B", () => {
    const { got, bars, picks } = read([100, 200, 160, 198, 158], [160]);
    expect(got).toMatchObject({ middle: null, edge: null, top: { price: 198, on: null } });
    expect(correctionLines(bars, picks)).toEqual([]);
  });
  it("turns over for a correction after a fall, and is silent for a triangle, no kind, or before C", () => {
    expect(read(down(ZIGZAG), [265, 262]).got).toMatchObject({ side: "below", middle: { price: 250 }, edge: { price: 235 }, top: { price: 220 } });
    for (const turns of [[100, 200, 150, 190, 160, 180], [100, 200, 160, 180, 165], [100, 200, 160, 180]]) expect(read(turns, [170]).got).toBeNull();
  });
  it("draws the three lines from the point 1, B and A to the newest candle", () => {
    const { bars, picks } = picked(ZIGZAG, [135, 138]), end = String(bars[18].t);
    expect(correctionLines(bars, picks)).toEqual([[{ t: picks[1].t, p: 200 }, { t: end, p: 165 }], [{ t: picks[2].t, p: 175 }, { t: end, p: 150 }], [{ t: picks[2].t, p: 160 }, { t: end, p: 135 }]]);
    const five = picked([100, 200, 150, 190, 160, 180], [178]);
    expect(correctionLines(five.bars, five.picks)).toEqual(triangleLines(five.bars, five.picks));
  });
});

describe("the inner waves the owner counted (Bài 13)", () => {
  const ZIGZAG = [100, 200, 160, 180, 130], FLAT = [100, 200, 160, 198, 158], TRIANGLE = [100, 200, 150, 190, 160, 180];
  const judge = (turns: number[], a: Legs | null, last: Legs | null) => { const { bars, picks } = picked(turns); return innerChecks(bars, picks, { a, last }); };
  const states = (turns: number[], a: Legs | null, last: Legs | null) => judge(turns, a, last).map((c) => `${c.id} ${c.state}`);
  it("is silent until A is picked or nothing was counted", () => {
    expect(judge([100, 200], 3, 3)).toEqual([]);
    expect(judge(ZIGZAG, null, null)).toEqual([]);
  });
  it("rules kinds out by wave A alone: three waves are no zigzag, five are only a zigzag", () => {
    expect(judge([100, 200, 160], 3, null)[0]).toMatchObject({ id: "innerA", state: "info" });
    expect(judge([100, 200, 160], 3, null)[0].text).toContain("loại zigzag");
    expect(judge([100, 200, 160], 5, null)[0].text).toContain("chỉ còn zigzag (5-3-5)");
    expect(states(ZIGZAG, 3, null)).toEqual(["innerA bad"]);
    expect(states(ZIGZAG, 5, null)).toEqual(["innerA ok"]);
    expect(states(FLAT, 5, null)).toEqual(["innerA bad"]);
    expect(states(FLAT, 3, null)).toEqual(["innerA ok"]);
    expect(states(TRIANGLE, 5, null)).toEqual(["innerA bad"]);
    expect(states(TRIANGLE, 3, null)).toEqual(["innerA ok"]);
  });
  it("names W-X-Y by three waves at the end, whatever the prices look like", () => {
    expect(states(ZIGZAG, 3, 3)).toEqual(["innerA ok", "innerLast ok"]);
    expect(judge(ZIGZAG, 3, 3)[1].text).toContain("W-X-Y");
    expect(states(ZIGZAG, 5, 5)).toEqual(["innerA ok", "innerLast ok"]);
    expect(states(FLAT, 3, 5)).toEqual(["innerA ok", "innerLast ok"]);
    expect(judge(ZIGZAG, null, 3)[0]).toMatchObject({ id: "innerLast", state: "info" });
    expect(judge(ZIGZAG, null, 5)[0]).toMatchObject({ id: "innerLast", state: "info" });
  });
  it("fits nothing with five waves first and three last: the last wave may not be over", () => {
    expect(states(ZIGZAG, 5, 3)).toEqual(["innerA ok", "innerLast bad"]);
    expect(judge(ZIGZAG, 5, 3)[1].text).toContain("có thể chưa xong");
  });
  it("asks for the last wave only at C, not once D makes it a triangle", () => {
    expect(states([100, 200, 160, 180], 3, 3)).toEqual(["innerA info"]);
    expect(states(TRIANGLE, 3, 3)).toEqual(["innerA ok"]);
  });
  it("tells nothing of a kind once the whole wave before is given back", () => {
    expect(states([100, 200, 160, 180, 95], 3, 3)).toEqual([]);
  });
  it("keeps each answer with the wave it was given for", () => {
    const { picks } = picked(ZIGZAG), kept = countInner(countInner({}, picks, "a", 3), picks, "last", 5);
    expect(readInner(kept, picks)).toEqual({ a: 3, last: 5 });
    expect(readInner(kept, picks.slice(0, 3))).toEqual({ a: 3, last: null });
    const moved = [...picks.slice(0, 4), { ...picks[4], t: "2027-01-01" }];
    expect(readInner(kept, moved)).toEqual({ a: 3, last: null });
    expect(readInner(countInner(kept, picks, "a", null), picks)).toEqual({ a: null, last: 5 });
    expect(readInner({ junk: 7 }, picks)).toEqual({ a: null, last: null });
  });
});

describe("waves 2 and 4 alternate in structure too (Bài 13)", () => {
  const NONE = { a: null, last: null }, NINE = [..."012345678"];
  const named = (turns: number[], inner: Inner = NONE) => { const { bars, picks } = picked(turns); return structureOf(bars, picks, inner); };
  it("names the structure by price, and W-X-Y by the inner waves", () => {
    expect(named([100, 200, 160, 180, 130])).toBe("zigzag");
    expect(named([100, 200, 160, 210, 165])).toBe("flat");
    expect(named([100, 200, 150, 190, 160, 180])).toBe("tam giác");
    expect(named([100, 200, 160, 180, 130], { a: 3, last: 3 })).toBe("W-X-Y");
    expect(named([100, 200, 160, 180, 165], { a: 3, last: 3 })).toBe("W-X-Y");  // none by its prices
  });
  it("names none before C, of no kind, or when the inner waves contradict the prices", () => {
    for (const turns of [[100, 200, 160, 180], [100, 200, 160, 180, 165], [100, 200, 160, 180, 95]]) expect(named(turns)).toBeNull();
    expect(named([100, 200, 160, 180, 130], { a: 3, last: null })).toBeNull();
    expect(named([100, 200, 160, 180, 130], { a: 5, last: 3 })).toBeNull();
  });
  it("differs from the lesson when both are alike, and asks for the one missing", () => {
    expect(structureCheck({ 2: "zigzag", 4: "zigzag" })).toMatchObject({ id: "structure", kind: "back", state: "off" });
    expect(structureCheck({ 2: "zigzag", 4: "flat" })).toMatchObject({ state: "ok", text: "Hoán đổi về kết cấu: sóng 2 là zigzag, sóng 4 là flat; khác kiểu như bài đòi." });
    expect(structureCheck({ 2: null, 4: "flat" })).toMatchObject({ state: "wait" });
    expect(structureCheck({ 2: null, 4: "flat" })!.text).toContain("chưa gọi được tên sóng 2");
    expect(structureCheck({ 2: null, 4: null })).toBeNull();
  });
  it("reads the wave now in Đếm nhịp chỉnh from there and the other from what was put aside", () => {
    // wave 2 is a zigzag from 200 to 130, wave 4 a flat from 400 to 338
    const { bars, picks } = picked([100, 200, 160, 180, 130, 400, 340, 398, 338], [], NINE);
    const waves = [picks[0], picks[1], picks[4], picks[5], picks[8]];
    const two = picks.slice(0, 5), four = picks.slice(4, 9);
    expect(structuresOf(bars, waves, four, { 2: two }, {})).toEqual({ 2: "zigzag", 4: "flat" });
    expect(structuresOf(bars, waves, two, {}, {})).toEqual({ 2: "zigzag", 4: null });
    expect(structuresOf(bars, waves, [], { 2: four }, {})).toEqual({ 2: null, 4: null });  // put aside for other points
    expect(structuresOf(bars, waves, four, { 2: "junk" }, {})).toEqual({ 2: null, 4: "flat" });
  });
  it("puts the correction in hand aside when the other wave is taken up, and brings the other one back", () => {
    const { bars, picks } = picked([100, 200, 160, 180, 130, 400, 340, 398, 338], [], NINE);
    const waves = [picks[0], picks[1], picks[4], picks[5], picks[8]], two = picks.slice(0, 5), four = picks.slice(4, 9);
    const first = swapWave(bars, waves, two, {}, 4);
    expect(first).toEqual({ picks: picks.slice(4, 6), aside: { 2: two } });
    expect(swapWave(bars, waves, four, first.aside, 2)).toEqual({ picks: two, aside: { 4: four } });
    expect(swapWave(bars, waves, two, { 4: four }, 2)).toEqual({ picks: two, aside: { 4: four } });  // the same wave: nothing changes
    const moved = [waves[0], waves[1], { ...waves[2], t: picks[2].t }, waves[3]];
    expect(swapWave(bars, moved, [], { 4: four }, 4).picks).toEqual([moved[2], moved[3]]);  // wave 3 now starts elsewhere
  });
});

describe("the degree of a correction by its time and the daily MACD (Bài 15)", () => {
  /** A rise of 10 candles, then a correction of `days` in which MACD changes sides at each of `turns` (candles after point 1). */
  const long = (days: number, turns: number[]) => {
    const at = [0, 10, 10 + Math.floor(days / 3), 10 + Math.floor((2 * days) / 3), 10 + days], level = [100, 200, 160, 190, 150];
    const bars: CountBar[] = Array.from({ length: 12 + days }, (_, i) => ({ t: new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10), c: "170" }));
    at.forEach((i, k) => { bars[i] = { ...bars[i], h: String(level[k]), l: String(level[k]), c: String(level[k]) }; });
    const picks: Pick[] = at.map((i, k) => ({ t: String(bars[i].t), side: k % 2 ? "high" : "low" }));
    const macd = bars.map((b, i) => ({ t: b.t, macd: turns.filter((x) => i >= 10 + x).length % 2 ? -1 : 1, signal: 0 }));
    return { bars, picks, macd };
  };
  const told = (days: number, turns: number[], wave: 2 | 4 | null = null) => { const { bars, picks, macd } = long(days, turns); return degreeCheck(bars, picks, wave, macd); };
  it("is of the week from 25 sessions with two crossings, of the day under both", () => {
    expect(told(25, [2, 12])).toMatchObject({ id: "degree", state: "info", text: expect.stringContaining("dài 25 phiên (khoảng 5 tuần), MACD ngày cắt Signal 2 lần: đủ cả hai điều kiện của bài cho cấp tuần") });
    expect(told(12, [2])!.text).toContain("dài 12 phiên (khoảng 2,4 tuần), MACD ngày cắt Signal 1 lần: theo bài là cấp ngày");
  });
  it("has no degree when the two marks disagree", () => {
    expect(told(24, [2, 12])!.text).toContain("hai dấu hiệu không cùng chiều, bài không nói xếp cấp nào");
    expect(told(30, [2])!.text).toContain("hai dấu hiệu không cùng chiều");
  });
  it("says a small wave 2 or 4 may lie inside a larger wave, only when it is one", () => {
    expect(told(12, [2], 2)!.text).toContain("Bạn đang gọi đây là sóng 2: nếu các sóng khác thuộc cấp tuần thì theo bài, đây có thể chỉ là nhịp chỉnh con bên trong sóng đẩy.");
    expect(told(12, [2])!.text).not.toContain("Bạn đang gọi");
    expect(told(25, [2, 12], 2)!.text).not.toContain("Bạn đang gọi");
  });
  it("counts crossings after point 1 up to the last point only", () => { expect(told(12, [0, 3, 13])!.text).toContain("cắt Signal 1 lần"); });
  it("waits for point C, and says when MACD is missing", () => {
    const { bars, picks, macd } = long(25, [2, 12]);
    expect(degreeCheck(bars, picks.slice(0, 4), null, macd)).toBeNull();
    expect(degreeCheck(bars, picks, null, macd.slice(14))!.text).toBe("Cấp độ (Bài 15): nhịp chỉnh dài 25 phiên (khoảng 5 tuần). Thiếu MACD ở một số nến của nhịp này nên chưa xếp cấp được.");
    expect(degreeCheck(bars, picks, null, undefined)!.text).toContain("Thiếu MACD");
  });
});
