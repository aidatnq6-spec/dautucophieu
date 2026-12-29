import { formatDecimal, formatRatio } from "../lib/format";
import { dipDepth } from "./dip-depth";
import type { Rule } from "./rule-checks";

type Turn = { t: string; price: number };
/** A fall under way from a known high. low: the lowest close so far; given: the part of the rise before it given back; sessions, rose: how long the fall and
 * that rise have lasted; confirm: the close that would make the low known; gone: the whole rise is given back; record: what the monthly check found after a
 * fall that lasted as long as the rise. */
export type Falling = { start: Turn; top: Turn; low: Turn; given: number; sessions: number; rose: number; confirm: string; gone: boolean; below200: boolean | null; record: Rule | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const at = (p: Turn) => `${formatDecimal(p.price.toFixed(2), 2)} (${dmy(p.t)})`;

export const fallingSummary = (f: Falling) => (f.gone ? "đã lùi hết nhịp tăng trước" : `đang lùi ${formatRatio(String(f.given), 0)} nhịp tăng trước`);

export const fallingText = (f: Falling) => `Đang lùi từ đỉnh ${at(f.top)}: thấp nhất ${at(f.low)}, ${f.gone ? `đã mất hết nhịp tăng từ ${at(f.start)}; theo bài không còn là nhịp chỉnh của nhịp tăng đó`
  : `đã lùi ${formatRatio(String(f.given), 0)} nhịp tăng trước (${dipDepth(f)}), kéo dài ${f.sessions} phiên so với ${f.rose} phiên tăng`}.`;

export const confirmText = (f: Falling) => `Đóng cửa từ ${formatDecimal(f.confirm, 2)} (cao hơn đáy này 10%) thì đáy được xác nhận; giá xuống thấp hơn thì mức này hạ theo.`;

/** The record belongs to a fall as long as the rise before it; under MA200 the length was found to add nothing (measured 29/12/2026, spec Bài 06). */
export function fallingMeasured(f: Falling, told: string | null): string | null {
  if (!told || f.gone || f.sessions < f.rose) return null;
  return told + (f.below200 === null ? " Chưa đủ 200 phiên để biết giá trên hay dưới MA200." : f.below200 ? " Giá đang dưới MA200: riêng trong nhóm đó, lùi lâu không khác thường rõ." : "");
}

const FAST = 0.02;  // a session on average; a quarter of the rises on VN100 (1,89%). The lesson's 75 degrees turns with the chart's size
/** Bài 08: what came after a fast rise, on VN100 since 2016; fixed records of 29/12/2026 (spec). */
export function fallingFast(f: Falling): string | null {
  const pace = (f.top.price / f.start.price - 1) / f.rose;
  if (f.gone || pace < FAST - 1e-9) return null;
  return `Nhịp tăng trước nhanh, trung bình ${formatDecimal((pace * 100).toFixed(4), 1)}% một phiên. Đã đo: sau nhịp tăng nhanh như vậy, 55% số lần giá mất hết nhịp tăng (nhịp tăng chậm hơn: 43%); các lần còn lại, 34% lùi lâu bằng hoặc hơn nhịp tăng (chậm hơn: 16%).`;
}

export function FallingNotes() {
  return <p>Nhịp đang lùi (Elliott, Bài 06): tính theo giá đóng cửa với đỉnh, đáy đảo chiều 10%; đáy chỉ biết sau khi giá đã bật 10%. Bài cho rằng chỉnh quá nhanh là chưa xong. Đo trên VN100 hiện nay từ 2016 thì ngược lại: nhịp lùi kéo dài bằng hoặc hơn nhịp tăng
    trước thì 60 phiên sau kém ngày thường rõ, cả trước và sau giữa 2021. Phần lớn các lần đó giá cũng đã dưới MA200, và so trong nhóm dưới MA200 thì không thấy khác biệt. Để biết nên kiên nhẫn, không phải tín hiệu bán.
    Sau nhịp tăng nhanh (Bài 08): bài nói sóng tăng dốc trên 75° thì nhịp chỉnh chắc chắn dài hơn sóng tăng; góc đổi theo cỡ biểu đồ nên app tính từ 2% một phiên, khoảng một phần tư số nhịp tăng. Đo trên VN100 từ 2016: 726 nhịp tăng nhanh, 2.436 nhịp chậm hơn;
    lùi lâu hơn thì hay gặp hơn, nhưng không chắc chắn, một phần vì nhịp tăng nhanh thường ngắn (giữa là 7 phiên, so với 37).</p>;
}
