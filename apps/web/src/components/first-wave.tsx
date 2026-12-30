import type { ReactNode } from "react";
import { formatDecimal, percent } from "../lib/format";

type Turn = { t: string; price: number };
/** A new low, a high and a higher low (the lesson's waves 1 and 2). given: the part of wave 1 that wave 2 gave back; gap: the high against the last
 * close; before: the high the fall to the start came from, regained: the part of that fall wave 1 took back; sessions: since the first close over the high; fell: closed under the higher low since. */
export type Wave = { state: "waiting" | "passed"; before: Turn; regained: number; start: Turn; top: Turn; low: Turn; given: number; gap: number; passed: string | null; sessions: number | null; fell: boolean };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);
export const givenText = (w: Pick<Wave, "given">) => `${formatDecimal(String(w.given * 100), 0)}%`;

/** Cân bằng sóng (Elliott, Bài 21): balanced once the first wave took back the whole fall before it. Rounded down, so a wave just short of it is not shown as 100%. */
export const balanceText = (w: Pick<Wave, "regained">) => `${formatDecimal(String(Math.floor(w.regained * 100 + 1e-9)), 0)}%, ${w.regained >= 1 ? "đã" : "chưa"} cân bằng`;

export const waveSummary = (w: Wave) => (w.state === "waiting" ? `chờ vượt đỉnh sóng 1 ở ${num(w.top.price)}` : `đã vượt đỉnh sóng 1 ngày ${dmy(w.passed!)}`);

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md); a fixed record, not worked out on the page.
export const WAVE_SHORT = "vượt đỉnh sóng 1 thì tốt hơn thường sau 20 phiên, nhưng từ giữa 2021 không còn rõ";
// Measured 30/12/2026 the same way, the same breaks in two groups (Elliott, Bài 21).
export const BALANCE_SHORT = {
  even: "Đã đo: vượt đỉnh sóng 1 khi đã cân bằng hơn ngày thường khoảng 5,1 điểm % sau 20 phiên, rõ; từ giữa 2021 còn 3,4.",
  uneven: "Đã đo: vượt đỉnh sóng 1 khi chưa cân bằng không khác ngày thường rõ.",
};
export const waveShort = (w: Wave) => (w.fell ? null : WAVE_SHORT);

export const waveState = (w: Wave) => (w.state === "waiting" ? `Còn cách ${percent(String(w.gap))}, chờ đóng cửa trên ${num(w.top.price)}`
  : `Đã đóng cửa trên ${num(w.top.price)} ngày ${dmy(w.passed!)}, ${w.sessions ? `${w.sessions} phiên trước` : "phiên mới nhất"}${w.fell ? "; sau đó đã thủng đáy sóng 2" : ""}`);

export function WaveText({ wave: w, children }: { wave: Wave; children?: ReactNode }) {
  return <><p>Theo cách gọi của khóa sóng Elliott: sóng 1 từ {num(w.start.price)} ({dmy(w.start.t)}) lên {num(w.top.price)} ({dmy(w.top.t)}), sóng 2 lùi lại {givenText(w)}, về {num(w.low.price)} ({dmy(w.low.t)}). {waveState(w)}.{children}</p>
    <p>Sóng 1 lấy lại {balanceText(w)} so với nhịp giảm trước, từ {num(w.before.price)} ({dmy(w.before.t)}).{!w.fell && ` ${BALANCE_SHORT[w.regained >= 1 ? "even" : "uneven"]}`}</p></>;
}

export function WaveNotes() {
  return <>
    <p>Vượt đỉnh sóng 1: đã đo 371 lần giá đóng cửa vượt đỉnh đầu tiên sau một đáy mới và một đáy cao hơn. Sau 20 phiên hơn ngày thường khoảng 3,2 điểm % so với VN-Index, sau 60 phiên 3,1 điểm %, đều rõ; từ giữa 2021 còn khoảng 1,8 điểm % sau
      20 phiên và không còn rõ. Chỉ 52% số lần hơn VN-Index sau 20 phiên, ngày thường là 47%. Khi sóng 2 đã lùi từ 70% (86 lần): hơn 4,1 điểm % sau 20 phiên, rõ; sau 60 phiên không rõ.</p>
    <p>Cân bằng sóng (Bài 21) là sóng 1 lấy lại hết nhịp giảm trước. Chia các lần vượt đỉnh sóng 1 có đủ thanh khoản làm hai nhóm: đã cân bằng (211 lần) hơn ngày thường khoảng 5,1 điểm % sau 20 phiên và 7,3 sau 60 phiên, đều rõ; từ giữa 2021
      là 3,4, còn khá rõ, và 3,9, không rõ. Chưa cân bằng (156 lần) hơn 1,3 và 2,0, đều không rõ. Nhưng hiệu giữa hai nhóm sau 20 phiên nằm trong khoảng −0,6 đến +5,4 điểm %, nên chưa đủ để bỏ nhóm chưa cân bằng. Với mức đảo chiều 5% và 7% thì
      nhóm đã cân bằng cũng không rõ.</p>
    <p>Bài nói chưa cân bằng thì chắc chắn rơi tiếp: 73% số nhịp hồi như vậy thủng đáy trước khi vượt đỉnh hồi, ngày bất kỳ của cùng mã với cùng khoảng cách là 67%.</p>
    <p>Mức 1,618 lần sóng 1 không đáng dùng làm giá mục tiêu: 52% số lần giá tới mức đó trước khi thủng đáy sóng 2, ngày bất kỳ của cùng mã với cùng khoảng cách là 49%; từ giữa 2021 là 43% so với 49%.</p>
    <p>Kết quả phụ thuộc cách chọn đỉnh, đáy: với mức đảo chiều 10%, 12%, 15% thì rõ, với 8% và 9% thì không. Đo trên các mã VN100 hiện nay từ 2016 nên có thể đẹp hơn thực tế. Gọi là sóng 1, sóng 2 theo bài, không có nghĩa sóng 3 sẽ đến:
      46% số sóng 1 bị sóng 2 lấy lại hết. Không phải tín hiệu mua bán.</p>
  </>;
}
