import { formatDecimal } from "./format";

/** Kiểm tra cách đếm của bạn (spec 2026-12-28-song-elliott-design.md, bước 3): the owner picks the points 0 to 5 on the daily chart, this checks the
 * lesson's arithmetic. It never picks a point by itself and never says which wave comes next. */
export type CountBar = { t: string | number; o?: string; h?: string; l?: string; c: string; v?: number };
export type Side = "high" | "low";
/** Only the candle and its side are kept; the price is read from the chart, whose prices are adjusted again after a dividend. */
export type Pick = { t: string; side: Side };
export type Check = { id: string; kind: "rule" | "back" | "volume" | "note"; state: "ok" | "bad" | "off" | "wait" | "info"; text: string };
export type Count = { rising: boolean; broken: number; checks: Check[] };

export const POINTS = 6;
const REACH = 2;  // candles each side of the press among which the furthest is taken: a finger does not hit one candle

const dmy = (t: string) => t.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(v.toFixed(2), 2);
const share = (v: number) => `${formatDecimal((v * 100).toFixed(2), 0)}%`;
export const priceOf = (bar: CountBar, side: Side) => Number((side === "high" ? bar.h : bar.l) ?? bar.c);
const other = (side: Side): Side => (side === "high" ? "low" : "high");

/** The next point from a press: highs and lows in turn, the first on the side of its candle nearer to the press (`low` settles it when given). */
export function addPick(bars: CountBar[], picks: Pick[], at: { t: string | number; p: number }, low?: boolean): { picks: Pick[] } | { why: string } {
  const n = picks.length, last = picks.at(-1), pressed = bars.findIndex((b) => b.t === at.t);
  if (n >= POINTS) return { why: `Đã đủ ${POINTS} điểm.` };
  if (pressed < 0) return { why: "Chưa bấm trúng nến nào." };
  const after = last ? bars.findIndex((b) => b.t === last.t) : -1;
  if (pressed <= after) return { why: `Điểm ${n} phải nằm sau điểm ${n - 1} (${dmy(last!.t)}).` };
  const near = (s: Side) => Math.abs(priceOf(bars[pressed], s) - at.p);
  const side: Side = last ? other(last.side) : low ?? near("low") <= near("high") ? "low" : "high";
  const way = side === "high" ? 1 : -1;
  let best = pressed;
  for (let i = Math.max(after + 1, pressed - REACH); i <= Math.min(bars.length - 1, pressed + REACH); i++) {
    if (way * (priceOf(bars[i], side) - priceOf(bars[best], side)) > 0) best = i;
  }
  if (last && way * (priceOf(bars[best], side) - priceOf(bars[after], last.side)) <= 0) return { why: `Điểm ${n} phải ${way > 0 ? "cao" : "thấp"} hơn điểm ${n - 1}.` };
  return { picks: [...picks, { t: String(bars[best].t), side }] };
}

export function readPicks(raw: string | null, bars: CountBar[]): Pick[] {
  try {
    const kept: unknown = JSON.parse(raw ?? "[]");
    const days = new Set(bars.map((b) => b.t));
    const good = Array.isArray(kept) && kept.length <= POINTS && kept.every((p, i) => days.has(p?.t) && (p.side === "high" || p.side === "low")
      && (i === 0 || (p.side !== kept[i - 1].side && p.t > kept[i - 1].t)));
    return good ? kept as Pick[] : [];
  } catch { return []; }
}

/** The three classical rules, the share waves 2 and 4 give back, the volume of each wave against the lesson's table. */
export function countChecks(bars: CountBar[], picks: Pick[]): Count {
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
  if (n < 5) add("rule", "fourth", "wait", "Sóng 4 không được vào vùng giá sóng 1: cần điểm 4.");
  else if (way * (price[4] - price[1]) <= 0) add("rule", "fourth", "bad", `Sóng 4 về ${num(price[4])}, chạm vùng giá sóng 1 (${num(price[1])}). Bài chỉ cho phép khi cả cụm là sóng chéo.`);
  else add("rule", "fourth", "ok", `Sóng 4 về ${num(price[4])}, chưa vào vùng giá sóng 1 (${num(price[1])}).`);

  if (n >= 3 && way * (price[2] - price[0]) > 0) {
    const back = len(2) / len(1);
    add("back", "back2", "info", `Bài nêu sóng 2 thường lùi 70% đến 90%: ${back >= 0.7 && back <= 0.9 ? "nằm trong khoảng này" : `${share(back)} là ngoài khoảng này`}.`);
  }
  if (n >= 5) add("back", "back4", "info", `Sóng 4 lùi lại ${share(len(4) / len(3))} sóng 3; bài không nêu mức cho sóng 4.`);
  if (n >= 6 && way * (price[5] - price[3]) <= 0) add("back", "cut5", "info", "Sóng 5 không qua đỉnh sóng 3: bài gọi là sóng 5 bị cụt, vẫn được phép.".replace("đỉnh", rising ? "đỉnh" : "đáy"));

  if (rising && n >= 3) {
    const volume = picks.slice(1).map((_, i) => { const part = bars.slice(at[i] + 1, at[i + 1] + 1).map((b) => b.v); return part.length > 0 && part.every((v) => typeof v === "number" && v > 0) ? (part as number[]).reduce((a, v) => a + v, 0) / part.length : null; });
    if (volume.some((v) => v === null)) add("volume", "volume", "info", "Nến của mã này không đủ khối lượng để so.");
    else for (const [a, more, b] of [[2, false, 1], [3, true, 2], [4, false, 3], [5, false, 3]] as const) {
      if (n <= a) continue;
      const ratio = volume[a - 1]! / volume[b - 1]!, ok = more ? ratio > 1 : ratio < 1;
      add("volume", `volume${a}`, ok ? "ok" : "off", `Khối lượng trung bình một phiên của sóng ${a} bằng ${share(ratio)} sóng ${b}; bài: ${more ? "cao hơn" : "thấp hơn"}.`);
    }
  }
  picks.forEach((p, i) => {
    const sign = p.side === "high" ? 1 : -1, from = at[i - 1] ?? at[i], to = at[i + 1] ?? at[i];
    let far = at[i];
    for (let j = from + 1; j < to; j++) if (sign * (priceOf(bars[j], p.side) - priceOf(bars[far], p.side)) > 0) far = j;
    if (far !== at[i]) add("note", `past${i}`, "info", `Nến ngày ${dmy(String(bars[far].t))} ${sign > 0 ? "cao" : "thấp"} hơn điểm ${i} (${num(priceOf(bars[far], p.side))}); xem lại điểm này.`);
  });
  return { rising, broken: checks.filter((c) => c.state === "bad").length, checks };
}
