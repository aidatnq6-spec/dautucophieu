"use client";
import { NOT_FOR_INDEX, Short } from "./chart-notes";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { ChartPick } from "../lib/chart-pick";
import { formatDecimal } from "../lib/format";
import { OVERLAY, type Segment } from "./channel-overlay";
import { AlertButton, AlertNote, type Overlay, useLevelAlert } from "./swing-marks";

type Side = "high" | "low";
export type Source = "macd" | "rsi";
export type KindId = "macd-week" | "macd-day" | "rsi-week" | "rsi-day";
/** points: the two highs or lows (closes) with the bar and value of the line's peak beside each; confirm: the pivot between; passed: the first close
 * past it. t: the times of the kind's own chart, Mondays on the weekly one. */
export type Pair = { kind: Side; known: string; passed: string | null; passed_t: string | null; points: { t: string; on: string; price: number; value_t: string; value: number }[]; confirm: { t: string; on: string; price: string } };
export type Pairs = { symbol: string; interval: ChartPick["interval"]; index: boolean; reason: string | null; bar: string | null; last: string | null } & Record<Source, Record<Side, Pair | null>>;

const STORED: Record<Source, string> = { macd: "trend-macd-divergence", rsi: "trend-rsi-divergence" };
const PANE = { macd: 1, rsi: 2 } as const;
const dmy = (iso: string) => iso.split("-").reverse().join("/");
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
export const KINDS: { id: KindId; name: string; weekly: boolean; short: string; record: string[] }[] = [
  { id: "macd-week", name: "MACD tuần", weekly: true, short: "ở đỉnh thì kém hơn thường sau 60 phiên; ở đáy chỉ tốt hơn thường khi đã đóng cửa vượt Confirm", record: [PAIR_RECORD.high, PAIR_RECORD.low] },
  { id: "macd-day", name: "MACD ngày", weekly: false, short: `phân kỳ MACD ngày ${SAME}`,
    record: ["Đã đo 373 lần phân kỳ MACD ngày ở đỉnh và 317 lần ở đáy: giá sau 20 và 60 phiên không khác ngày thường rõ. Khi đã đóng cửa qua Confirm (209 lần ở đỉnh, 193 lần ở đáy) cũng không rõ."] },
  { id: "rsi-week", name: "RSI tuần", weekly: true, short: `phân kỳ RSI tuần ${SAME}`,
    record: ["Đã đo 277 lần phân kỳ RSI tuần ở đỉnh và 103 lần ở đáy: giá sau 20 và 60 phiên không khác ngày thường rõ. Khi đã đóng cửa qua Confirm (151 lần ở đỉnh, 70 lần ở đáy) cũng không rõ."] },
  { id: "rsi-day", name: "RSI ngày", weekly: false, short: `phân kỳ RSI ngày ${SAME}`,
    record: ["Đã đo 372 lần phân kỳ RSI ngày ở đỉnh và 203 lần ở đáy: giá sau 20 và 60 phiên không khác ngày thường rõ. Khi đã đóng cửa qua Confirm (181 lần ở đỉnh, 133 lần ở đáy) cũng không rõ. "
      + "Riêng từ giữa 2021, ở đáy hơn khoảng 3 điểm % sau 60 phiên; nhưng cả giai đoạn thì không rõ, và đó là 1 trong 24 phép so của giai đoạn này nên có thể do may rủi."] },
];
const kindOf = (source: Source, interval: Pairs["interval"]) => KINDS.find((k) => k.id === `${source}-${interval === "1W" ? "week" : "day"}`)!;

/** What was measured of one pair, in a few words. */
export function pairShort(d: Pair, id: KindId): string {
  if (id !== "macd-week") return KINDS.find((k) => k.id === id)!.short;
  if (d.kind === "high") return `kém hơn thường ${d.passed ? "khi đã đóng cửa dưới Confirm, nhưng từ giữa 2021 không còn rõ" : "sau 60 phiên"}`;
  return d.passed ? "tốt hơn thường sau 20 phiên" : "chưa vượt Confirm thì không khác thường";
}

/** For one pair: the two prices joined, the line's two peaks joined on its own pane, the Confirm level to the bar it was passed or the last bar. */
export function pairOverlay(d: Pair, source: Source, last: string): Overlay {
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
  const all = (["macd", "rsi"] as const).filter((s) => on[s]).flatMap((s) => foundIn(data, s).flatMap((d) => pairOverlay(d, s, data.last!).segments));
  return all.length ? { markers: [], segments: [...new Map(all.map((s) => [s.key, s])).values()] } : null;
}

export function pairText(d: Pair, source: Source, interval: Pairs["interval"]): string {
  const [a, z] = d.points, high = d.kind === "high", value = (v: number) => num(v, source === "rsi" ? 1 : 2), side = high ? "đỉnh" : "đáy";
  return `Phân kỳ ở ${side}: ${side} giá ngày ${dmy(z.on)} (${num(z.price)}) ${z.price === a.price ? "bằng" : high ? "cao hơn" : "thấp hơn"} ${side} ngày ${dmy(a.on)} (${num(a.price)}) mà ${kindOf(source, interval).name} lại ${high ? "thấp hơn" : "cao hơn"} (${value(a.value)} rồi ${value(z.value)}).`;
}
export const confirmText = (d: Pair) => `Mốc Confirm ${num(d.confirm.price)}, ${d.kind === "high" ? "đáy" : "đỉnh"} ngày ${dmy(d.confirm.on)} nằm giữa: ${d.passed
  ? `đã có phiên đóng cửa ${d.kind === "high" ? "dưới" : "trên"} mốc này, lần đầu ngày ${dmy(d.passed)}.` : `chưa có phiên nào đóng cửa ${d.kind === "high" ? "dưới" : "trên"} mốc này.`}`;

/** The divergences of the ticker on its daily or weekly chart; the two switches are remembered on this browser. */
export function usePairs(symbol: string, interval: Pairs["interval"] | null) {
  const [on, setOn] = useState<Record<Source, boolean>>(() => ({ macd: readShown("macd"), rsi: readShown("rsi") }));
  const [got, setGot] = useState<{ key: string; data: Pairs | null } | null>(null);
  const key = interval && `${symbol}/${interval}`;
  useEffect(() => {
    if (!interval) return;
    let alive = true;
    const mine = `${symbol}/${interval}`;
    api<Pairs>(`trend/divergence/${encodeURIComponent(symbol)}/${interval}`).then((data) => { if (alive) setGot({ key: mine, data }); }, () => { if (alive) setGot({ key: mine, data: null }); });
    return () => { alive = false; };
  }, [symbol, interval]);
  const choose = (source: Source, v: boolean) => { setOn((old) => ({ ...old, [source]: v })); try { window.localStorage.setItem(STORED[source], v ? "1" : "0"); } catch { /* not kept */ } };
  const mine = key !== null && got?.key === key ? got : null;
  return { on, choose, data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** Phân kỳ và giá Confirm beside the chart, MACD or RSI (DHE cao cấp, Bài 01 and 02, 28/12/2026). Not a buy or sell signal. */
export function PriceDivergence({ pairs, source, interval, onAlert }: { pairs: ReturnType<typeof usePairs>; source: Source; interval: Pairs["interval"]; onAlert: () => void }) {
  const { choose, data, failed } = pairs, on = pairs.on[source], alert = useLevelAlert(`${data?.symbol}-${data?.interval}-${data?.bar}`, onAlert);
  const found = data ? foundIn(data, source) : [], { id, name } = kindOf(source, interval);
  return (
    <div className="tb-channels" role="group" aria-label={`Phân kỳ ${name}`}>
      <span className="caption">Phân kỳ {name}</span>
      {!data && !failed && <span className="caption fx-loading" role="status">Đang tính…</span>}
      {failed && <span className="caption">Chưa tính được phân kỳ {name}.</span>}
      {data?.reason && <span className="caption">{data.reason}.</span>}
      {data && !data.reason && found.length === 0 && <span className="caption">Hai đỉnh và hai đáy gần nhất không có phân kỳ, hoặc giá đã đi qua đỉnh, đáy sau.</span>}
      {found.length > 0 && ([[true, "Hiện"], [false, "Ẩn"]] as const).map(([v, label]) => <button key={label} type="button" className={`btn ${on === v ? "primary" : ""}`} aria-pressed={on === v} onClick={() => choose(source, v)}>{label}</button>)}
      {data && on && found.length > 0 && <div>
        {found.map((d) => <div key={d.kind}>
          <p>{pairText(d, source, interval)}</p>
          <p>{confirmText(d)}{" "}
            {!d.passed && <AlertButton alert={alert} symbol={data.symbol} side={d.kind === "high" ? "below" : "above"} price={d.confirm.price} />}</p>
          {!data.index && id === "macd-week" && <Short text={pairShort(d, id)} />}
        </div>)}
        {(data.index || id !== "macd-week") && <Short text={data.index ? NOT_FOR_INDEX : pairShort(found[0], id)} />}
        <AlertNote alert={alert} />
      </div>}
    </div>
  );
}

export function pairNotes({ data, on }: Pick<ReturnType<typeof usePairs>, "data" | "on">, source: Source) {
  const found = on[source] && data ? foundIn(data, source) : [];
  if (!data || found.length === 0) return null;
  const { id, record, weekly } = kindOf(source, data.interval), told = id === "macd-week" ? found.map((d) => PAIR_RECORD[d.kind]) : record;
  return <>
    {!data.index && told.map((r) => <p key={r}>{r}</p>)}
    <p>{data.index ? "Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số." : PAIR_LIMITS} Đỉnh, đáy tính trên giá đóng cửa ngày và chỉ biết khi giá đã đảo chiều 10%; {source === "rsi" ? "RSI phải lệch hơn 2 điểm" : "MACD lệch bao nhiêu cũng tính"}{weekly && ", chỉ tính tuần đã xong"};
      theo dõi trong 120 phiên. Cảnh báo báo ngay khi giá chạm trong phiên, còn Confirm tính theo giá đóng cửa. Không phải tín hiệu mua bán.</p>
  </>;
}
