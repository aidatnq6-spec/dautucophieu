"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { formatDecimal } from "../lib/format";
import { ChartLine } from "./chart-line";
import { NOT_FOR_INDEX } from "./chart-notes";
import type { Gaps } from "./gap-line";
import type { Neck } from "./neck-line";
import type { PhaseNow } from "./phase-line";
import { AlertButton, AlertNote, useLevelAlert } from "./swing-marks";

/** The dip of a rise, and turned over the bounce of a fall (bounce-line.tsx, its end a red candle). depth: how far the wicks of the dip reached, "near" EMA6 or MA10, "base" MA30, null neither; end: the first green candle after it. */
export type Dip = { from: string; end: string | null; depth: "near" | "base" | null; base_at: string | null; sessions: number | null };
export type PullbackNow = { order: "up" | "down" | null; green: boolean; close: number; fast: number; middle: number; base: number; dip: Dip | null; bounce: Dip | null; fall: Fall | null; lows: Lows };
/** The lowest RSI of each dip: the running one so far, the newest finished ones, and where the middle half of all finished ones lies (null while under 8). */
export type Lows = { running: number | null; past: { from: string; end: string; low: number }[]; count: number; usual: [number, number] | null };
/** The running fall: its first full order down since the averages last stacked up; whole false when it may be older than the prices read. */
export type Fall = { from: string; sessions: number; whole: boolean };
export type PullbackView = { symbol: string; index: boolean; reason: string | null; bar: string | null; now: PullbackNow | null; phase: PhaseNow | null; neck: Neck | null; gaps: Gaps | null };

export const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);

export function orderText(n: PullbackNow): string {
  const lines = `EMA6 ${num(n.fast)}, MA10 ${num(n.middle)}, MA30 ${num(n.base)}`;
  return n.order === "up" ? `Đang xếp lớp tăng (EMA6 trên MA10, MA10 trên MA30): ${lines}.` : n.order === "down" ? `Đang xếp lớp giảm (EMA6 dưới MA10, MA10 dưới MA30): ${lines}.` : `Ba đường chưa xếp thành lớp tăng hay giảm: ${lines}.`;
}
export const depthText = (d: Dip) => (d.depth === "base" ? `đã chạm MA30 (lần đầu ngày ${dmy(d.base_at!)})` : d.depth === "near" ? "mới chạm EMA6, MA10, chưa chạm MA30" : "chưa chạm đường nào");
export const depthShort = (d: Dip) => (d.depth === "base" ? "đã chạm MA30" : d.depth === "near" ? "mới chạm EMA6, MA10" : "chưa chạm đường nào");
export function dipText(n: PullbackNow): string {
  const d = n.dip;
  if (!d) return n.order === "up" ? "Không có nhịp chỉnh nào trong 20 phiên qua." : "Không có nhịp chỉnh từ lớp tăng nào trong 20 phiên qua.";
  const depth = depthText(d);
  return d.end === null ? `Đang có nhịp chỉnh từ ngày ${dmy(d.from)}: ${depth}.` : `Nhịp chỉnh gần nhất từ ngày ${dmy(d.from)}, nến xanh lại ngày ${dmy(d.end)}: ${depth}.`;
}
export function dipSummary({ dip: d }: PullbackNow): string {
  if (!d) return "không có trong 20 phiên qua";
  const depth = depthShort(d);
  return `${d.end === null ? `đang chỉnh từ ${dmy(d.from)}` : `xong ngày ${dmy(d.end)}`}, ${depth}`;
}
/** How deep the ticker's own dips took its RSI, in place of the lesson's one level of 40 (Elliott, Bài 22). Null with no dip to tell of. */
export function lowsText({ running, past, count, usual }: Lows): string | null {
  if (running === null && count === 0) return null;
  const v = (x: number) => formatDecimal(String(x), 1);
  const place = usual && running !== null ? (running < usual[0] ? ", thấp hơn khoảng thường gặp" : running > usual[1] ? ", chưa xuống tới khoảng thường gặp" : ", trong khoảng thường gặp") : "";
  const now = running === null ? "" : `RSI (14) thấp nhất của nhịp đang chạy đến nay là ${v(running)}${place}. `;
  const before = usual ? `Nửa giữa của ${count} nhịp chỉnh đã xong của mã này xuống tới RSI ${v(usual[0])} đến ${v(usual[1])}` : `Mới có ${count} nhịp chỉnh đã xong, chưa đủ 8 để nêu khoảng thường gặp`;
  return `${now}${before}${past.length ? `; gần đây nhất: ${past.map((p) => `${v(p.low)} (từ ${dmy(p.from)})`).join(", ")}` : ""}.`;
}
/** MA30 is worth an alert while the dip, or the rise before one, has not reached it. */
export const baseToWatch = (n: PullbackNow) => n.order === "up" && n.close > n.base && !(n.dip?.end === null && n.dip.depth === "base");

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-nhip-chinh-design.md); a fixed record, not worked out on the page.
export const DIP_RECORD = "Đã đo từ lúc nến xanh lại, so với VN-Index: 4.276 nhịp chạm MA30 kém ngày thường khoảng 0,6 điểm % sau 20 phiên và 0,9 điểm % sau 60 phiên, đều rõ; 6.250 nhịp chỉ chạm EMA6, MA10 không khác ngày thường. "
  + "So thẳng hai loại, nhịp chạm MA30 kém hơn 0,9 điểm % sau 20 phiên. Chênh lệch nhỏ: 46% số nhịp chạm MA30 vẫn hơn VN-Index, loại kia 48%.";
// Measured 30/12/2026 on 12.680 dips of today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 22).
export const LOWS_RECORD = "Đáy RSI của các nhịp chỉnh: hai nhịp liền nhau lệch không quá 5 điểm ở 37% số cặp, ghép ngẫu nhiên hai nhịp cùng mã là 29%, nên có giống nhau hơn đôi chút. Mốc 40 của bài không phải mức thường gặp: mức giữa là 54, chỉ 15% số nhịp ở 35 đến 45. "
  + "Đây là để so nhịp này với các nhịp trước, không nói gì về giá sau đó.";

/** null when nothing measured speaks of the ticker now: neither a dip nor a rise. */
export function dipShort(d: PullbackView): string | null {
  const n = d.now;
  if (!n || (!n.dip && n.order !== "up")) return null;
  if (d.index) return NOT_FOR_INDEX;
  if (n.dip?.end && n.dip.depth === "base") return "nhịp đã chạm MA30 thì kém hơn thường sau 20 và 60 phiên";
  if (n.dip?.end && n.dip.depth === "near") return "nhịp chỉ chạm EMA6, MA10 thì không khác thường";
  return "sau khi nến xanh lại, nhịp chạm MA30 kém hơn thường, nhịp chỉ chạm EMA6, MA10 không khác thường";
}

export function usePullback(symbol: string, daily: boolean) {
  const [got, setGot] = useState<{ symbol: string; data: PullbackView | null } | null>(null);
  useEffect(() => {
    if (!daily) return;
    let alive = true;
    api<PullbackView>(`trend/pullback/${encodeURIComponent(symbol)}`).then((data) => { if (alive) setGot({ symbol, data }); }, () => { if (alive) setGot({ symbol, data: null }); });
    return () => { alive = false; };
  }, [symbol, daily]);
  const mine = daily && got?.symbol === symbol ? got : null;
  return { data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** Nhịp chỉnh (DHE cao cấp, Bài 03, 28/12/2026) beside the daily chart; nothing is drawn. Not a buy or sell signal. */
export function PullbackLine({ pullback, onAlert }: { pullback: ReturnType<typeof usePullback>; onAlert: () => void }) {
  const { data, failed } = pullback, n = data?.now, alert = useLevelAlert(`${data?.symbol}-${data?.bar}`, onAlert);
  return (
    <ChartLine name="Nhịp chỉnh" label="Nhịp chỉnh" waiting={!data && !failed} trouble={failed ? "Chưa tính được nhịp chỉnh." : data?.reason ? `${data.reason}.` : data && !n && "Chưa đủ 30 phiên."}
      summary={n && dipSummary(n)} short={data && dipShort(data)} testId="pullback">
      {data && n && <>
        <p>{dipText(n)} {orderText(n)}</p>
        {(n.dip || n.order === "up") && lowsText(n.lows) && <p>{lowsText(n.lows)}</p>}
        {baseToWatch(n) && <p>MA30 phiên này ở {num(n.base)}, đổi sau mỗi phiên.{" "}<AlertButton alert={alert} symbol={data.symbol} side="below" price={n.base.toFixed(2)} /></p>}
        <AlertNote alert={alert} />
      </>}
    </ChartLine>
  );
}

export function pullbackNotes(data: PullbackView | null) {
  const n = data?.now;
  return data?.bar && n ? <>
    {!data.index && (n.dip || n.order === "up") && <p>{DIP_RECORD}</p>}
    {!data.index && (n.dip || n.order === "up") && <p>{LOWS_RECORD}</p>}
    <p>Tính đến phiên {dmy(data.bar)}. Nhịp chỉnh là chuỗi nến Heiken Ashi đỏ khi ba đường đang xếp lớp tăng, chạm tính cả râu nến; nến này chỉ dùng để gọi màu, giá nêu ra đều là giá thật.
      {data.index && " Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số."} Không phải tín hiệu mua bán.</p>
  </> : null;
}
