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

export function FallingNotes() {
  return <p>Nhịp đang lùi (Elliott, Bài 06): tính theo giá đóng cửa với đỉnh, đáy đảo chiều 10%; đáy chỉ biết sau khi giá đã bật 10%. Bài cho rằng chỉnh quá nhanh là chưa xong. Đo trên VN100 hiện nay từ 2016 thì ngược lại: nhịp lùi kéo dài bằng hoặc hơn nhịp tăng
    trước thì 60 phiên sau kém ngày thường rõ, cả trước và sau giữa 2021. Phần lớn các lần đó giá cũng đã dưới MA200, và so trong nhóm dưới MA200 thì không thấy khác biệt. Để biết nên kiên nhẫn, không phải tín hiệu bán.</p>;
}
