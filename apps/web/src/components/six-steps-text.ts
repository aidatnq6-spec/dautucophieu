import { formatDecimal, percent } from "../lib/format";
import type { Flat } from "./flat-board";

type Sign = "week_down" | "under_ma50" | "near_low" | "narrow";
type Level = { level: number; on: string; away: number };
export type Steps = { on: string; close: number; above: Level | null; below: Level | null; room: number | null; week: "up" | "down" | "open" | null; week_on: string | null;
  dow: "up" | "down" | "mixed" | null; macd_week: "pos_up" | "pos_down" | "neg_up" | "neg_down" | null; signs: Record<Sign, boolean | null>; count: number; unknown: number; flat?: Flat | null;
  over?: { level: number; level_on: string; on: string; ago: number } | null };
export type StepsChoice = { frame: string; strategy: string; on: string | null; signs: Sign[]; unknown: number };

export const FRAMES: [string, string][] = [["month", "Tháng (dài hạn)"], ["week", "Tuần (trung hạn)"], ["day", "Ngày (ngắn hạn)"]];
export const STRATEGIES: [string, string][] = [["buy_now", "Mua ngay"], ["wait_buy", "Chờ mua"], ["sell_now", "Bán ngay"], ["wait_sell", "Chờ hồi để bán"], ["stay_out", "Đứng ngoài"]];
export const SIGN: Record<Sign, string> = { week_down: "tuần xác nhận giảm", under_ma50: "giá dưới MA50", near_low: "giá trong 3% trên đáy cũ", narrow: "dư địa giá dưới 15%" };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);
const pct = (v: number) => percent(String(Math.abs(v)));

export function levelsText(d: Steps): string {
  const up = d.above ? `Kháng cự gần nhất ${num(d.above.level)} (${dmy(d.above.on)}), cao hơn ${pct(d.above.away)}.` : "Không có đỉnh cũ nào phía trên.";
  const down = d.below ? `Hỗ trợ gần nhất ${num(d.below.level)} (${dmy(d.below.on)}), thấp hơn ${pct(d.below.away)}.` : "Không có đáy cũ nào phía dưới.";
  return `${up} ${down}`;
}
const WEEK = { up: "tuần xác nhận tăng (giá > MA6 > MA10)", down: "tuần xác nhận giảm (giá < MA6 < MA10)", open: "khung tuần chưa xác nhận chiều nào" };
const DOW = { up: "đỉnh và đáy cao dần", down: "đỉnh và đáy thấp dần", mixed: "đỉnh và đáy chưa cùng chiều" };
export const wayText = (d: Steps): string => `Đường trung bình: ${d.week ? WEEK[d.week] : "chưa đủ tuần để tính"}. Đỉnh, đáy: ${d.dow ? DOW[d.dow] : "chưa đủ đỉnh, đáy để nói"}.`;

const PLACE = { pos_up: "MACD tuần dương, trên Signal: bài gọi là sóng tăng chính", pos_down: "MACD tuần dương, dưới Signal: bài gọi là nhịp điều chỉnh trong sóng tăng",
  neg_up: "MACD tuần âm, trên Signal: bài gọi là nhịp hồi trong sóng giảm", neg_down: "MACD tuần âm, dưới Signal: bài gọi là sóng giảm chính" };
export const placeText = (d: Steps): string => (d.macd_week ? `${PLACE[d.macd_week]}.` : "Chưa đủ tuần để tính MACD.");
// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-sau-buoc-design.md); fixed records, not worked out on the page.
export const DIP_RECORD = "Bài coi giá giảm khi MACD tuần còn dương là nhịp điều chỉnh để chờ mua. Số đo lại xấu: 918 lần, sau 60 phiên kém ngày thường khoảng 2,3 điểm % so với VN-Index.";
// Measured 30/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 23); a fixed record, not worked out on the page.
const WAIT_COST = "Đã đo 1.669 lần như vậy của các mã VN100 từ 2016: chờ giá lùi 3% trong 20 phiên thì 30% số lần không lùi đủ, và tính chung kém mua ngay 1,8%, rõ; bắt đầu chờ 1 phiên sau khi vượt thì kém 1,1%, 3 phiên sau thì kém 0,8%. "
  + "Số này chỉ so hai cách mua cùng một mã. Không phải lý do để mua.";
/** What waiting cost, once Chờ mua is chosen for a ticker that has just closed over an old high; null otherwise. */
export const waitText = (d: Steps, strategy: string): string | null => (strategy === "wait_buy" && d.over
  ? `Vừa đóng cửa vượt đỉnh cũ ${num(d.over.level)} (${dmy(d.over.on)}, ${d.over.ago ? `${d.over.ago} phiên trước` : "phiên gần nhất"}). ${WAIT_COST}` : null);
export const isDip = (d: Steps) => d.week === "down" && (d.macd_week ?? "").startsWith("pos");

export function signsText(d: Steps): string {
  const on = (Object.keys(SIGN) as Sign[]).filter((k) => d.signs[k]), off = (Object.keys(SIGN) as Sign[]).filter((k) => d.signs[k] === null);
  return `${d.count}/4 dấu hiệu xấu${on.length ? `: ${on.map((k) => SIGN[k]).join(", ")}` : ""}.${off.length ? ` Chưa đủ giá để xét: ${off.map((k) => SIGN[k]).join(", ")}.` : ""}`;
}
export function signsRecord(d: Steps): string {
  const base = "Số đo 100 mã VN100 từ 2016, so với VN-Index: ";
  if (d.count === 4) return `${base}đủ 4 dấu hiệu (375 lần) thì sau 20 phiên kém ngày thường khoảng 1,7 điểm %, sau 60 phiên khoảng 3,4 điểm %, đều rõ. Sau 60 phiên 39% số lần hơn VN-Index, ngày thường 48%.`;
  if (d.count === 3) return `${base}đúng 3 dấu hiệu (915 lần) thì sau 20 phiên kém ngày thường khoảng 1 điểm %, khá rõ; sau 60 phiên không còn rõ.`;
  return `${base}dưới 3 dấu hiệu thì không thấy khác ngày thường rõ. Ít dấu hiệu xấu không phải là lý do để mua.`;
}
export const CAVEAT = "Bốn dấu hiệu này được chọn sau khi đã đo từng cái trên cùng dữ liệu, nên số gộp đẹp hơn thực tế một phần.";
export const NO_VERDICT = "Ứng dụng không tự kết luận: ghép ba bước trên thành mua ngay, chờ mua hay bán như bài dạy thì số đo không tách được mã tốt với mã xấu.";

const label = (list: [string, string][], id: string) => list.find(([v]) => v === id)?.[1] ?? id;
/** One line for a Nhận định entry of Nhật ký. */
export function choiceText(c: StepsChoice): string {
  const head = `Kết luận: ${label(STRATEGIES, c.strategy)}, khung ${label(FRAMES, c.frame)}.`;
  if (!c.on) return `${head} Lúc ghi chưa có giá đã lưu của mã này nên không có dấu hiệu nào được xét.`;
  return `${head} Theo giá ${dmy(c.on)}: ${c.signs.length}/4 dấu hiệu xấu${c.signs.length ? ` (${c.signs.map((s) => SIGN[s]).join(", ")})` : ""}${c.unknown ? `, ${c.unknown} dấu hiệu chưa đủ giá để xét` : ""}.`;
}
