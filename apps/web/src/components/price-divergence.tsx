"use client";
import { ChartLine } from "./chart-line";
import type { T } from "./bar-channels";
import { NOT_FOR_INDEX } from "./chart-notes";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { ChartPick } from "../lib/chart-pick";
import { formatDecimal, longWhen, shortWhen } from "../lib/format";
import { OVERLAY, type Segment } from "./channel-overlay";
import { AlertButton, AlertNote, type Overlay, useLevelAlert } from "./swing-marks";

type Side = "high" | "low";
export type Source = "macd" | "rsi";
export type KindId = "macd-week" | "macd-day" | "rsi-week" | "rsi-day";
/** points: the two highs or lows (closes) with the bar and value of the line's peak beside each; confirm: the pivot between; passed: the first close
 * past it. t: the times of the kind's own chart, Mondays on the weekly one. */
export type Pair = { kind: Side; known: string; passed: string | null; passed_t: T | null; points: { t: T; on: string; price: number; value_t: T; value: number }[]; confirm: { t: T; on: string; price: string } };
export type Pairs = { symbol: string; interval: ChartPick["interval"]; index: boolean; reason: string | null; bar: string | null; last: T | null } & Record<Source, Record<Side, Pair | null>>;

const STORED: Record<Source, string> = { macd: "trend-macd-divergence", rsi: "trend-rsi-divergence" };
const SOURCES = ["macd", "rsi"] as const, NAME: Record<Source, string> = { macd: "MACD", rsi: "RSI" };
const PANE = { macd: 1, rsi: 2 } as const;
const num = (v: number | string, digits = 2) => formatDecimal(String(v), digits);
const readShown = (s: Source) => { try { return typeof window === "undefined" || window.localStorage.getItem(STORED[s]) !== "0"; } catch { return true; } };

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-phan-ky-macd-tuan-design.md); fixed records, not worked out on the page.
const PAIR_RECORD: Record<Side, string> = {
  high: "Đã đo 336 lần phân kỳ ở đỉnh: sau 60 phiên kém ngày thường khoảng 3,4 điểm % so với VN-Index, rõ; sau 20 phiên không rõ. Khi đã đóng cửa dưới Confirm (164 lần) thì kém khoảng 4,9 điểm %, rõ, nhưng từ giữa 2021 yếu hơn và không còn rõ. "
    + "41% số lần vẫn hơn VN-Index.",
  low: "Đã đo 152 lần phân kỳ ở đáy mà giá đóng cửa vượt Confirm: sau 20 phiên hơn ngày thường khoảng 4,6 điểm % so với VN-Index, rõ; sau 60 phiên không rõ. Chưa vượt Confirm thì chưa thấy khác ngày thường. 39% số lần đã vượt vẫn kém VN-Index.",
};
export const PAIR_LIMITS = "Đo trên các mã VN100 hiện nay từ 2016 nên có thể đẹp hơn thực tế; đã so khoảng 140 cặp số nên vài kết quả có thể do may rủi.";

const SAME = "không khác ngày thường rõ, cả ở đỉnh lẫn đáy, chưa phải lý do để mua hay bán";
// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-ma-co-phan-ky-design.md); fixed records, not worked out on the page.
type Kind<Id> = { id: Id; name: string; weekly: boolean; short: string; record: string[] };
export const KINDS: Kind<KindId>[] = [
  { id: "macd-week", name: "MACD tuần", weekly: true, short: "ở đỉnh thì kém hơn thường sau 60 phiên; ở đáy chỉ tốt hơn thường khi đã đóng cửa vượt Confirm", record: [PAIR_RECORD.high, PAIR_RECORD.low] },
  { id: "macd-day", name: "MACD ngày", weekly: false, short: `phân kỳ MACD ngày ${SAME}`,
    record: ["Đã đo 373 lần phân kỳ MACD ngày ở đỉnh và 317 lần ở đáy: giá sau 20 và 60 phiên không khác ngày thường rõ. Khi đã đóng cửa qua Confirm (209 lần ở đỉnh, 193 lần ở đáy) cũng không rõ."] },
  { id: "rsi-week", name: "RSI tuần", weekly: true, short: `phân kỳ RSI tuần ${SAME}`,
    record: ["Đã đo 277 lần phân kỳ RSI tuần ở đỉnh và 103 lần ở đáy: giá sau 20 và 60 phiên không khác ngày thường rõ. Khi đã đóng cửa qua Confirm (151 lần ở đỉnh, 70 lần ở đáy) cũng không rõ."] },
  { id: "rsi-day", name: "RSI ngày", weekly: false, short: `phân kỳ RSI ngày ${SAME}`,
    record: ["Đã đo 372 lần phân kỳ RSI ngày ở đỉnh và 203 lần ở đáy: giá sau 20 và 60 phiên không khác ngày thường rõ. Khi đã đóng cửa qua Confirm (181 lần ở đỉnh, 133 lần ở đáy) cũng không rõ. "
      + "Riêng từ giữa 2021, ở đáy hơn khoảng 3 điểm % sau 60 phiên; nhưng cả giai đoạn thì không rõ, và đó là 1 trong 24 phép so của giai đoạn này nên có thể do may rủi."] },
];
// Measured 30/12/2026 the same way (first spec, "Vào sớm"): from the day the divergence is known, which close comes first, one past the later high or low or one past
// Confirm; the share of the former among those settled within 120 sessions.
type HourId = `${Source}-hour`;
export type Measured = KindId | HourId;
const EARLY: Record<Measured, Record<Side, [string, number]>> = {
  "macd-week": { high: ["45%", 318], low: ["43%", 297] }, "macd-day": { high: ["43%", 375], low: ["45%", 380] },
  "rsi-week": { high: ["43%", 266], low: ["38%", 143] }, "rsi-day": { high: ["51%", 368], low: ["43%", 254] },
  "macd-hour": { high: ["33%", 86], low: ["51%", 187] }, "rsi-hour": { high: ["32%", 73], low: ["48%", 155] },  // within 120 hourly candles, see HOUR_RECORD
};
// Measured 30/12/2026 on the hourly candles of today's VN100, 29/06 to 30/12/2026 (spec 2026-10-31-bang-gia-bieu-do-design.md); fixed records.
const HOUR_SPAN = "trên nến giờ của 100 mã VN100 từ 29/06/2026 đến 30/12/2026: giá sau 20 và 60 nến giờ, so với VN-Index, không khác lúc bình thường rõ. Khi đã đóng cửa qua Confirm";
const HOUR_LIMITS = "Mới có 6 tháng, chỉ khoảng 10 đợt 60 nến giờ tách nhau, nên chỉ thấy được khác biệt lớn; chưa thấy không có nghĩa là không có.";
const HOUR_RECORD: Record<Source, string> = {
  macd: `Đã đo 89 lần phân kỳ MACD 1 giờ ở đỉnh và 203 lần ở đáy ${HOUR_SPAN} (71 lần ở đỉnh, 110 lần ở đáy) cũng không rõ. ${HOUR_LIMITS}`,
  rsi: `Đã đo 77 lần phân kỳ RSI 1 giờ ở đỉnh và 173 lần ở đáy ${HOUR_SPAN} (57 lần ở đỉnh, 97 lần ở đáy) cũng không rõ. ${HOUR_LIMITS}`,
};
const HOUR_SHORT = "1 giờ không khác lúc bình thường rõ, cả ở đỉnh lẫn đáy; mới đo được 6 tháng";
export const HOUR_TURNS = "Đỉnh, đáy tính trên giá đóng cửa nến giờ và chỉ biết khi giá đã đảo chiều 3,5%, để số đỉnh, đáy trên mỗi 100 nến gần bằng khung Ngày";
/** The two lines on hourly candles; apart from KINDS, whose records span years. */
export const HOUR_KINDS: Kind<HourId>[] = SOURCES.map((s) => ({ id: `${s}-hour`, name: `${NAME[s]} 1 giờ`, weekly: false, short: `phân kỳ ${NAME[s]} ${HOUR_SHORT}`, record: [HOUR_RECORD[s]] }));
const nameOf = (id: Measured) => [...KINDS, ...HOUR_KINDS].find((k) => k.id === id)!.name;
/** Why the lesson waits for Confirm (Elliott, Bài 17): how often a new high or low came before it. */
export function earlyText(ids: Measured[], side: Side): string {
  const of = ids.map((id) => `${EARLY[id][side][0]} trong ${EARLY[id][side][1]} lần phân kỳ ${nameOf(id)}`).join(", ");
  return side === "low" ? `Vào sớm dễ bị quét lỗ: ${of} ở đáy có đáy mới trước khi đóng cửa trên Confirm.` : `Phân kỳ ở đỉnh chưa có nghĩa là đã hết tăng: ${of} ở đỉnh có đỉnh mới trước khi đóng cửa dưới Confirm.`;
}
const kindOf = (source: Source, interval: ChartPick["interval"]) => KINDS.find((k) => k.id === `${source}-${interval === "1W" ? "week" : "day"}`)!;

/** What was measured of one weekly MACD pair, in a few words. */
export function pairShort(d: Pair): string {
  if (d.kind === "high") return `kém hơn thường ${d.passed ? "khi đã đóng cửa dưới Confirm, nhưng từ giữa 2021 không còn rõ" : "sau 60 phiên"}`;
  return d.passed ? "tốt hơn thường sau 20 phiên" : "chưa vượt Confirm thì không khác thường";
}

/** For one pair: the two prices joined, the line's two peaks joined on its own pane, the Confirm level to the bar it was passed or the last bar. */
export function pairOverlay(d: Pair, source: Source, last: T): Overlay {
  const line = (key: string, color: string, points: Segment["points"], style: 0 | 2 = 0, pane?: 1 | 2): Segment[] =>
    (points[0].t < points[1].t ? [{ key: `div-${d.kind}-${key}`, color, width: 2, style, points, pane }] : []);  // one bar is no line
  const [a, z] = d.points, price = Number(d.confirm.price);
  return { markers: [], segments: [...line("price", "var(--brand)", [{ t: a.t, p: a.price }, { t: z.t, p: z.price }]),
    ...line(source, OVERLAY.broken, [{ t: a.value_t, p: a.value }, { t: z.value_t, p: z.value }], 0, PANE[source]),
    ...line("confirm", OVERLAY.broken, [{ t: d.confirm.t, p: price }, { t: d.passed_t ?? last, p: price }], 2)] };
}

const foundIn = (data: Pairs, source: Source) => [data[source].high, data[source].low].filter((p) => p !== null);

/** Every pair shown; MACD and RSI part from the same highs or lows, whose price and Confirm lines are drawn once. */
export function pairsOverlay(data: Pairs | null, on: Record<Source, boolean>): Overlay | null {
  if (!data?.last) return null;
  const all = SOURCES.filter((s) => on[s]).flatMap((s) => foundIn(data, s).flatMap((d) => pairOverlay(d, s, data.last!).segments));
  return all.length ? { markers: [], segments: [...new Map(all.map((s) => [s.key, s])).values()] } : null;
}

type Told = { side: Side; pair: Pair; of: [Source, Pair][] };
/** The pairs drawn, by highs and lows: MACD and RSI part from the same two, so each side has one price story and one Confirm level. */
function toldOf(data: Pairs, on: Record<Source, boolean>): Told[] {
  return (["high", "low"] as const).flatMap((side) => {
    const of = SOURCES.flatMap((s): [Source, Pair][] => (on[s] && data[s][side] ? [[s, data[s][side]!]] : []));
    return of.length > 0 ? [{ side, pair: of[0][1], of }] : [];
  });
}
const SIDE: Record<Side, string> = { high: "đỉnh", low: "đáy" };

function toldText({ side, pair, of }: Told, interval: Pairs["interval"]): string {
  const [a, z] = pair.points, high = side === "high", at = SIDE[side];
  const lines = of.map(([s, d]) => `${interval === "1H" ? `${NAME[s]} 1 giờ` : kindOf(s, interval).name} lại ${high ? "thấp hơn" : "cao hơn"} (${d.points.map((p) => num(p.value, s === "rsi" ? 1 : 2)).join(" rồi ")})`).join(", ");
  return `Phân kỳ ở ${at}: ${at} giá ${longWhen(z.on)} (${num(z.price)}) ${z.price === a.price ? "bằng" : high ? "cao hơn" : "thấp hơn"} ${at} ${longWhen(a.on)} (${num(a.price)}) mà ${lines}.`;
}
const toldSummary = ({ side, pair, of }: Told) => `${of.map(([s]) => NAME[s]).join(" và ")}, ở ${SIDE[side]} · Confirm ${num(pair.confirm.price)}, ${pair.passed ? `đã qua ${longWhen(pair.passed)}` : "chưa qua"}`;

/** Weekly MACD is the one kind measured apart from an ordinary day; the others are told together. */
function toldShort(told: Told[], interval: Pairs["interval"]): string {
  if (interval === "1H") return `phân kỳ ${SOURCES.filter((s) => told.some((t) => t.of.some(([o]) => o === s))).map((s) => NAME[s]).join(", ")} ${HOUR_SHORT}`;
  const clear = interval === "1W" ? told.flatMap((t) => (t.of[0][0] === "macd" ? [`MACD tuần ở ${SIDE[t.side]}: ${pairShort(t.pair)}`] : [])) : [];
  const rest = SOURCES.filter((s) => !(s === "macd" && interval === "1W") && told.some((t) => t.of.some(([o]) => o === s)));
  return [...clear, ...(rest.length > 0 ? [`phân kỳ ${rest.map((s) => NAME[s]).join(", ")} ${interval === "1W" ? "tuần" : "ngày"} ${SAME}`] : [])].join("; ");
}
const barOf = (d: Pair) => (d.known.length > 10 ? "nến" : "phiên");
export const confirmText = (d: Pair) => `Mốc Confirm ${num(d.confirm.price)}, ${d.kind === "high" ? "đáy" : "đỉnh"} ${longWhen(d.confirm.on)} nằm giữa: ${d.passed
  ? `đã có ${barOf(d)} đóng cửa ${d.kind === "high" ? "dưới" : "trên"} mốc này, lần đầu ${longWhen(d.passed)}.` : `chưa có ${barOf(d)} nào đóng cửa ${d.kind === "high" ? "dưới" : "trên"} mốc này.`}`;

/** The divergences of the ticker on its hourly, daily or weekly chart; newest: read again when it changes; the two switches are remembered on this browser. */
export function usePairs(symbol: string, interval: Pairs["interval"] | null, newest?: T) {
  const [on, setOn] = useState<Record<Source, boolean>>(() => ({ macd: readShown("macd"), rsi: readShown("rsi") }));
  const [got, setGot] = useState<{ key: string; data: Pairs | null } | null>(null);
  const key = interval && `${symbol}/${interval}`;
  useEffect(() => {
    if (!interval) return;
    let alive = true;
    const mine = `${symbol}/${interval}`;
    api<Pairs>(`trend/divergence/${encodeURIComponent(symbol)}/${interval}`).then((data) => { if (alive) setGot({ key: mine, data }); }, () => { if (alive) setGot({ key: mine, data: null }); });
    return () => { alive = false; };
  }, [symbol, interval, newest]);
  const choose = (source: Source, v: boolean) => { setOn((old) => ({ ...old, [source]: v })); try { window.localStorage.setItem(STORED[source], v ? "1" : "0"); } catch { /* not kept */ } };
  const mine = key !== null && got?.key === key ? got : null;
  return { on, choose, data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** Phân kỳ và giá Confirm under the chart (DHE cao cấp, Bài 01 and 02, 28/12/2026), MACD and RSI in one line. Not a buy or sell signal. */
export function DivergenceLine({ pairs, interval, onAlert }: { pairs: ReturnType<typeof usePairs>; interval: Pairs["interval"]; onAlert: () => void }) {
  const { on, data, failed } = pairs, alert = useLevelAlert(`${data?.symbol}-${data?.interval}-${data?.bar}`, onAlert);
  const shown = SOURCES.filter((s) => on[s]), told = data ? toldOf(data, on) : [];
  if (shown.length === 0) return null;
  return (
    <ChartLine name={`Phân kỳ ${interval === "1W" ? "tuần" : interval === "1H" ? "1 giờ" : "ngày"}`} label="Phân kỳ" waiting={!data && !failed} trouble={failed ? "Chưa tính được phân kỳ." : data?.reason && `${data.reason}.`}
      summary={told.length > 0 ? told.map(toldSummary).join("; ") : `không có ở ${shown.map((s) => NAME[s]).join(" và ")}`} short={told.length === 0 ? null : data!.index ? NOT_FOR_INDEX : toldShort(told, interval)}>
      {told.length === 0 && <p>Hai đỉnh và hai đáy gần nhất không có phân kỳ, hoặc giá đã đi qua đỉnh, đáy sau.</p>}
      {told.map((t) => <div key={t.side}>
        <p>{toldText(t, interval)}</p>
        <p>{confirmText(t.pair)}{" "}
          {!t.pair.passed && <AlertButton alert={alert} symbol={data!.symbol} side={t.side === "high" ? "below" : "above"} price={t.pair.confirm.price} />}</p>
        {!t.pair.passed && !data!.index && <p>{earlyText(t.of.map(([s]) => (interval === "1H" ? `${s}-hour` as const : kindOf(s, interval).id)), t.side)}</p>}
      </div>)}
      <AlertNote alert={alert} />
    </ChartLine>
  );
}

export function pairNotes({ data, on }: Pick<ReturnType<typeof usePairs>, "data" | "on">, source: Source) {
  const found = on[source] && data ? foundIn(data, source) : [];
  if (!data || found.length === 0) return null;
  if (data.interval === "1H") return <p>{data.index ? "Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số." : HOUR_RECORD[source]} {HOUR_TURNS}; {source === "rsi" ? "RSI phải lệch hơn 2 điểm" : "MACD lệch bao nhiêu cũng tính"};
    theo dõi trong 120 nến, tính đến nến {shortWhen(data.bar!)}. Cảnh báo báo ngay khi giá chạm, còn Confirm tính theo giá đóng cửa. Không phải tín hiệu mua bán.</p>;
  const { id, record, weekly } = kindOf(source, data.interval), told = id === "macd-week" ? found.map((d) => PAIR_RECORD[d.kind]) : record;
  return <>
    {!data.index && told.map((r) => <p key={r}>{r}</p>)}
    <p>{data.index ? "Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số." : PAIR_LIMITS} Đỉnh, đáy tính trên giá đóng cửa ngày và chỉ biết khi giá đã đảo chiều 10%; {source === "rsi" ? "RSI phải lệch hơn 2 điểm" : "MACD lệch bao nhiêu cũng tính"}{weekly && ", chỉ tính tuần đã xong"};
      theo dõi trong 120 phiên. Cảnh báo báo ngay khi giá chạm trong phiên, còn Confirm tính theo giá đóng cửa. Không phải tín hiệu mua bán.</p>
  </>;
}
