import { type Check, type CountBar, type Pick, outdone, priceOf, readPicks, share, times, waveVolumes } from "./wave-count";

/** Đếm nhịp chỉnh (spec 2026-12-28-song-elliott-design.md, Bài 03): the owner picks where the wave before starts (0) and ends (1), then A, B, C and
 * perhaps D, E; this names the correction by its prices alone. The lesson's inner waves (3-3-5, 5-3-5) are not looked at. */
export const CORRECTION_LABELS = ["0", "1", "A", "B", "C", "D", "E"];
export type Kind = "regular" | "running" | "expanded" | "elongated" | "zigzag" | "contracting" | "expanding" | "resistance" | "support" | "running-triangle" | "none";
export type Correction = { rising: boolean; kind: Kind | null; checks: Check[] };

export const KIND_NAME: Record<Kind, string> = { regular: "flat tiêu chuẩn", running: "flat chạy đà", expanded: "flat mở rộng", elongated: "flat kéo dài", zigzag: "zigzag", contracting: "tam giác thu hẹp", expanding: "tam giác loe rộng",
  resistance: "tam giác kháng cự (cạnh trên nằm ngang)", support: "tam giác hỗ trợ (cạnh dưới nằm ngang)", "running-triangle": "tam giác chạy đà", none: "không khớp loại nào của bài" };
const TRIANGLES: Kind[] = ["contracting", "expanding", "resistance", "support", "running-triangle"];
export const isTriangle = (kind: Kind | null) => kind !== null && TRIANGLES.includes(kind);

// The lesson gives words, not limits, for these; chosen here and told in the notes.
const FLAT_B = 0.9, ZIGZAG_B = 0.8, SAME_C = 0.25, LONG_C = 2.618, LEVEL = 0.1;
const DEEP = 1 / 3;  // Bài 09, the lesson's own; it gives no number for "long enough", so the time is set against the wave before

const placed = (bars: CountBar[], picks: Pick[]) => picks.map((p) => bars.findIndex((b) => b.t === p.t));
const prices = (bars: CountBar[], picks: Pick[], at: number[]) => picks.map((p, i) => priceOf(bars[at[i]], p.side));

function threeLegs(b: number, c: number, pastA: boolean): Kind {
  if (b >= FLAT_B && c >= LONG_C) return "elongated";
  if (b > 1) return pastA ? "expanded" : "running";
  if (b >= FLAT_B) return Math.abs(c - 1) <= SAME_C ? "regular" : "none";
  return b < ZIGZAG_B && pastA ? "zigzag" : "none";
}

/** x: the prices turned so that the wave before rises; level: how far apart two turns may be and still lie on one level. */
function fiveLegs(x: number[], rising: boolean): Kind {
  const [, top, a, b, c, d, e] = x, level = LEVEL * (top - a);
  const flatBD = Math.abs(d - b) <= level, flatAC = Math.abs(c - a) <= level;
  if (flatBD && flatAC) return "none";
  if (d > b && c < a) return e === undefined || e < c ? "expanding" : "none";
  if (e !== undefined && e < c - (flatAC ? level : 0)) return "none";
  if (flatBD && c > a) return rising ? "resistance" : "support";
  if (flatAC && d < b) return rising ? "support" : "resistance";
  if (d < b && c > a) return b > top ? "running-triangle" : "contracting";
  return "none";
}

/** Bài 09: with its structure done but neither depth nor time, the lesson expects the correction to extend. Measured only after a rise, 29/12/2026. */
function terms(kind: Kind, back: number, days: number, before: number, rising: boolean): string {
  const short = days < before, told = `Ba điều kiện của bài: kết cấu ${kind === "none" ? "chưa khớp loại nào" : `khớp ${KIND_NAME[kind]}`}; độ sâu ${share(back)} sóng trước, ${back < DEEP ? "chưa đủ" : "đủ"} 1/3; thời gian ${days} phiên, ${short ? "" : "không "}ngắn hơn sóng trước (${before} phiên).`;
  if (!short || back >= DEEP) return told;
  return `${told} Bài coi là chưa xong, còn mở rộng; ${rising ? "số đo không thấy vậy: nhịp nông và ngắn như thế chỉ 19% thủng đáy trước khi có đỉnh mới, nhịp lùi từ 1/3 là 33%" : "app chỉ đo sau sóng tăng"}.`;
}

/** Bài 09: the volume of the waves A to E against wave A. */
function legsCheck(bars: CountBar[], at: number[]): Check {
  const legs = waveVolumes(bars, at.slice(1)), names = CORRECTION_LABELS.slice(2), base = { id: "legs", kind: "volume" as const };
  if (legs.some((v) => v === null)) return { ...base, state: "info", text: "Nến của mã này không đủ khối lượng để so các sóng A đến E." };
  const all = legs as number[], least = all.indexOf(Math.min(...all)), ok = least === 4;
  return { ...base, state: ok ? "ok" : "off", text: `Khối lượng trung bình một phiên so với sóng A: ${all.slice(1).map((v, i) => `${names[i + 1]} ${share(v / all[0])}`).join(", ")}; bài: thấp nhất ở sóng E${ok ? "" : `, ở đây là sóng ${names[least]}`}.` };
}

export type Corrected = 2 | 4;
/** Bài 09: the two points of Đếm sóng between which the wave before wave 2 or 4 runs; null until both are counted. */
export const waveBefore = (waves: Pick[], wave: Corrected): Pick[] | null => (waves.length >= wave ? waves.slice(wave - 2, wave) : null);
/** The wave of Đếm sóng this correction is, known by the points 0 and 1 being the same in both counts; nothing else is kept. */
export function correctedWave(waves: Pick[], picks: Pick[]): Corrected | null {
  if (picks.length < 2) return null;
  return ([2, 4] as const).find((wave) => waveBefore(waves, wave)?.every((p, i) => p.t === picks[i].t && p.side === picks[i].side)) ?? null;
}

export function correctionChecks(bars: CountBar[], picks: Pick[], wave: Corrected | null = null): Correction {
  const at = placed(bars, picks), price = prices(bars, picks, at), n = picks.length;
  const rising = picks[0]?.side !== "high", x = price.map((p) => (rising ? p : -p));
  const checks: Check[] = [], note = (id: string, text: string, state: Check["state"] = "info") => { checks.push({ id, kind: "note", state, text }); };
  let kind: Kind | null = null;
  if (n >= 5) {
    const [start, top, a, b, c] = x, first = top - a, back = (top - Math.min(...x.slice(2))) / (top - start);
    const lengthB = (b - a) / first, lengthC = (b - c) / first;
    kind = back >= 1 ? "none" : n > 5 ? fiveLegs(x, rising) : threeLegs(lengthB, lengthC, c < a);
    const shallow = kind === "zigzag" ? "50% đến 79% cho zigzag" : isTriangle(kind) ? "30% đến 50% cho tam giác" : kind === "none" ? "30% đến 50% cho flat, tam giác và 50% đến 79% cho zigzag" : "30% đến 50% cho flat";
    if (back >= 1) note("depth", "Nhịp này đã lùi hết sóng trước: không còn là nhịp chỉnh của sóng đó.", "bad");
    else note("depth", `Nhịp chỉnh lùi lại ${share(back)} sóng trước; bài nêu ${shallow}.`);
    const marks = kind === "running" || kind === "expanded" ? "; bài nêu B 1,236 đến 1,382, C 1,618 khi mở rộng" : kind === "regular" ? "; bài nêu C bằng A" : kind === "elongated" ? "; bài nêu C 2,618" : "";
    note("lengths", `Sóng B dài ${times(lengthB)} lần sóng A, sóng C dài ${times(lengthC)} lần sóng A${marks}.`);
    if (n === 5 && kind === "none" && back < 1 && c > a) note("maybe", "Sóng C chưa qua điểm A: nếu còn sóng D, E thì bấm thêm để xét là tam giác.");
    if (back < 1) note("terms", terms(kind, back, at[n - 1] - at[1], at[1] - at[0], rising));
    if (isTriangle(kind) && n === 7) checks.push(legsCheck(bars, at));
    if (isTriangle(kind)) {
      if (wave === 2) note("second", "Đây là sóng 2 trong Đếm sóng, mà bài cấm tam giác ở sóng 2: theo bài, một trong hai cách đếm sai.", "bad");
      else if (wave === 4) note("second", "Đây là sóng 4 trong Đếm sóng: bài cho phép tam giác ở đó.", "ok");
      else note("second", "Bài cấm tam giác ở sóng 2: nếu sóng trước là sóng 1 thì cách đếm này sai.");
    }
  }
  for (const c of outdone(bars, picks, at, CORRECTION_LABELS)) checks.push(c);
  return { rising, kind, checks };
}

type End = { t: string; p: number };
/** The edges A-C and B-D of a triangle, by candles as the chart draws them, up to the last candle; E is not used, as the lesson says. */
export function triangleLines(bars: CountBar[], picks: Pick[]): [End, End][] {
  if (!isTriangle(correctionChecks(bars, picks).kind)) return [];
  const at = placed(bars, picks), price = prices(bars, picks, at), last = bars.length - 1;
  return [[2, 4], [3, 5]].map(([a, z]) => [{ t: picks[a].t, p: price[a] }, { t: String(bars[last].t), p: price[a] + ((price[z] - price[a]) / (at[z] - at[a])) * (last - at[a]) }]);
}

export type Entry = { price: number; on: string | null };
/** The lesson's two entries in the direction of the wave before: a close past the edge B-D, then one past D. on: the first such close after the last point;
 * line.price: the edge at the last candle. */
export function triangleEntries(bars: CountBar[], picks: Pick[]): { side: "above" | "below"; line: Entry; top: Entry } | null {
  const edge = triangleLines(bars, picks)[1];
  if (!edge) return null;
  const at = placed(bars, picks), price = prices(bars, picks, at), way = picks[0].side === "low" ? 1 : -1;
  const slope = (price[5] - price[3]) / (at[5] - at[3]), first = (level: (i: number) => number) => {
    const i = bars.findIndex((b, j) => j > at[at.length - 1] && way * (Number(b.c) - level(j)) > 0);
    return i < 0 ? null : String(bars[i].t);
  };
  return { side: way > 0 ? "above" : "below", line: { price: edge[1].p, on: first((i) => price[3] + slope * (i - at[3])) }, top: { price: price[5], on: first(() => price[5]) } };
}

/** Bài 11: the channel of a flat or a zigzag, along the point 1 and B and through A: upper(i) at candle i, wide from there to the line of A. The lesson draws none
 * for a plain flat. */
function channelOf(bars: CountBar[], picks: Pick[]) {
  const { kind } = correctionChecks(bars, picks);
  if (picks.length !== 5 || kind === null || kind === "none" || kind === "regular" || isTriangle(kind)) return null;
  const at = placed(bars, picks), price = prices(bars, picks, at), slope = (price[3] - price[1]) / (at[3] - at[1]);
  const upper = (i: number) => price[3] + slope * (i - at[3]);
  return { at, slope, upper, wide: upper(at[2]) - price[2] };
}

/** What Đếm nhịp chỉnh draws: a triangle's edges, or the upper, middle and lower line of the channel up to the newest candle. */
export function correctionLines(bars: CountBar[], picks: Pick[]): [End, End][] {
  const c = channelOf(bars, picks), last = bars.length - 1;
  if (!c) return triangleLines(bars, picks);
  return ([[1, 0], [2, 0.5], [2, 1]] as const).map(([k, part]) => [c.at[k], last].map((i) => ({ t: String(bars[i].t), p: c.upper(i) - part * c.wide })) as [End, End]);
}

export type Levels = { side: "above" | "below"; first: "edge" | "top"; middle: Entry | null; edge: Entry | null; top: Entry; lost: string | null };
/** Bài 11: the three closes the lesson waits for after a flat or a zigzag: the middle of the channel (watch), its upper line (a small order), the high B (confirmed).
 * on: the first such close after C, before one past C (lost), which says the correction was not over. first: the one of the last two that price meets first; with B
 * past the point 1 the channel runs away from B, so B is always the nearer. */
export function correctionLevels(bars: CountBar[], picks: Pick[]): Levels | null {
  const { kind } = correctionChecks(bars, picks);
  if (picks.length !== 5 || kind === null || kind === "none" || isTriangle(kind)) return null;
  const at = placed(bars, picks), price = prices(bars, picks, at), way = picks[0].side === "low" ? 1 : -1, c = channelOf(bars, picks), last = bars.length - 1;
  const under = bars.findIndex((b, i) => i > at[4] && way * (Number(b.c) - price[4]) < 0), end = under < 0 ? bars.length : under;
  const entry = (level: (i: number) => number): Entry => {
    const past = bars.find((b, i) => i > at[4] && i < end && way * (Number(b.c) - level(i)) > 0);
    return { price: level(last), on: past ? String(past.t) : null };
  };
  return { side: way > 0 ? "above" : "below", first: c && way * c.slope > 0 ? "top" : "edge", middle: c && entry((i) => c.upper(i) - c.wide / 2), edge: c && entry(c.upper),
    top: entry(() => price[3]), lost: under < 0 ? null : String(bars[under].t) };
}

const LATE = 5, USUAL = 50;
/** Bài 04: the average volume of the last 5 candles against the last 50, the 5 among them; right before the first close past the edge B-D (`before`)
 * once there is one. ratio is null with fewer than 50 candles or one without volume; the whole is null unless a triangle. */
export function triangleVolume(bars: CountBar[], picks: Pick[]): { ratio: number | null; before: string | null } | null {
  const entry = triangleEntries(bars, picks);
  if (!entry) return null;
  const before = entry.line.on, end = before ? bars.findIndex((b) => b.t === before) : bars.length;
  const volumes = bars.slice(Math.max(0, end - USUAL), end).map((b) => b.v).filter((v): v is number => typeof v === "number" && v > 0);
  const mean = (part: number[]) => part.reduce((a, v) => a + v, 0) / part.length;
  return { ratio: volumes.length === USUAL ? mean(volumes.slice(-LATE)) / mean(volumes) : null, before };
}

export type Legs = 3 | 5;
export type Inner = { a: Legs | null; last: Legs | null };
export type KeptInner = Record<string, Legs>;
const innerKey = (picks: Pick[], wave: keyof Inner) => (wave === "a" ? picks.slice(1, 3) : picks.slice(3, 5)).map((p) => p.t).join("/");
const has = (picks: Pick[], wave: keyof Inner) => picks.length >= (wave === "a" ? 3 : 5);
/** Bài 13: the owner's own count of the inner waves, kept by the two ends of the wave it was counted in, so a moved point forgets it. */
export function countInner(kept: KeptInner, picks: Pick[], wave: keyof Inner, legs: Legs | null): KeptInner {
  const key = innerKey(picks, wave), rest = Object.entries(kept).filter(([k]) => k !== key);
  return Object.fromEntries(legs === null ? rest : [...rest, [key, legs]]);
}
export function readInner(kept: Record<string, unknown>, picks: Pick[]): Inner {
  const of = (wave: keyof Inner): Legs | null => { const v = has(picks, wave) ? kept[innerKey(picks, wave)] : null; return v === 3 || v === 5 ? v : null; };
  return { a: of("a"), last: of("last") };
}

const FLATS: Kind[] = ["regular", "running", "expanded", "elongated"];
/** Bài 13: which kinds the counted inner waves leave: A of three waves is no zigzag, of five only a zigzag; a last wave of five ends an A-B-C, of three a W-X-Y. */
export function innerChecks(bars: CountBar[], picks: Pick[], { a, last }: Inner): Check[] {
  const { kind, checks } = correctionChecks(bars, picks), n = picks.length;
  if (n < 3 || checks.some((c) => c.id === "depth" && c.state === "bad")) return [];
  const out: Check[] = [], add = (id: string, state: Check["state"], text: string) => { out.push({ id, kind: "note", state, text }); };
  const named = kind !== null && kind !== "none" ? kind : null, end = n === 5 ? last : null, double = a === 3 && end === 3;
  if (a === 3) {
    const wrong = named === "zigzag" && !double;
    add("innerA", wrong ? "bad" : named || double ? "ok" : "info", `Sóng A có 3 sóng con: loại zigzag, chỉ còn flat (3-3-5), W-X-Y hoặc tam giác${wrong ? ", mà giá ở đây lại khớp zigzag; nhịp cuối cũng 3 sóng con thì là W-X-Y" : ""}.`);
  } else if (a === 5) {
    const wrong = named !== null && (FLATS.includes(named) || isTriangle(named));
    add("innerA", wrong ? "bad" : named ? "ok" : "info", `Sóng A có 5 sóng con: chỉ còn zigzag (5-3-5)${wrong ? `, mà giá ở đây lại khớp ${KIND_NAME[named!]}` : ""}.`);
  }
  if (end === 3) {
    if (a === 5) add("innerLast", "bad", "Nhịp cuối mới có 3 sóng con mà sóng A có 5: không khớp A-B-C (nhịp cuối phải 5 sóng), cũng không khớp W-X-Y (W phải là nhịp 3 sóng). Theo bài thì nhịp cuối có thể chưa xong.");
    else add("innerLast", a === 3 ? "ok" : "info", `Nhịp cuối có 3 sóng con: ${a === 3 ? "là" : "nếu sóng A cũng 3 sóng con thì là"} W-X-Y, các điểm A, B, C ở đây là cuối W, X, Y. Bài cấm W hoặc Y lại là một W-X-Y nhỏ hơn.`);
  } else if (end === 5) add("innerLast", a === null ? "info" : "ok", `Nhịp cuối có 5 sóng con: là nhịp chỉnh đơn A-B-C${a === 3 ? " kiểu flat (3-3-5)" : a === 5 ? " kiểu zigzag (5-3-5)" : ""}.`);
  return out;
}

export type Structure = "zigzag" | "flat" | "tam giác" | "W-X-Y";
/** Bài 13: the pattern waves 2 and 4 are compared by; null when it has no name or its inner waves contradict its prices. */
export function structureOf(bars: CountBar[], picks: Pick[], inner: Inner): Structure | null {
  const { kind, checks } = correctionChecks(bars, picks);
  if (kind === null || [...checks, ...innerChecks(bars, picks, inner)].some((c) => c.state === "bad" && c.id !== "second")) return null;
  if (picks.length === 5 && inner.a === 3 && inner.last === 3) return "W-X-Y";
  return kind === "zigzag" ? "zigzag" : FLATS.includes(kind) ? "flat" : isTriangle(kind) ? "tam giác" : null;
}
export type Structures = Record<Corrected, Structure | null>;
/** The corrections of the other wave put aside, as kept on the browser: shape not trusted. */
export type Aside = Partial<Record<Corrected, unknown>>;
const asideOf = (bars: CountBar[], waves: Pick[], aside: Aside, wave: Corrected): Pick[] | null => {
  const picks = readPicks(JSON.stringify(aside[wave] ?? []), bars, CORRECTION_LABELS);
  return correctedWave(waves, picks) === wave ? picks : null;
};
export function structuresOf(bars: CountBar[], waves: Pick[], live: Pick[], aside: Aside, kept: KeptInner): Structures {
  const now = correctedWave(waves, live);
  const of = (wave: Corrected) => { const picks = now === wave ? live : asideOf(bars, waves, aside, wave); return picks && structureOf(bars, picks, readInner(kept, picks)); };
  return { 2: of(2), 4: of(4) };
}
/** Takes up `wave`, which must be counted: the correction in hand is put aside under its own wave, the one put aside for `wave` comes back. */
export function swapWave(bars: CountBar[], waves: Pick[], live: Pick[], aside: Aside, wave: Corrected): { picks: Pick[]; aside: Aside } {
  const now = correctedWave(waves, live);
  if (now === wave) return { picks: live, aside };
  const next: Aside = { ...aside };
  delete next[wave];
  if (now) next[now] = live;
  return { picks: asideOf(bars, waves, aside, wave) ?? waveBefore(waves, wave)!, aside: next };
}
export function structureCheck({ 2: two, 4: four }: Structures): Check | null {
  if (!two && !four) return null;
  const base = { id: "structure", kind: "back" as const }, head = "Hoán đổi về kết cấu";
  if (!two || !four) return { ...base, state: "wait", text: `${head}: sóng ${two ? 2 : 4} là ${two ?? four}, chưa gọi được tên sóng ${two ? 4 : 2}; xét sóng đó trong Đếm nhịp chỉnh để so.` };
  return two === four ? { ...base, state: "off", text: `${head}: sóng 2 và sóng 4 đều là ${two}; bài cấm, và coi hai nhịp cùng kiểu là không cùng cấp độ sóng.` }
    : { ...base, state: "ok", text: `${head}: sóng 2 là ${two}, sóng 4 là ${four}; khác kiểu như bài đòi.` };
}

export type MacdPoint = { t: string | number; macd: number; signal: number };
const WEEKLY = { sessions: 25, crossings: 2 };  // Bài 15: "tối thiểu 5 đến 8 tuần" and "ít nhất 2 nhịp"
/** Bài 15, from point C: the lesson's degree of the correction, by its length and by how often the daily MACD changes sides between point 1 and the last point.
 * It names what was counted; prices after either degree were not told apart. */
export function degreeCheck(bars: CountBar[], picks: Pick[], wave: Corrected | null, macd: MacdPoint[] | undefined): Check | null {
  if (picks.length < 5) return null;
  const at = placed(bars, picks), from = at[1], to = at[at.length - 1], days = to - from, by = new Map((macd ?? []).map((m) => [m.t, m.macd > m.signal]));
  const over = bars.slice(from, to + 1).map((b) => by.get(b.t)), weeks = Number((days / 5).toFixed(1)).toLocaleString("vi-VN");
  const say = (text: string): Check => ({ id: "degree", kind: "note", state: "info", text: `Cấp độ (Bài 15): nhịp chỉnh dài ${days} phiên (khoảng ${weeks} tuần)${text}` });
  if (over.some((v) => v === undefined)) return say(". Thiếu MACD ở một số nến của nhịp này nên chưa xếp cấp được.");
  const crossings = over.filter((v, i) => i > 0 && v !== over[i - 1]).length, long = days >= WEEKLY.sessions, turned = crossings >= WEEKLY.crossings;
  const inside = wave ? ` Bạn đang gọi đây là sóng ${wave}: nếu các sóng khác thuộc cấp tuần thì theo bài, đây có thể chỉ là nhịp chỉnh con bên trong sóng đẩy.` : "";
  return say(`, MACD ngày cắt Signal ${crossings} lần: ${long && turned ? "đủ cả hai điều kiện của bài cho cấp tuần." : long || turned ? "hai dấu hiệu không cùng chiều, bài không nói xếp cấp nào." : `theo bài là cấp ngày.${inside}`}`);
}
