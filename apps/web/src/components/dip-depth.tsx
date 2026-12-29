import { formatDecimal, formatRatio } from "../lib/format";

type Turn = { t: string; price: number };
/** The last known low under a high no close has passed since. given: the part of the rise before the high that was given back; gap_known, gap: the high
 * against the close when the low became known, and now; sessions: since then. */
export type Dip = { start: Turn; top: Turn; low: Turn; given: number; gap: number; gap_known: number; sessions: number };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(v.toFixed(2), 2);

// Measured 29/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 05); a fixed record, not worked out on the page.
const SHALLOW = 0.382, DEEP = 0.568, NEAR = 0.03, FAR = 0.1, WITHIN = 20;
export const dipDepth = ({ given }: Pick<Dip, "given">) => (given <= SHALLOW ? "nông" : given >= DEEP ? "sâu" : "vừa");

export const dipText = (d: Dip) => `Nhịp lùi gần nhất: từ đỉnh ${num(d.top.price)} (${dmy(d.top.t)}) về ${num(d.low.price)} (${dmy(d.low.t)}), lùi ${formatRatio(String(d.given), 0)} nhịp tăng trước (${dipDepth(d)}). ${d.gap > 0 ? `Còn cách đỉnh cũ ${formatRatio(String(d.gap), 1)}` : "Đang ngang đỉnh cũ"}.`;

/** The record that fits where the price was when the low became known; none is lent to a dip older than the sessions it speaks of. */
export function dipMeasured(d: Dip): string {
  if (d.sessions > WITHIN) return `Đã ${d.sessions} phiên từ khi biết đáy mà chưa có đỉnh mới; số đo chỉ nói về ${WITHIN} phiên đầu.`;
  const lead = `Đã đo, tỷ lệ có đỉnh mới trong ${WITHIN} phiên từ khi biết đáy`;
  if (d.gap_known < NEAR) return `${lead}: lúc đó đã cách đỉnh cũ dưới 3% thì lùi nông hay sâu đều khoảng 80%.`;
  if (d.gap_known >= FAR) return `${lead}, khi lúc đó còn cách đỉnh cũ từ 10%: lùi vừa 31%, lùi sâu 11%; lùi nông mới có 17 lần, chưa kết luận.`;
  return `${lead}, khi lúc đó còn cách đỉnh cũ 3% đến 10%: lùi nông 62%, lùi vừa 56%, lùi sâu 40%.`;
}

export function DipNotes() {
  return <p>Nhịp lùi nông hay sâu (Elliott, Bài 05): nông là lùi tới 38% nhịp tăng trước, sâu là từ 57%, tính theo giá đóng cửa với đỉnh, đáy đảo chiều 10%. Đo trên VN100 hiện nay từ 2016, còn cách đỉnh cũ 3% đến 10% lúc biết đáy: lùi nông 110 lần, vừa 144 lần,
    sâu 252 lần. Nông nhanh hơn sâu là khác biệt rõ ở mức đảo chiều 5%, 7% và 10%, không rõ ở 12%; sau 60 phiên ở mức 10% cũng không còn rõ. Đây là nói về thời gian chờ, không phải lợi nhuận: cả hai nhóm sau 20 và 60 phiên đều không hơn ngày thường rõ
    so với VN-Index. Không phải tín hiệu mua bán.</p>;
}
