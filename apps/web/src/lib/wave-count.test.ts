import { describe, expect, it } from "vitest";
import { type CountBar, type Pick, addPick, channelLines, countChecks, diagonalLines, finalChannel, fourthGuess, readPicks, startWatch, temporaryChannel } from "./wave-count";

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
    expect(rule([100, 120, 105, 150, 118, 160], "fourth")).toMatchObject({ state: "bad" });
    expect(told([100, 120, 105, 150, 118, 160]).broken).toBe(1);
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

describe("an impulse or a diagonal (Bài 02)", () => {
  const NARROW = [100, 130, 108, 132, 115, 133], WIDE = [100, 120, 105, 130, 112, 150];  // 30 > 24 > 18 and 20 < 25 < 38, both with wave 4 inside wave 1
  it("waits for the fifth point when the fourth wave enters the first: a diagonal may do that, an impulse may not", () => {
    const four = told(NARROW.slice(0, 5));
    expect([four.broken, four.shape, four.checks.find((c) => c.id === "fourth")!.state]).toEqual([0, null, "wait"]);
    expect(four.checks.find((c) => c.id === "fourth")!.text).toContain("chỉ còn hợp lệ nếu là sóng chéo");
  });
  it("names the shape with all six points", () => {
    expect([GOOD, NARROW, WIDE, [100, 120, 105, 150, 118, 160]].map((t) => told(t).shape)).toEqual(["impulse", "narrowing", "widening", "none"]);
    expect([told(NARROW).broken, told(WIDE).broken]).toEqual([0, 0]);
    expect(told(NARROW.map((v) => 300 - v)).shape).toBe("narrowing");  // a fall, turned over
    expect(told([100, 130, 110, 135, 131, 160]).shape).toBe("none");   // the third is the shortest
    expect(told([100, 130, 99, 150, 120, 200]).shape).toBe("none");    // the second lost the start
  });
  it("tells the length of each wave against the lessons' marks, both lessons where they differ", () => {
    expect(rule(GOOD, "back2")!.text).toContain("Bài 01 nêu 70% đến 90%; Bài 02 nêu 38%, 50%, 62%");
    expect(rule(GOOD, "long3")!.text).toContain("Sóng 3 dài 2,25 lần sóng 1");
    expect(rule(GOOD, "long5")!.text).toContain("Sóng 5 dài 1,50 lần sóng 1, thời gian 1,00 lần");
  });
  it("names the extended wave by its price length, with the lesson's marks for that case only (Bài 07)", () => {
    const said = (turns: number[]) => rule(turns, "extended")?.text;
    expect(said([100, 110, 105, 145, 130, 140])).toBe("Sóng mở rộng: sóng 3, dài 4,00 lần sóng dài nhì. Khi đó bài nêu sóng 5 bằng 1; 0,618; 0,5 hoặc 0,382 lần sóng 1 (ở đây 1,00), hoặc bằng 0,382; 0,5; 0,618 lần quãng từ điểm 0 đến điểm 3 (ở đây 0,22).");
    expect(said([100, 110, 105, 120, 112, 152])).toBe("Sóng mở rộng: sóng 5, dài 2,67 lần sóng dài nhì. Khi đó bài nêu sóng 5 bằng 1,618; 2 hoặc 2,618 lần quãng từ điểm 0 đến điểm 3 (ở đây 2,00).");
    expect(said([100, 140, 130, 150, 142, 152])).toBe("Sóng mở rộng: sóng 1, dài 2,00 lần sóng dài nhì. Khi đó bài nêu sóng 5 bằng 1 hoặc 0,618 lần sóng 3 (ở đây 0,50), và quãng từ điểm 2 đến điểm 5 bằng 0,618; 0,786 hoặc 1 lần sóng 1 (ở đây 0,55).");
    expect(said(GOOD)).toBe("Không có sóng mở rộng: sóng dài nhất (sóng 3) chỉ bằng 1,50 lần sóng dài nhì, dưới mức 1,618 app chọn vì bài không cho số.");
    expect(said([100, 110, 105, 145, 130, 140].map((v) => 300 - v))).toContain("sóng 3, dài 4,00 lần");
    expect([said(NARROW), said(GOOD.slice(0, 5)), said([100, 120, 105, 150, 118, 160])]).toEqual([undefined, undefined, undefined]);
    expect(rule(GOOD, "long5")!.text).not.toContain("mở rộng");
  });
  it("draws the lines 1-3 and 2-4 of a diagonal by candles, up to the fifth point, and none for an impulse", () => {
    const { bars, picks } = picked(NARROW), lines = diagonalLines(bars, picks);
    expect(lines.map((l) => l.map((p) => p.t))).toEqual([[bars[4].t, bars[20].t], [bars[8].t, bars[20].t]]);
    expect(lines.map((l) => l[1].p)).toEqual([134, 118.5]);
    const good = picked(GOOD);
    expect(diagonalLines(good.bars, good.picks)).toEqual([]);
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

describe("closing past the start of a finished impulse (Bài 04)", () => {
  /** The six points, then candles that open at 110 and close at the given prices. */
  const after = (turns: number[], tail: number[]) => {
    const { bars, picks } = picked(turns);
    const more = tail.map((c, i) => ({ ...bar(0, c, c), t: `2026-02-${String(i + 1).padStart(2, "0")}` }));
    return startWatch([...bars, ...more], picks);
  };
  it("waits at point 0, and a close equal to it is not past it", () => {
    expect(after(GOOD, [])).toEqual({ point: 0, side: "below", price: 100, on: null });
    expect(after(GOOD, [120, 100])).toEqual({ point: 0, side: "below", price: 100, on: null });
  });
  it("names the first close past it", () => {
    expect(after(GOOD, [120, 99, 98])).toEqual({ point: 0, side: "below", price: 100, on: "2026-02-02" });
  });
  it("looks at the close, not at the lowest price", () => {
    const { bars, picks } = picked(GOOD);
    expect(startWatch([...bars, { ...bar(0, 110, 90), t: "2026-02-01" }], picks)!.on).toBeNull();
  });
  it("turns over for a fall", () => {
    const fall = GOOD.map((v) => 300 - v);
    expect(after(fall, [200])).toEqual({ point: 0, side: "above", price: 200, on: null });
    expect(after(fall, [201])).toEqual({ point: 0, side: "above", price: 200, on: "2026-02-01" });
  });
  it("says nothing of a diagonal, a broken count or one without its fifth point", () => {
    expect([after([100, 130, 108, 132, 115, 133], [90]), after([100, 120, 105, 150, 118, 160], [90]), after(GOOD.slice(0, 4), [90])]).toEqual([null, null, null]);
  });
  it("watches point 4 while the fifth wave runs (Bài 07), not once it entered the first wave or a rule is broken", () => {
    const four = GOOD.slice(0, 5);
    expect(after(four, [140, 130])).toEqual({ point: 4, side: "below", price: 130, on: null });
    expect(after(four, [155, 129])).toEqual({ point: 4, side: "below", price: 130, on: "2026-02-02" });
    expect(after(four.map((v) => 300 - v), [171])).toEqual({ point: 4, side: "above", price: 170, on: "2026-02-01" });
    expect([after([100, 120, 105, 150, 118], [90]), after([100, 120, 99, 150, 130], [90])]).toEqual([null, null]);
  });
});

describe("the second and fourth waves alternate (Bài 05)", () => {
  const swap = (turns: number[]) => rule(turns, "alternate");
  it("tells the depth and the time of both waves, and what differs", () => {
    expect(swap(GOOD)).toMatchObject({ kind: "back", state: "ok", text: "Hoán đổi: sóng 2 lùi 75% trong 4 phiên, sóng 4 lùi 44% trong 4 phiên; khác độ sâu, thời gian gần nhau." });
    expect(swap(GOOD.slice(0, 5))).toMatchObject({ state: "ok" });       // point 4 is enough
    expect(swap(GOOD.map((v) => 300 - v))).toMatchObject({ state: "ok" });
  });
  it("differs from the lesson when both are alike, and breaks no rule", () => {
    const alike = [100, 120, 110, 150, 130, 160];
    expect(swap(alike)).toMatchObject({ state: "off", text: "Hoán đổi: sóng 2 lùi 50% trong 4 phiên, sóng 4 lùi 50% trong 4 phiên; gần nhau cả độ sâu và thời gian, bài đòi khác ít nhất một." });
    expect([told(alike).broken, told(alike).shape]).toEqual([0, "impulse"]);
  });
  it("counts the sessions of each wave: 1,5 times as long is another time", () => {
    const lasting = (four: number) => {
      const ends: [number, number][] = [[100, 1], [120, 4], [110, 4], [150, 4], [130, four], [160, 4]], bars: CountBar[] = [], picks: Pick[] = [];
      ends.forEach(([p, n], k) => {
        for (let i = 1; i <= n; i++) { const from = k ? ends[k - 1][0] : p, v = from + ((p - from) * i) / n; bars.push(bar(bars.length, v, v)); }
        picks.push({ t: String(bars.at(-1)!.t), side: k % 2 ? "high" : "low" });
      });
      return countChecks(bars, picks).checks.find((c) => c.id === "alternate")!;
    };
    expect(lasting(5).state).toBe("off");
    expect(lasting(6)).toMatchObject({ state: "ok", text: "Hoán đổi: sóng 2 lùi 50% trong 4 phiên, sóng 4 lùi 50% trong 6 phiên; độ sâu gần nhau, khác thời gian." });
  });
  it("is silent before point 4, for a wave 4 inside wave 1 and for a second wave that lost the start", () => {
    expect([GOOD.slice(0, 4), [100, 130, 108, 132, 115], [100, 130, 99, 150, 135]].map(swap)).toEqual([undefined, undefined, undefined]);
  });
});

describe("a diagonal has its own volume, and a triangle may pierce wave 1 (Bài 06)", () => {
  const NARROW = [100, 130, 108, 132, 115, 133], WIDE = [100, 120, 105, 130, 112, 150];
  const volume = (turns: number[], v: number[]) => told(turns, v).checks.filter((c) => c.kind === "volume").map((c) => [c.state, c.text]);
  it("shrinks through waves 1, 3, 5 of a narrowing one, and is not held against the impulse's table", () => {
    expect(volume(NARROW, [100, 300, 80, 300, 60])).toEqual([["ok", "Khối lượng trung bình một phiên của sóng 3 và 5 bằng 80% và 60% sóng 1; bài: giảm dần ở sóng chéo thu hẹp."]]);
    expect(volume(NARROW, [100, 50, 120, 50, 60])[0][0]).toBe("off");
  });
  it("grows through them in a widening one", () => {
    expect(volume(WIDE, [100, 50, 120, 50, 150])).toEqual([["ok", "Khối lượng trung bình một phiên của sóng 3 và 5 bằng 120% và 150% sóng 1; bài: tăng dần ở sóng chéo mở rộng."]]);
    expect(volume(WIDE, [100, 50, 100, 50, 150])[0][0]).toBe("off");
  });
  it("waits for point 5 once wave 4 is inside wave 1, and has no table for what is neither", () => {
    expect(volume(NARROW.slice(0, 5), [100, 80, 120, 80])).toEqual([["wait", "Khối lượng: cần điểm 5 để biết so theo sóng chéo thu hẹp hay mở rộng."]]);
    expect(volume([100, 120, 105, 150, 118, 160], [100, 80, 120, 80, 90])).toEqual([]);
  });
  it("still says when a candle has no volume", () => {
    const { bars, picks } = picked(NARROW);
    expect(countChecks(bars.map((b) => ({ ...b, v: undefined })), picks).checks.filter((c) => c.kind === "volume").map((c) => c.text)).toEqual(["Nến của mã này không đủ khối lượng để so."]);
  });
  it("allows a candle inside wave 4 past its end when that wave is a triangle, not one after it", () => {
    const { bars, picks } = picked(GOOD), past = (at: number) => countChecks(bars.map((b, i) => (i === at ? { ...b, l: "118" } : b)), picks).checks.find((c) => c.id === "past4")!.text;
    expect(past(14)).toContain("nếu sóng 4 là tam giác thì bài cho phép, miễn điểm 4 nằm ngoài vùng giá sóng 1; không thì xem lại điểm này.");
    expect(past(18)).toMatch(/\(118,00\); xem lại điểm này\.$/);
  });
});

describe("the temporary channel while the third wave runs (Bài 08)", () => {
  // points at candles 0, 4, 8, 12: the line 1-3 rises 30 in 8 candles (3,75 each) and lies 30 over point 2, so the edge is 30 under it and the middle 15
  const THREE = [100, 120, 105, 150];
  const after = (turns: number[], closes: number[]) => {
    const { bars, picks } = picked(turns);
    return { bars: [...bars, ...closes.map((c, i): CountBar => ({ t: `2026-02-${String(i + 1).padStart(2, "0")}`, o: String(c), h: String(c), l: String(c), c: String(c), v: 100 }))], picks };
  };
  const channel = (turns: number[], closes: number[]) => { const { bars, picks } = after(turns, closes); return temporaryChannel(bars, picks); };
  it("gives the middle and the far line at the newest candle", () => {
    expect(channel(THREE, [])).toEqual({ rising: true, middle: { price: 135, on: null }, edge: { price: 120, on: null }, newer: null });
    expect(channel(THREE, [149])).toMatchObject({ middle: { price: 138.75, on: null }, edge: { price: 123.75, on: null } });
  });
  it("names the first close under each line, one at the line is not under it", () => {
    expect(channel(THREE, [138.75, 142.5, 131.25, 134])).toMatchObject({ middle: { on: "2026-02-03" }, edge: { on: "2026-02-04" } });
  });
  it("asks for a new point 3 once a candle passes it, and reads no close from there on", () => {
    expect(channel(THREE, [138, 151, 100])).toMatchObject({ middle: { on: "2026-02-01" }, edge: { on: null }, newer: "2026-02-02" });
  });
  it("turns over for a fall", () => {
    expect(channel(THREE.map((v) => 300 - v), [162])).toEqual({ rising: false, middle: { price: 161.25, on: "2026-02-01" }, edge: { price: 176.25, on: null }, newer: null });
  });
  it("is there only while point 3 is the last one, past point 1, and wave 2 kept its start", () => {
    expect([channel(THREE.slice(0, 3), []), channel(GOOD.slice(0, 5), []), channel([100, 120, 105, 118], []), channel([100, 120, 99, 150], [])]).toEqual([null, null, null, null]);
  });
  it("draws the three lines up to the newest candle, never past it", () => {
    const { bars, picks } = after(THREE, [149]);
    expect(channelLines(bars, picks)).toEqual([
      [{ t: "2026-01-05", p: 120 }, { t: "2026-02-01", p: 153.75 }],
      [{ t: "2026-01-09", p: 120 }, { t: "2026-02-01", p: 138.75 }],
      [{ t: "2026-01-09", p: 105 }, { t: "2026-02-01", p: 123.75 }]]);
    expect(channelLines(bars, picks.slice(0, 3))).toEqual([]);
  });
});

describe("the final channel along 2-4 (Bài 11)", () => {
  // points at candles 0, 4, ... 20: the line 2-4 rises 25 in 8 candles (3,125 each) and lies 32,5 under point 3
  const after = (turns: number[], closes: number[]) => {
    const { bars, picks } = picked(turns);
    return { bars: [...bars, ...closes.map((c, i): CountBar => ({ t: `2026-02-${String(i + 1).padStart(2, "0")}`, o: String(c), h: String(c), l: String(c), c: String(c), v: 100 }))], picks };
  };
  const channel = (turns: number[], closes: number[] = []) => { const { bars, picks } = after(turns, closes); return finalChannel(bars, picks); };
  it("gives the line 2-4, the middle and the far line at the newest candle, from point 4 on", () => {
    expect(channel(GOOD)).toEqual({ rising: true, base: { price: 142.5, on: null }, middle: 158.75, far: 175, newer: null });
    expect(channel(GOOD.slice(0, 5))).toEqual({ rising: true, base: { price: 130, on: null }, middle: 146.25, far: 162.5, newer: null });
  });
  it("names the first close under the line 2-4 since the last point, one at the line is not under it", () => {
    expect(channel(GOOD, [146, 148.75, 150, 140])).toMatchObject({ base: { on: "2026-02-03" } });
    expect(channel(GOOD.slice(0, 5), [134, 136])).toMatchObject({ base: { on: "2026-02-02" } });
  });
  it("asks for a new point 5 once a candle passes it, and reads no close from there on", () => {
    expect(channel(GOOD, [155, 161, 100])).toMatchObject({ base: { on: null }, newer: "2026-02-02" });
  });
  it("turns over for a fall", () => {
    expect(channel(GOOD.map((v) => 300 - v), [155])).toEqual({ rising: false, base: { price: 154.375, on: "2026-02-01" }, middle: 138.125, far: 121.875, newer: null });
  });
  it("is there for an impulse alone: not before point 4, not for a diagonal, not for a broken count", () => {
    for (const turns of [GOOD.slice(0, 4), [100, 130, 108, 132, 115, 133], [100, 130, 108, 132, 115], [100, 120, 99, 150, 130, 160]]) expect(channel(turns)).toBeNull();
  });
  it("draws the three lines up to the newest candle, with the count's other lines", () => {
    const { bars, picks } = after(GOOD, [150]);
    expect(channelLines(bars, picks)).toEqual([
      [{ t: "2026-01-09", p: 105 }, { t: "2026-02-01", p: 145.625 }],
      [{ t: "2026-01-09", p: 121.25 }, { t: "2026-02-01", p: 161.875 }],
      [{ t: "2026-01-13", p: 150 }, { t: "2026-02-01", p: 178.125 }]]);
  });
});

describe("RSI at the points of the count (Bài 10)", () => {
  /** RSI 50 on every candle but those named. */
  const read = (turns: number[], at: Record<number, number>, skip = 0) => {
    const { bars, picks } = picked(turns), rsi = bars.map((b, i) => ({ t: b.t, v: at[i] ?? 50 })).slice(skip);
    return countChecks(bars, picks, rsi);
  };
  const lines = (out: ReturnType<typeof countChecks>) => Object.fromEntries(out.checks.filter((c) => c.kind === "rsi").map((c) => [c.id, c.text]));
  const AT = { 3: 71.24, 9: 43, 12: 78, 17: 38.5, 19: 64 };  // points at candles 0, 4, 8, 12, 16, 20

  it("tells the highest RSI of waves 1, 3, 5 and the lowest beside points 2 and 4, without judging the count", () => {
    const out = read(GOOD, AT), said = lines(out);
    expect(said.rsi).toBe("RSI ngày cao nhất trong sóng 1, 3, 5: 71,2; 78,0; 64,0. Thấp nhất quanh điểm 2, 4: 43,0; 38,5.");
    expect(said.rsi3).toContain("Sóng 3 có RSI cao nhất 78,0, chưa tới 80");
    expect(said.rsi3).toContain("không phải lý do để bỏ cách đếm");
    expect(said.rsi24).toContain("lệch 4,5 điểm");
    expect(said.rsiTop).toContain("RSI cao nhất ở sóng 3, như bài nói");
    expect([out.broken, out.checks.filter((c) => c.kind === "rsi").every((c) => c.state === "info")]).toEqual([0, true]);
  });
  it("says when the third wave reached 80, and which other wave had the highest", () => {
    const said = lines(read(GOOD, { ...AT, 3: 91, 12: 80 }));
    expect(said.rsi3).toContain("Sóng 3 có RSI cao nhất 80,0, đã tới 80 như bài đòi");
    expect(said.rsiTop).toContain("RSI cao nhất ở sóng 1, bài đòi ở sóng 3");
  });
  it("does not call 79,96 a reading of 80 while writing 80,0", () => {
    expect(lines(read(GOOD, { ...AT, 12: 79.96 })).rsi3).toContain("80,0, đã tới 80");
  });
  it("tells only the points there are", () => {
    expect(lines(read(GOOD.slice(0, 1), AT))).toEqual({});
    expect(lines(read(GOOD.slice(0, 3), { 3: 71.24, 7: 43 }))).toEqual({ rsi: "RSI ngày cao nhất trong sóng 1: 71,2. Thấp nhất quanh điểm 2: 43,0." });
  });
  it("says RSI is missing instead of reading part of a wave", () => {
    const said = lines(read(GOOD, AT, 3));
    expect(said.rsi).toBe("RSI ngày cao nhất trong sóng 1, 3, 5: thiếu; 78,0; 64,0. Thấp nhất quanh điểm 2, 4: 43,0; 38,5. Thiếu vì RSI cần đủ nến trước đó.");
    expect(said.rsiTop).toBeUndefined();
    expect(lines(countChecks(picked(GOOD).bars, picked(GOOD).picks))).toEqual({});
  });
  it("turns the readings over for a fall and says that side is not measured", () => {
    const said = lines(read([200, 180, 195, 150, 170, 140], { 3: 28, 9: 57, 12: 19, 17: 61, 19: 33 }));
    expect(said).toEqual({ rsi: "RSI ngày thấp nhất trong sóng 1, 3, 5: 28,0; 19,0; 33,0. Cao nhất quanh điểm 2, 4: 57,0; 61,0. Bài chỉ nêu mức cho sóng tăng, sóng giảm chưa đo." });
  });
});

describe("what the lesson reads of wave 4 in wave 2 (Bài 13)", () => {
  const guess = (turns: number[], tail: number[] = []) => {
    const { bars, picks } = picked(turns);
    return fourthGuess([...bars, ...tail.map((p, i) => bar(bars.length + i, p, p))], picks);
  };
  it("expects a deep fourth after a shallow second, and says when that zone lies inside wave 1", () => {
    // wave 2 gives back 40%, wave 3 runs 112 to 162: 61,8% and 78,6% of it are 131,1 and 122,7
    const out = guess([100, 120, 112, 162])!;
    expect(out).toMatchObject({ rising: true, back: 0.4, depth: "deep", clash: "none", limit: 120 });
    expect(out.zone!.map((v) => Number(v.toFixed(1)))).toEqual([131.1, 122.7]);
    expect(guess([100, 120, 112, 142])).toMatchObject({ clash: "part" });   // 123,5 to 118,4
    expect(guess([100, 120, 112, 130])).toMatchObject({ clash: "all" });    // 118,9 to 115,9
  });
  it("expects a shallow fourth after a deep second, and names no zone in between", () => {
    const deep = guess([100, 120, 105, 155])!;
    expect(deep.depth).toBe("shallow");
    expect(deep.zone!.map((v) => Number(v.toFixed(1)))).toEqual([143.2, 135.9]);
    expect(guess([100, 120, 109, 155])).toMatchObject({ depth: null, zone: null, clash: "none" });
  });
  it("takes both of the lesson's edges as deep or shallow whatever the rounding of the prices", () => {
    expect(guess([0.3, 0.5, 0.4, 0.9])).toMatchObject({ depth: "deep" });    // just 50% given back
    expect(guess([100, 200, 138.2, 300])).toMatchObject({ depth: "shallow" });
  });
  it("sets the time of wave 2 against wave 1: shorter is quick", () => {
    expect(guess([100, 120, 112, 162])).toMatchObject({ days: 4, before: 4, quick: false });
    const { bars, picks } = picked([100, 120, 112, 162]);
    const late = bars.slice(1), from = [{ ...picks[0], t: String(bars[1].t) }, ...picks.slice(1)];
    expect(fourthGuess(late, from)).toMatchObject({ days: 4, before: 3, quick: false });
    const held = [...bars.slice(0, 5), ...bars.slice(6)];
    expect(fourthGuess(held, picks)).toMatchObject({ days: 3, before: 4, quick: true });
  });
  it("turns over for a fall", () => {
    const fall = guess([200, 180, 188, 138])!;
    expect(fall).toMatchObject({ rising: false, depth: "deep", clash: "none", limit: 180 });
    expect(fall.zone!.map((v) => Number(v.toFixed(1)))).toEqual([168.9, 177.3]);
  });
  it("is there only while point 3 is the last, past point 1, not outdone since, and wave 2 kept its start", () => {
    for (const turns of [[100, 120, 112], GOOD.slice(0, 5), [100, 120, 99, 150], [100, 120, 105, 118]]) expect(guess(turns)).toBeNull();
    expect(guess([100, 120, 112, 162], [150])).not.toBeNull();
    expect(guess([100, 120, 112, 162], [163])).toBeNull();
  });
});
