"use client";
import { useState } from "react";
import { formatDecimal } from "../lib/format";
import { OVERLAY, type Segment } from "./channel-overlay";
import { NOT_FOR_INDEX, Short } from "./chart-notes";
import type { Divergence, RsiStory } from "./rsi-zones";
import { AlertButton, AlertNote, type Overlay, useLevelAlert } from "./swing-marks";

const KEY = "trend-rsi-divergence";
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const readShown = () => { try { return typeof window === "undefined" || window.localStorage.getItem(KEY) !== "0"; } catch { return true; } };

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-rsi-theo-bai-design.md); a fixed record, not worked out on the page.
export const DIVERGENCE_RECORD = "Đã đo trên cổ phiếu VN100 từ 2016: sau 351 lần phân kỳ ở khung ngày, giá sau 20 và 60 phiên không khác bình thường rõ. Đóng cửa thủng mốc Confirm khi có phân kỳ (170 lần) cũng không khác "
  + "khi không có phân kỳ (361 lần). Vì vậy riêng phân kỳ chưa phải lý do để bán.";

const DIVERGENCE_SHORT = "phân kỳ không khác thường rõ, chưa phải lý do để bán";

/** The two price highs joined, the two RSI peaks joined on the RSI pane, and the Confirm level from its low to the break or the last candle. */
export function divergenceOverlay(d: Divergence, bar: string): Overlay {
  const line = (key: string, color: string, points: Segment["points"], style: 0 | 2 = 0): Segment => ({ key: `div-${key}`, color, width: 2, style, points });
  const [a, z] = d.highs, price = Number(d.confirm.price);
  const segments = [line("price", "var(--rsi)", [{ t: a.t, p: a.price }, { t: z.t, p: z.price }]),
    { ...line("rsi", OVERLAY.broken, [{ t: a.rsi_t, p: a.rsi }, { t: z.rsi_t, p: z.rsi }]), pane: 2 as const },
    line("confirm", OVERLAY.broken, [{ t: d.confirm.t, p: price }, { t: d.broken ?? bar, p: price }], 2)];
  return { segments, markers: [] };
}

export function divergenceText(d: Divergence): string {
  const [a, z] = d.highs;
  return `Đỉnh giá ngày ${dmy(z.t)} (${formatDecimal(String(z.price), 2)}) cao hơn đỉnh ngày ${dmy(a.t)} (${formatDecimal(String(a.price), 2)}) mà RSI lại thấp hơn (${formatDecimal(String(a.rsi), 1)} rồi ${formatDecimal(String(z.rsi), 1)}).`;
}

export function useDivergenceShown() {
  const [shown, setShown] = useState(readShown);
  return [shown, (v: boolean) => { setShown(v); try { window.localStorage.setItem(KEY, v ? "1" : "0"); } catch { /* not kept */ } }] as const;
}

/** Phân kỳ và giá Confirm (DHE cao cấp, Bài 01, 28/12/2026): the lesson's warning on the daily chart beside what was measured. Not a sell signal. */
export function RsiDivergence({ data, shown, choose, onAlert }: { data: RsiStory; shown: boolean; choose: (v: boolean) => void; onAlert: () => void }) {
  const alert = useLevelAlert(`${data.symbol}-${data.bar}`, onAlert), d = data.divergence;
  return (
    <div className="tb-channels" role="group" aria-label="Phân kỳ RSI">
      <span className="caption">Phân kỳ RSI</span>
      {!d && <span className="caption">Hai đỉnh gần nhất không có phân kỳ, hoặc giá đã vượt đỉnh sau.</span>}
      {d && ([[true, "Hiện"], [false, "Ẩn"]] as const).map(([v, label]) => <button key={label} type="button" className={`btn ${shown === v ? "primary" : ""}`} aria-pressed={shown === v} onClick={() => choose(v)}>{label}</button>)}
      {d && shown && <div data-testid="rsi-divergence">
        <p>{divergenceText(d)}</p>
        <p>Mốc Confirm {formatDecimal(d.confirm.price, 2)}, đáy ngày {dmy(d.confirm.t)} giữa hai đỉnh: {d.broken ? `đã có phiên đóng cửa dưới mốc này, lần đầu ngày ${dmy(d.broken)}.` : "chưa có phiên nào đóng cửa dưới mốc này. "}
          {!d.broken && <AlertButton alert={alert} symbol={data.symbol} side="below" price={d.confirm.price} />}</p>
        <AlertNote alert={alert} />
        <Short text={data.index ? NOT_FOR_INDEX : DIVERGENCE_SHORT} />
      </div>}
    </div>
  );
}

export function divergenceNotes(data: RsiStory | null, shown: boolean) {
  const d = shown ? data?.divergence : null;
  return d ? <>
    <p>{DIVERGENCE_RECORD}</p>
    <p>Theo bài, phân kỳ chỉ là cảnh báo và chỉ xét khi giá đóng cửa thủng mốc Confirm; cảnh báo giá báo ngay khi chạm trong phiên. Đỉnh sau chỉ biết từ phiên {dmy(d.known)}, khi giá đã giảm 10%.
      Đỉnh, đáy tính trên giá đóng cửa; theo dõi trong 120 phiên.</p>
  </> : null;
}
