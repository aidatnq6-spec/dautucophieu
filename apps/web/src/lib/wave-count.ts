import { formatDecimal } from "./format";

/** Kiểm tra cách đếm của bạn (spec 2026-12-28-song-elliott-design.md, bước 3): the owner picks the points 0 to 5 on the daily chart, this checks the
 * lesson's arithmetic. It never picks a point by itself and never says which wave comes next. */
export type CountBar = { t: string | number; o?: string; h?: string; l?: string; c: string; v?: number };
export type Side = "high" | "low";
/** Only the candle and its side are kept; the price is read from the chart, whose prices are adjusted again after a dividend. */
export type Pick = { t: string; side: Side };
export type Check = { id: string; kind: "rule" | "back" | "volume" | "rsi" | "note"; state: "ok" | "bad" | "off" | "wait" | "info"; text: string };
export type Reading = { t: string | number; v: number };
/** What the six points make (Bài 02): an impulse, a diagonal narrowing (1 > 3 > 5) or widening (1 < 3 < 5), or none of them; null before the sixth. */
export type Shape = "impulse" | "narrowing" | "widening" | "none";
export type Count = { rising: boolean; broken: number; shape: Shape | null; checks: Check[] };

export const WAVE_LABELS = ["0", "1", "2", "3", "4", "5"];
const ALIKE_DEPTH = 0.1, ALIKE_TIME = 1.5;  // the lesson only says "the same": two depths under 10 points apart, one wave under 1,5 times as long
const EXTENDED = 1.618;  // Bài 07 only says "much longer than the other two"
const RSI_THIRD = 80, RSI_BESIDE = 3;  // Bài 10: the mark for wave 3; the lesson gives no span for the RSI "at" a low
const REACH = 2;  // candles each side of the press among which the furthest is taken: a finger does not hit one candle

const dmy = (t: string) => t.split("-").reverse().join("/");
export const num = (v: number) => formatDecimal(v.toFixed(2), 2);
export const times = (v: number) => formatDecimal(v.toFixed(4), 2);
export const share = (v: number) => `${formatDecimal((v * 100).toFixed(2), 0)}%`;
export const priceOf = (bar: CountBar, side: Side) => Number((side === "high" ? bar.h : bar.l) ?? bar.c);
const other = (side: Side): Side => (side === "high" ? "low" : "high");

/** The next point from a press: highs and lows in turn, the first on the side of its candle nearer to the press (`low` settles it when given). */
export function addPick(bars: CountBar[], picks: Pick[], at: { t: string | number; p: number }, low?: boolean, labels = WAVE_LABELS): { picks: Pick[] } | { why: string } {
  const n = picks.length, last = picks.at(-1), pressed = bars.findIndex((b) => b.t === at.t);
  if (n >= labels.length) return { why: `Đã đủ ${labels.length} điểm.` };
  if (pressed < 0) return { why: "Chưa bấm trúng nến nào." };
  const after = last ? bars.findIndex((b) => b.t === last.t) : -1;
  if (pressed <= after) return { why: `Điểm ${labels[n]} phải nằm sau điểm ${labels[n - 1]} (${dmy(last!.t)}).` };
  const near = (s: Side) => Math.abs(priceOf(bars[pressed], s) - at.p);
  const side: Side = last ? other(last.side) : low ?? near("low") <= near("high") ? "low" : "high";
  const way = side === "high" ? 1 : -1;
  let best = pressed;
  for (let i = Math.max(after + 1, pressed - REACH); i <= Math.min(bars.length - 1, pressed + REACH); i++) {
    if (way * (priceOf(bars[i], side) - priceOf(bars[best], side)) > 0) best = i;
  }
  if (last && way * (priceOf(bars[best], side) - priceOf(bars[after], last.side)) <= 0) return { why: `Điểm ${labels[n]} phải ${way > 0 ? "cao" : "thấp"} hơn điểm ${labels[n - 1]}.` };
  return { picks: [...picks, { t: String(bars[best].t), side }] };
}

export function readPicks(raw: string | null, bars: CountBar[], labels = WAVE_LABELS): Pick[] {
  try {
    const kept: unknown = JSON.parse(raw ?? "[]");
    const days = new Set(bars.map((b) => b.t));
    const good = Array.isArray(kept) && kept.length <= labels.length && kept.every((p, i) => days.has(p?.t) && (p.side === "high" || p.side === "low")
      && (i === 0 || (p.side !== kept[i - 1].side && p.t > kept[i - 1].t)));
    return good ? kept as Pick[] : [];
  } catch { return []; }
}

/** The candles further than a picked turn inside the two waves beside it. advice: what to do about the one at turn i; before: it comes before that turn. */
export function outdone(bars: CountBar[], picks: Pick[], at: number[], labels: string[], advice: (i: number, before: boolean) => string = () => "xem lại điểm này"): Check[] {
  return picks.flatMap((p, i) => {
    const sign = p.side === "high" ? 1 : -1, from = at[i - 1] ?? at[i], to = at[i + 1] ?? at[i];
    let far = at[i];
    for (let j = from + 1; j < to; j++) if (sign * (priceOf(bars[j], p.side) - priceOf(bars[far], p.side)) > 0) far = j;
    return far === at[i] ? [] : [{ kind: "note" as const, id: `past${i}`, state: "info" as const, text: `Nến ngày ${dmy(String(bars[far].t))} ${sign > 0 ? "cao" : "thấp"} hơn điểm ${labels[i]} (${num(priceOf(bars[far], p.side))}); ${advice(i, far < at[i])}.` }];
  });
}

/** Bài 07: the one of waves 1, 3, 5 far longer than the next, by price, and the lesson's marks for the other two in that case. price: points 0 to 5. */
function extension(price: number[]): string {
  const run = (a: number, z: number) => Math.abs(price[z] - price[a]), long = (k: number) => run(k - 1, k);
  const [first, second] = [1, 3, 5].sort((a, b) => long(b) - long(a)), ratio = long(first) / long(second);
  if (ratio < EXTENDED) return `Không có sóng mở rộng: sóng dài nhất (sóng ${first}) chỉ bằng ${times(ratio)} lần sóng dài nhì, dưới mức 1,618 app chọn vì bài không cho số.`;
  const base = "lần quãng từ điểm 0 đến điểm 3";
  const marks = first === 3 ? `sóng 5 bằng 1; 0,618; 0,5 hoặc 0,382 lần sóng 1 (ở đây ${times(long(5) / long(1))}), hoặc bằng 0,382; 0,5; 0,618 ${base} (ở đây ${times(long(5) / run(0, 3))})`
    : first === 5 ? `sóng 5 bằng 1,618; 2 hoặc 2,618 ${base} (ở đây ${times(long(5) / run(0, 3))})`
      : `sóng 5 bằng 1 hoặc 0,618 lần sóng 3 (ở đây ${times(long(5) / long(3))}), và quãng từ điểm 2 đến điểm 5 bằng 0,618; 0,786 hoặc 1 lần sóng 1 (ở đây ${times(run(2, 5) / long(1))})`;
  return `Sóng mở rộng: sóng ${first}, dài ${times(ratio)} lần sóng dài nhì. Khi đó bài nêu ${marks}.`;
}

/** The average volume of one session in each wave between two points; null for a wave with a candle without volume. at: the points' candles. */
export function waveVolumes(bars: CountBar[], at: number[]): (number | null)[] {
  return at.slice(1).map((to, i) => {
    const part = bars.slice(at[i] + 1, to + 1).map((b) => b.v);
    return part.length > 0 && part.every((v) => typeof v === "number" && v > 0) ? (part as number[]).reduce((a, v) => a + v, 0) / part.length : null;
  });
}

/** Bài 10: RSI on its best in waves 1, 3, 5 and at its worst within RSI_BESIDE candles of points 2 and 4, as it was measured on VN100 29/12/2026. A reading
 * with a candle missing is told as missing. Never a broken rule: random prices keep the lesson's marks as often. at: the points' candles. */
function rsiChecks(bars: CountBar[], at: number[], rising: boolean, rsi: Reading[]): Check[] {
  const n = at.length, by = new Map(rsi.map((r) => [r.t, r.v]));
  if (n < 2) return [];
  const best = (from: number, to: number, high: boolean) => {
    const part = bars.slice(Math.max(0, from), to + 1).map((b) => by.get(b.t));
    return part.some((v) => v === undefined) ? null : Math.round(10 * (high ? Math.max : Math.min)(...(part as number[]))) / 10;
  };
  const one = (v: number | null) => (v === null ? "thiếu" : formatDecimal(v.toFixed(1), 1));
  const tops = [1, 3, 5].filter((k) => k < n).map((k) => ({ k, v: best(at[k - 1] + 1, at[k], rising) }));
  const lows = [2, 4].filter((k) => k < n).map((k) => ({ k, v: best(at[k] - RSI_BESIDE, at[k] + RSI_BESIDE, !rising) }));
  const told = (what: string, all: { k: number; v: number | null }[]) => `${what} ${all.map((x) => x.k).join(", ")}: ${all.map((x) => one(x.v)).join("; ")}.`;
  const info = (id: string, text: string): Check => ({ kind: "rsi", id, state: "info", text });
  const out = [info("rsi", [told(`RSI ngày ${rising ? "cao" : "thấp"} nhất trong sóng`, tops), lows.length > 0 && told(`${rising ? "Thấp" : "Cao"} nhất quanh điểm`, lows),
    [...tops, ...lows].some((x) => x.v === null) && "Thiếu vì RSI cần đủ nến trước đó.", !rising && "Bài chỉ nêu mức cho sóng tăng, sóng giảm chưa đo."].filter(Boolean).join(" "))];
  if (!rising) return out;
  const [first, third, fifth] = tops.map((x) => x.v), [second, fourth] = lows.map((x) => x.v);
  if (third != null) out.push(info("rsi3", `Sóng 3 có RSI cao nhất ${one(third)}, ${third >= RSI_THIRD ? "đã tới 80 như bài đòi" : "chưa tới 80; bài coi đó mới là sóng con đầu tiên của sóng 3"}. Đã đo: 42% đến 66% số sóng 3 đúng ba nguyên tắc tới 80, giá xáo trộn cũng 47% đến 58%, nên đây không phải lý do để bỏ cách đếm.`));
  if (second != null && fourth != null) out.push(info("rsi24", `RSI quanh điểm 2 và 4 lệch ${one(Math.abs(second - fourth))} điểm; bài nói xấp xỉ nhau. Đã đo: thường lệch 8 đến 10 điểm, chỉ khoảng 1/4 số lần lệch trong 5 điểm.`));
  if (first != null && third != null && fifth != null) {
    const top = Math.max(first, third, fifth), where = tops.filter((x) => x.v === top).map((x) => x.k);
    out.push(info("rsiTop", `RSI cao nhất ở sóng ${where.join(", ")}, ${where.includes(3) ? "như bài nói" : "bài đòi ở sóng 3"}. Đã đo: 62% đến 65% số lần là sóng 3, giá xáo trộn cũng 62% đến 66%.`));
  }
  return out;
}

/** The three classical rules, the share waves 2 and 4 give back, the volume of each wave against the lesson's table (a diagonal has
 * its own, Bài 06), RSI when the chart's is given (Bài 10). */
export function countChecks(bars: CountBar[], picks: Pick[], rsi?: Reading[]): Count {
  const at = picks.map((p) => bars.findIndex((b) => b.t === p.t)), price = picks.map((p, i) => priceOf(bars[at[i]], p.side));
  const rising = picks[0]?.side !== "high", way = rising ? 1 : -1, n = picks.length;
  const len = (k: number) => Math.abs(price[k] - price[k - 1]);  // wave k runs from point k-1 to point k
  const checks: Check[] = [];
  const add = (kind: Check["kind"], id: string, state: Check["state"], text: string) => { checks.push({ kind, id, state, text }); };

  if (n < 3) add("rule", "second", "wait", "Sóng 2 không được qua điểm đầu sóng 1: cần điểm 2.");
  else if (way * (price[2] - price[0]) <= 0) add("rule", "second", "bad", `Sóng 2 lùi lại ${share(len(2) / len(1))} sóng 1, chạm hoặc qua điểm đầu sóng 1.`);
  else add("rule", "second", "ok", `Sóng 2 lùi lại ${share(len(2) / len(1))} sóng 1, chưa qua điểm đầu sóng 1.`);
  if (n < 6) add("rule", "third", "wait", "Sóng 3 không được ngắn nhất: cần đủ điểm 5.");
  else {
    const lengths = `sóng 1, 3, 5 dài ${[1, 3, 5].map((k) => num(len(k))).join("; ")}`, short = len(3) < Math.min(len(1), len(5));
    add("rule", "third", short ? "bad" : "ok", short ? `Sóng 3 ngắn nhất (${lengths}).` : `Sóng 3 không ngắn nhất (${lengths}).`);
  }
  const touching = n >= 5 && way * (price[4] - price[1]) <= 0;
  const tapered: Shape | null = n < 6 ? null : len(1) > len(3) && len(3) > len(5) ? "narrowing" : len(1) < len(3) && len(3) < len(5) ? "widening" : null;
  const into = n >= 5 ? `Sóng 4 về ${num(price[4])}, chạm vùng giá sóng 1 (${num(price[1])})` : "";
  if (n < 5) add("rule", "fourth", "wait", "Sóng 4 không được vào vùng giá sóng 1, trừ sóng chéo: cần điểm 4.");
  else if (touching && n < 6) add("rule", "fourth", "wait", `${into}: không còn là sóng đẩy, chỉ còn hợp lệ nếu là sóng chéo. Cần điểm 5.`);
  else if (touching && !tapered) add("rule", "fourth", "bad", `${into}, mà sóng 1, 3, 5 không ngắn dần cũng không dài dần: không phải sóng đẩy, không phải sóng chéo.`);
  else if (touching) add("rule", "fourth", "ok", `${into}: sóng chéo thì phải như vậy; sóng 1, 3, 5 ${tapered === "narrowing" ? "ngắn" : "dài"} dần.`);
  else add("rule", "fourth", "ok", `Sóng 4 về ${num(price[4])}, chưa vào vùng giá sóng 1 (${num(price[1])}).`);

  if (n >= 3 && way * (price[2] - price[0]) > 0) {
    const back = len(2) / len(1);
    add("back", "back2", "info", `Sóng 2 lùi ${share(back)}: Bài 01 nêu 70% đến 90%; Bài 02 nêu 38%, 50%, 62% cho sóng đẩy và khoảng 80% cho sóng chéo thu hẹp.`);
  }
  if (n >= 4) add("back", "long3", "info", `Sóng 3 dài ${times(len(3) / len(1))} lần sóng 1; bài nêu 1,618; 2; 2,618 cho sóng đẩy và 0,618; 0,786 cho sóng chéo thu hẹp.`);
  if (n >= 5) add("back", "back4", "info", `Sóng 4 lùi lại ${share(len(4) / len(3))} sóng 3; bài nêu 24% hoặc 38% cho sóng đẩy.`);
  if (n >= 5 && !touching && way * (price[2] - price[0]) > 0) {
    const depth = [len(2) / len(1), len(4) / len(3)], time = [at[2] - at[1], at[4] - at[3]];
    const deep = Math.abs(depth[0] - depth[1]) < ALIKE_DEPTH, long = Math.max(...time) / Math.min(...time) < ALIKE_TIME;
    const verdict = deep && long ? "gần nhau cả độ sâu và thời gian, bài đòi khác ít nhất một" : deep ? "độ sâu gần nhau, khác thời gian" : long ? "khác độ sâu, thời gian gần nhau" : "khác cả độ sâu và thời gian";
    add("back", "alternate", deep && long ? "off" : "ok", `Hoán đổi: sóng 2 lùi ${share(depth[0])} trong ${time[0]} phiên, sóng 4 lùi ${share(depth[1])} trong ${time[1]} phiên; ${verdict}.`);
  }
  if (n >= 6) add("back", "long5", "info", `Sóng 5 dài ${times(len(5) / len(1))} lần sóng 1, thời gian ${times((at[5] - at[4]) / (at[1] - at[0]))} lần.`);
  if (n >= 6 && !touching && checks.every((c) => c.state !== "bad")) add("back", "extended", "info", extension(price));
  if (n >= 6 && way * (price[5] - price[3]) <= 0) add("back", "cut5", "info", "Sóng 5 không qua đỉnh sóng 3: bài gọi là sóng 5 bị cụt, vẫn được phép.".replace("đỉnh", rising ? "đỉnh" : "đáy"));

  if (rising && n >= 3) {
    const volume = waveVolumes(bars, at);
    if (volume.some((v) => v === null)) add("volume", "volume", "info", "Nến của mã này không đủ khối lượng để so.");
    else if (touching && n < 6) add("volume", "volume", "wait", "Khối lượng: cần điểm 5 để biết so theo sóng chéo thu hẹp hay mở rộng.");
    else if (touching) {
      const [one, , three, , five] = volume as number[], shrinks = tapered === "narrowing";
      if (tapered) add("volume", "volume", (shrinks ? one > three && three > five : one < three && three < five) ? "ok" : "off",
        `Khối lượng trung bình một phiên của sóng 3 và 5 bằng ${share(three / one)} và ${share(five / one)} sóng 1; bài: ${shrinks ? "giảm dần ở sóng chéo thu hẹp" : "tăng dần ở sóng chéo mở rộng"}.`);
    } else for (const [a, more, b] of [[2, false, 1], [3, true, 2], [4, false, 3], [5, false, 3]] as const) {
      if (n <= a) continue;
      const ratio = volume[a - 1]! / volume[b - 1]!, ok = more ? ratio > 1 : ratio < 1;
      add("volume", `volume${a}`, ok ? "ok" : "off", `Khối lượng trung bình một phiên của sóng ${a} bằng ${share(ratio)} sóng ${b}; bài: ${more ? "cao hơn" : "thấp hơn"}.`);
    }
  }
  if (rsi) checks.push(...rsiChecks(bars, at, rising, rsi));
  checks.push(...outdone(bars, picks, at, WAVE_LABELS, (i, before) => (i === 4 && before && !touching ? "nếu sóng 4 là tam giác thì bài cho phép, miễn điểm 4 nằm ngoài vùng giá sóng 1; không thì " : "") + "xem lại điểm này"));
  const broken = checks.filter((c) => c.state === "bad").length;
  return { rising, broken, shape: n < 6 ? null : broken > 0 ? "none" : touching ? tapered : "impulse", checks };
}

/** The lines 1-3 and 2-4 of a diagonal, straight by candles as the chart draws them, up to the fifth point. */
export function diagonalLines(bars: CountBar[], picks: Pick[]): { t: string; p: number }[][] {
  const { shape } = countChecks(bars, picks);
  if (shape !== "narrowing" && shape !== "widening") return [];
  const at = picks.map((p) => bars.findIndex((b) => b.t === p.t)), price = picks.map((p, i) => priceOf(bars[at[i]], p.side));
  return [[1, 3], [2, 4]].map(([a, z]) => [{ t: picks[a].t, p: price[a] }, { t: picks[5].t, p: price[a] + ((price[z] - price[a]) / (at[z] - at[a])) * (at[5] - at[a]) }]);
}

/** The close that ends the count. Bài 04: past point 0 after a finished impulse, the five waves were no wave 1. Bài 07: past point 4 while the fifth
 * wave runs. on: the first such close after the last point; null when neither can be said. */
export function startWatch(bars: CountBar[], picks: Pick[]): { point: 0 | 4; side: "above" | "below"; price: number; on: string | null } | null {
  const { shape, rising, broken, checks } = countChecks(bars, picks);
  const running = picks.length === 5 && broken === 0 && checks.some((c) => c.id === "fourth" && c.state === "ok");
  if (shape !== "impulse" && !running) return null;
  const point = running ? 4 : 0;
  const price = priceOf(bars.find((b) => b.t === picks[point].t)!, picks[point].side), end = bars.findIndex((b) => b.t === picks[picks.length - 1].t);
  const past = bars.find((b, i) => i > end && (rising ? Number(b.c) < price : Number(b.c) > price));
  return { point, side: rising ? "below" : "above", price, on: past ? String(past.t) : null };
}

/** The far line's price at candle i of the channel along 1-3 through point 2; `wide`: how far the line 1-3 lies from it. */
function channelOf(bars: CountBar[], picks: Pick[]) {
  if (picks.length !== 4) return null;
  const at = picks.map((p) => bars.findIndex((b) => b.t === p.t)), price = picks.map((p, i) => priceOf(bars[at[i]], p.side)), way = picks[0].side === "low" ? 1 : -1;
  if (way * (price[2] - price[0]) <= 0 || way * (price[3] - price[1]) <= 0) return null;
  const slope = (price[3] - price[1]) / (at[3] - at[1]), wide = price[1] + slope * (at[2] - at[1]) - price[2];
  return { at, way, wide, top: price[3], edge: (i: number) => price[2] + slope * (i - at[2]) };
}

export type ChannelLine = { price: number; on: string | null };
/** Bài 08, while point 3 is the last one picked: the middle and the far line at the newest candle, each with the first close past it since point 3.
 * newer: the first candle beyond point 3; the lesson then moves the channel there, so no close is read from it on. */
export function temporaryChannel(bars: CountBar[], picks: Pick[]): { rising: boolean; middle: ChannelLine; edge: ChannelLine; newer: string | null } | null {
  const c = channelOf(bars, picks);
  if (!c) return null;
  const rising = c.way > 0, beyond = bars.findIndex((b, i) => i > c.at[3] && c.way * (priceOf(b, rising ? "high" : "low") - c.top) > 0), end = beyond < 0 ? bars.length : beyond;
  const line = (part: number): ChannelLine => {
    const level = (i: number) => c.edge(i) + part * c.wide, past = bars.find((b, i) => i > c.at[3] && i < end && c.way * (Number(b.c) - level(i)) < 0);
    return { price: level(bars.length - 1), on: past ? String(past.t) : null };
  };
  return { rising, middle: line(0.5), edge: line(0), newer: beyond < 0 ? null : String(bars[beyond].t) };
}

const SHALLOW = 0.5, DEEPER = 0.618, EVEN = 1e-9;  // Bài 13: its examples call 0,382 to 0,5 shallow, its table 0,618 to 0,786 deep; EVEN: rounding of the prices
export const FOURTH = { deep: [0.618, 0.786], shallow: [0.236, 0.382] } as const;
export type FourthGuess = { rising: boolean; back: number; depth: keyof typeof FOURTH | null; zone: [number, number] | null; limit: number; clash: "none" | "part" | "all"; days: number; before: number; quick: boolean };
/** Bài 13, while point 3 is the last one picked: the depth the lesson reads for wave 4 in that of wave 2, turned over, with its two prices; none when wave 2 was
 * neither. limit: point 1, which wave 4 may not reach; clash: how much of the zone lies past it. quick: wave 2 took fewer sessions than wave 1. */
export function fourthGuess(bars: CountBar[], picks: Pick[]): FourthGuess | null {
  const channel = temporaryChannel(bars, picks);
  if (!channel || channel.newer) return null;
  const at = picks.map((p) => bars.findIndex((b) => b.t === p.t)), [start, limit, low, top] = picks.map((p, i) => priceOf(bars[at[i]], p.side)), way = channel.rising ? 1 : -1;
  const back = (limit - low) / (limit - start), depth = back <= SHALLOW + EVEN ? "deep" as const : back >= DEEPER - EVEN ? "shallow" as const : null;
  const zone = depth && FOURTH[depth].map((part) => top - part * (top - low)) as [number, number], past = zone?.filter((p) => way * (p - limit) <= 0).length ?? 0;
  return { rising: channel.rising, back, depth, zone, limit, clash: past === 0 ? "none" : past === 1 ? "part" : "all", days: at[2] - at[1], before: at[1] - at[0], quick: at[2] - at[1] < at[1] - at[0] };
}

/** Bài 11: the line 2-4 at candle i and `wide`, how far point 3 lies past it; only for a count that is, or while wave 5 runs still may be, an impulse. */
function finalOf(bars: CountBar[], picks: Pick[]) {
  if (!startWatch(bars, picks)) return null;
  const at = picks.map((p) => bars.findIndex((b) => b.t === p.t)), price = picks.map((p, i) => priceOf(bars[at[i]], p.side));
  const slope = (price[4] - price[2]) / (at[4] - at[2]), base = (i: number) => price[4] + slope * (i - at[4]);
  return { at, base, wide: price[3] - base(at[3]) };
}

export type FinalChannel = { rising: boolean; base: ChannelLine; middle: number; far: number; newer: string | null };
/** Bài 11, from point 4: the three lines at the newest candle and the first close past the line 2-4 since the last point. newer: the first candle beyond point 5,
 * which says wave 5 was not over, so no close is read from it on. */
export function finalChannel(bars: CountBar[], picks: Pick[]): FinalChannel | null {
  const c = finalOf(bars, picks), n = picks.length, last = bars.length - 1;
  if (!c) return null;
  const rising = picks[0].side === "low", way = rising ? 1 : -1, from = c.at[n - 1], five = picks[5];
  const beyond = five ? bars.findIndex((b, i) => i > from && way * (priceOf(b, five.side) - priceOf(bars[from], five.side)) > 0) : -1, end = beyond < 0 ? bars.length : beyond;
  const past = bars.find((b, i) => i > from && i < end && way * (Number(b.c) - c.base(i)) < 0);
  return { rising, base: { price: c.base(last), on: past ? String(past.t) : null }, middle: c.base(last) + c.wide / 2, far: c.base(last) + c.wide, newer: beyond < 0 ? null : String(bars[beyond].t) };
}

/** The line 1-3, the middle and the far line of the temporary channel, or from point 4 the line 2-4 and its two, up to the newest candle. */
export function channelLines(bars: CountBar[], picks: Pick[]): { t: string; p: number }[][] {
  const c = channelOf(bars, picks), last = bars.length - 1, f = finalOf(bars, picks);
  if (f) return ([[2, 0], [2, 0.5], [3, 1]] as const).map(([k, part]) => [f.at[k], last].map((i) => ({ t: String(bars[i].t), p: f.base(i) + part * f.wide })));
  return c ? ([[1, 1], [2, 0.5], [2, 0]] as const).map(([k, part]) => [c.at[k], last].map((i) => ({ t: String(bars[i].t), p: c.edge(i) + part * c.wide }))) : [];
}
