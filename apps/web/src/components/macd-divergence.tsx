"use client";
import { NOT_FOR_INDEX, Short } from "./chart-notes";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { formatDecimal } from "../lib/format";
import { OVERLAY, type Segment } from "./channel-overlay";
import { AlertButton, AlertNote, type Overlay, useLevelAlert } from "./swing-marks";

type Kind = "high" | "low";
/** points: the two highs or lows (closes) with the week and value of the MACD peak beside each; confirm: the pivot between; passed: the first close past it. t: Mondays. */
export type WeekPair = { kind: Kind; known: string; passed: string | null; passed_t: string | null; points: { t: string; on: string; price: number; value_t: string; value: number }[]; confirm: { t: string; on: string; price: string } };
export type MacdPairs = { symbol: string; index: boolean; reason: string | null; bar: string | null; week: string | null; high: WeekPair | null; low: WeekPair | null };

const KEY = "trend-macd-divergence";
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number | string) => formatDecimal(String(v), 2);
const readShown = () => { try { return typeof window === "undefined" || window.localStorage.getItem(KEY) !== "0"; } catch { return true; } };

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-phan-ky-macd-tuan-design.md); fixed records, not worked out on the page.
export const PAIR_RECORD: Record<Kind, string> = {
  high: "Đã đo 336 lần phân kỳ ở đỉnh: sau 60 phiên kém ngày thường khoảng 3,4 điểm % so với VN-Index, rõ; sau 20 phiên không rõ. Khi đã đóng cửa dưới Confirm (164 lần) thì kém khoảng 4,9 điểm %, rõ, nhưng từ giữa 2021 yếu hơn và không còn rõ. "
    + "41% số lần vẫn hơn VN-Index.",
  low: "Đã đo 152 lần phân kỳ ở đáy mà giá đóng cửa vượt Confirm: sau 20 phiên hơn ngày thường khoảng 4,6 điểm % so với VN-Index, rõ; sau 60 phiên không rõ. Chưa vượt Confirm thì chưa thấy khác ngày thường. 39% số lần đã vượt vẫn kém VN-Index.",
};
export const pairShort = (d: WeekPair) => (d.kind === "high" ? `kém hơn thường ${d.passed ? "khi đã đóng cửa dưới Confirm, nhưng từ giữa 2021 không còn rõ" : "sau 60 phiên"}`
  : d.passed ? "tốt hơn thường sau 20 phiên" : "chưa vượt Confirm thì không khác thường");
export const PAIR_LIMITS = "Đo trên các mã VN100 hiện nay từ 2016 nên có thể đẹp hơn thực tế; đã so khoảng 140 cặp số nên vài kết quả có thể do may rủi.";

/** For one pair: the two prices joined, the two MACD peaks joined on the MACD pane, the Confirm level to the week it was passed or the last week. */
export function macdPairOverlay(d: WeekPair, week: string): Overlay {
  const line = (key: string, color: string, points: Segment["points"], style: 0 | 2 = 0, pane?: 1): Segment[] =>
    (points[0].t < points[1].t ? [{ key: `div-macd-${d.kind}-${key}`, color, width: 2, style, points, pane }] : []);  // one week is no line
  const [a, z] = d.points, price = Number(d.confirm.price);
  return { markers: [], segments: [...line("price", "var(--brand)", [{ t: a.t, p: a.price }, { t: z.t, p: z.price }]),
    ...line("macd", OVERLAY.broken, [{ t: a.value_t, p: a.value }, { t: z.value_t, p: z.value }], 0, 1),
    ...line("confirm", OVERLAY.broken, [{ t: d.confirm.t, p: price }, { t: d.passed_t ?? week, p: price }], 2)] };
}

export function pairText(d: WeekPair): string {
  const [a, z] = d.points, high = d.kind === "high";
  return `${high ? "Phân kỳ ở đỉnh" : "Phân kỳ ở đáy"}: ${high ? "đỉnh" : "đáy"} giá ngày ${dmy(z.on)} (${num(z.price)}) ${z.price === a.price ? "bằng" : high ? "cao hơn" : "thấp hơn"} ${high ? "đỉnh" : "đáy"} ngày ${dmy(a.on)} (${num(a.price)}) mà MACD tuần lại ${high ? "thấp hơn" : "cao hơn"} (${num(a.value)} rồi ${num(z.value)}).`;
}
export const confirmText = (d: WeekPair) => `Mốc Confirm ${num(d.confirm.price)}, ${d.kind === "high" ? "đáy" : "đỉnh"} ngày ${dmy(d.confirm.on)} nằm giữa: ${d.passed
  ? `đã có phiên đóng cửa ${d.kind === "high" ? "dưới" : "trên"} mốc này, lần đầu ngày ${dmy(d.passed)}.` : `chưa có phiên nào đóng cửa ${d.kind === "high" ? "dưới" : "trên"} mốc này.`}`;

/** The weekly MACD divergences of the ticker, read only on its weekly chart; the switch is remembered on this browser. */
export function useMacdPairs(symbol: string, weekly: boolean) {
  const [on, setOn] = useState(readShown);
  const [got, setGot] = useState<{ symbol: string; data: MacdPairs | null } | null>(null);
  useEffect(() => {
    if (!weekly) return;
    let alive = true;
    api<MacdPairs>(`trend/macd-divergence/${encodeURIComponent(symbol)}`).then((data) => { if (alive) setGot({ symbol, data }); }, () => { if (alive) setGot({ symbol, data: null }); });
    return () => { alive = false; };
  }, [symbol, weekly]);
  const choose = (v: boolean) => { setOn(v); try { window.localStorage.setItem(KEY, v ? "1" : "0"); } catch { /* not kept */ } };
  const mine = weekly && got?.symbol === symbol ? got : null;
  return { on, choose, data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** Phân kỳ MACD tuần và giá Confirm (DHE cao cấp, Bài 02, 28/12/2026) beside the weekly chart. Not a buy or sell signal. */
export function MacdDivergence({ pairs, onAlert }: { pairs: ReturnType<typeof useMacdPairs>; onAlert: () => void }) {
  const { on, choose, data, failed } = pairs, alert = useLevelAlert(`${data?.symbol}-${data?.bar}`, onAlert);
  const found = data ? [data.high, data.low].filter((p) => p !== null) : [];
  return (
    <div className="tb-channels" role="group" aria-label="Phân kỳ MACD tuần">
      <span className="caption">Phân kỳ MACD tuần</span>
      {!data && !failed && <span className="caption fx-loading" role="status">Đang tính…</span>}
      {failed && <span className="caption">Chưa tính được phân kỳ MACD tuần.</span>}
      {data?.reason && <span className="caption">{data.reason}.</span>}
      {data && !data.reason && found.length === 0 && <span className="caption">Hai đỉnh và hai đáy gần nhất không có phân kỳ, hoặc giá đã đi qua đỉnh, đáy sau.</span>}
      {found.length > 0 && ([[true, "Hiện"], [false, "Ẩn"]] as const).map(([v, label]) => <button key={label} type="button" className={`btn ${on === v ? "primary" : ""}`} aria-pressed={on === v} onClick={() => choose(v)}>{label}</button>)}
      {data && on && found.length > 0 && <div data-testid="macd-divergence">
        {found.map((d) => <div key={d.kind}>
          <p>{pairText(d)}</p>
          <p>{confirmText(d)}{" "}
            {!d.passed && <AlertButton alert={alert} symbol={data.symbol} side={d.kind === "high" ? "below" : "above"} price={d.confirm.price} />}</p>
          {!data.index && <Short text={pairShort(d)} />}
        </div>)}
        {data.index && <Short text={NOT_FOR_INDEX} />}
        <AlertNote alert={alert} />
      </div>}
    </div>
  );
}

export function macdPairNotes({ data, on }: Pick<ReturnType<typeof useMacdPairs>, "data" | "on">) {
  const found = on && data ? [data.high, data.low].filter((p) => p !== null) : [];
  return data && found.length > 0 ? <>
    {!data.index && found.map((d) => <p key={d.kind}>{PAIR_RECORD[d.kind]}</p>)}
    <p>{data.index ? "Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số." : PAIR_LIMITS} Đỉnh, đáy tính trên giá đóng cửa ngày và chỉ biết khi giá đã đảo chiều 10%; MACD chỉ tính tuần đã xong; theo dõi trong 120 phiên.
      Cảnh báo báo ngay khi giá chạm trong phiên, còn Confirm tính theo giá đóng cửa. Không phải tín hiệu mua bán.</p>
  </> : null;
}
