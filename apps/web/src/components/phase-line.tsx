"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { longWhen, shortWhen } from "../lib/format";
import type { T } from "./bar-channels";
import { ChartLine } from "./chart-line";
import { HOURS_LIMIT, NOT_FOR_HOURS, NOT_FOR_INDEX } from "./chart-notes";
import { type PullbackView, dmy } from "./pullback-line";

type Way = "up" | "down" | null;
/** side: the way MACD and the long Stochastic agree on, null while they do not; since: from which day; at: the day the step began. */
export type PhaseNow = { side: Way; step: 1 | 2 | 3 | null; since: string | null; at: string | null; macd: Way; long: Way };

const way = (w: Way) => (w === "up" ? "tăng" : w === "down" ? "giảm" : "đi ngang");
export function phaseText(p: PhaseNow): string {
  if (!p.side) return `Chưa đồng pha: MACD đang ${way(p.macd)}, Stochastic dài đang ${way(p.long)}.`;
  const agree = `Bước ${p.step}: MACD và Stochastic dài cùng ${way(p.side)} từ ${longWhen(p.since!)}, Stochastic ngắn`, up = p.side === "up";
  if (p.step === 1) return `${agree} chưa ${up ? "chỉnh" : "hồi"} ngược lại.`;
  if (p.step === 2) return `${agree} đang ${up ? "chỉnh" : "hồi"} từ ${longWhen(p.at!)}.`;
  return `${agree} đã ${up ? "chỉnh rồi cắt lên" : "hồi rồi cắt xuống"} lại ${longWhen(p.at!)}. Bài 17 gọi đây là lúc ${up ? "mua" : "bán"}.`;
}
export const phaseSummary = (p: PhaseNow) => (p.side ? `cùng ${way(p.side)}, bước ${p.step} từ ${shortWhen(p.at!)}` : `chưa đồng pha, MACD ${way(p.macd)}, Stochastic dài ${way(p.long)}`);

// Measured 30/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 17); a fixed record, not worked out on the page.
export const PHASE_RECORD = "Đã đo từ phiên bắt đầu bước 3, so với ngày thường, đã trừ VN-Index. Lúc mua, 2.477 lần: hơn 0,6 điểm % sau 20 phiên (không rõ) và 0,8 sau 60 phiên (rõ); chỉ tính từ 7/2021 thì hơn 0,2 và kém 0,7, đều không rõ. "
  + "Lúc bán, 2.512 lần: kém 0,7 điểm % sau 20 phiên (rõ) và 0,5 sau 60 phiên (không rõ); từ 7/2021 kém 0,1 và 0,0. Đổi số của hai Stochastic sang ba bộ khác thì lúc mua phần lớn không còn rõ. Mua ngay khi mới đồng pha (bước 1) không khác thường.";
export function phaseShort({ phase: p, index }: PullbackView): string | null {
  if (!p?.side) return null;
  if (index) return NOT_FOR_INDEX;
  if (p.step === 3) return p.side === "up" ? "sau lúc mua của bài, giá chỉ hơn thường 0,6 đến 0,8 điểm %, và không còn rõ từ 7/2021" : "sau lúc bán của bài, giá kém thường 0,5 đến 0,7 điểm %, và không còn rõ từ 7/2021";
  return p.side === "up" && p.step === 1 ? "mới đồng pha thì giá không khác thường" : null;
}

/** Ba đường đồng pha (Elliott, Bài 17, 30/12/2026) under Nhịp hồi on the daily chart; nothing is drawn. Not a buy or sell signal. */
export function PhaseLine({ pullback: { data } }: { pullback: { data: PullbackView | null } }) {
  if (!data || data.reason) return null;  // waiting and failure are told by Nhịp chỉnh, which reads the same answer
  const p = data.phase;
  return <ChartLine name="Ba đường đồng pha" label="Ba đường đồng pha" waiting={false} trouble={!p && "Chưa đủ 34 phiên để tính MACD."} summary={p && phaseSummary(p)} short={phaseShort(data)} testId="phase">{p && <p>{phaseText(p)}</p>}</ChartLine>;
}

export function phaseNotes(data: PullbackView | null) {
  return data?.bar && data.phase ? <>
    {!data.index && <p>{PHASE_RECORD}</p>}
    <p>Tính đến phiên {dmy(data.bar)}. MACD (12, 26, 9) tăng khi ở trên Signal; Stochastic dài (13, 8) tăng khi ở trên trung bình 3 phiên của nó, số 3 do phần mềm chọn vì bài không cho; Stochastic ngắn là (7, 3, 5).
      {data.index && " Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số."} Không phải tín hiệu mua bán.</p>
  </> : null;
}

export type HourPhase = { symbol: string; index: boolean; reason: string | null; bar: string | null; phase: PhaseNow | null };
/** newest: the chart's last candle; read again when it changes. */
export function useHourPhase(symbol: string, hourly: boolean, newest?: T) {
  const [got, setGot] = useState<{ symbol: string; data: HourPhase | null } | null>(null);
  useEffect(() => {
    if (!hourly) return;
    let alive = true;
    api<HourPhase>(`trend/hour-phase/${encodeURIComponent(symbol)}`).then((data) => { if (alive) setGot({ symbol, data }); }, () => { if (alive) setGot({ symbol, data: null }); });
    return () => { alive = false; };
  }, [symbol, hourly, newest]);
  const mine = hourly && got?.symbol === symbol ? got : null;
  return { data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** The same line on hourly candles (owner, 30/12/2026), where nothing has been measured. */
export function HourPhaseLine({ hours: { data, failed } }: { hours: ReturnType<typeof useHourPhase> }) {
  const p = data?.phase;
  return <ChartLine name="Ba đường đồng pha" label="Ba đường đồng pha" waiting={!data && !failed} trouble={failed ? "Chưa tính được ba đường đồng pha." : data?.reason ? `${data.reason}.` : data && !p && "Chưa đủ 34 nến để tính MACD."}
    summary={p && phaseSummary(p)} short={p?.side ? NOT_FOR_HOURS : null} testId="phase">{p && <p>{phaseText(p)}</p>}</ChartLine>;
}

export function hourPhaseNotes(data: HourPhase | null) {
  return data?.bar && data.phase ? <p>{HOURS_LIMIT} Tính đến nến {shortWhen(data.bar)}; giờ đang chạy chưa tính. Cùng cách tính với khung Ngày, mỗi nến giờ thay cho một phiên: MACD (12, 26, 9) so với Signal, Stochastic dài (13, 8) so với trung bình 3 nến của nó,
    Stochastic ngắn (7, 3, 5). Không phải tín hiệu mua bán.</p> : null;
}
