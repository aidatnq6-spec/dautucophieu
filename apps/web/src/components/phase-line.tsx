"use client";
import { ChartLine } from "./chart-line";
import { NOT_FOR_INDEX } from "./chart-notes";
import { type PullbackView, dmy } from "./pullback-line";

type Way = "up" | "down" | null;
/** side: the way MACD and the long Stochastic agree on, null while they do not; since: from which day; at: the day the step began. */
export type PhaseNow = { side: Way; step: 1 | 2 | 3 | null; since: string | null; at: string | null; macd: Way; long: Way };

const way = (w: Way) => (w === "up" ? "tăng" : w === "down" ? "giảm" : "đi ngang");
export function phaseText(p: PhaseNow): string {
  if (!p.side) return `Chưa đồng pha: MACD đang ${way(p.macd)}, Stochastic dài đang ${way(p.long)}.`;
  const agree = `Bước ${p.step}: MACD và Stochastic dài cùng ${way(p.side)} từ ngày ${dmy(p.since!)}, Stochastic ngắn`, up = p.side === "up";
  if (p.step === 1) return `${agree} chưa ${up ? "chỉnh" : "hồi"} ngược lại.`;
  if (p.step === 2) return `${agree} đang ${up ? "chỉnh" : "hồi"} từ ngày ${dmy(p.at!)}.`;
  return `${agree} đã ${up ? "chỉnh rồi cắt lên" : "hồi rồi cắt xuống"} lại ngày ${dmy(p.at!)}. Bài 17 gọi đây là lúc ${up ? "mua" : "bán"}.`;
}
export const phaseSummary = (p: PhaseNow) => (p.side ? `cùng ${way(p.side)}, bước ${p.step} từ ${dmy(p.at!)}` : `chưa đồng pha, MACD ${way(p.macd)}, Stochastic dài ${way(p.long)}`);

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
