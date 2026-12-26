"use client";
import { formatRatio, formatVnd } from "../lib/format";
import { thesisText, type ThesisState } from "./buy-check";
import type { Horizon } from "./hindsight-view";

type Group = { count: number; matured: number; enough: boolean; mean: string | null; mean_diff: string | null };
type Row = { symbol: string; date: string; start: string; loss: string; outlay: string; nth: number; reason: boolean; thesis: ThesisState; after: Horizon; since: string | null };
export type AverageDowns = { under: string; rows: Row[]; unknown: number; groups: Record<"first" | "down" | "other", Group>; unexplained: number; broken: number };

const KINDS = [["down", "Mua thêm khi đang lỗ"], ["other", "Mua thêm khi không lỗ"], ["first", "Mua lần đầu của đợt nắm"]] as const;
const day = (iso: string) => iso.split("-").reverse().join("/");
const signed = (r: string) => `${Number(r) > 0 ? "+" : Number(r) < 0 ? "−" : ""}${formatRatio(r.replace("-", ""), 1)}`;

export function downSummary(d: AverageDowns): string {
  if (d.rows.length === 0) return "Chưa có lần nào mua thêm khi đang lỗ.";
  const money = d.rows.reduce((t, r) => t + Number(r.outlay), 0);
  return `${d.rows.length} lần, tổng ${formatVnd(String(money))}. ${d.unexplained} lần không có lý do ở Nhật ký và không có luận điểm còn đứng vững; ${d.broken} lần luận điểm đã bị phá trước khi mua.`;
}

export const groupResult = (g: Group) => (g.enough && g.mean ? `${signed(g.mean)}${g.mean_diff ? `, so với VN-Index ${signed(g.mean_diff)}` : ""}` : `chưa đủ 5 lần đủ 6 tháng (có ${g.matured})`);

/** Mua thêm khi đang lỗ (My Portfolio buổi 3), inside Hậu kiểm: every buy put into a holding in loss, and what followed beside the other buys. */
export function AverageDownView({ data, horizonText }: { data: AverageDowns; horizonText: (h: Horizon) => string }) {
  return <>
    <h3>Mua thêm khi đang lỗ</h3>
    <p className="caption">Bài học gọi việc liên tục bỏ thêm tiền vào mã đang lỗ, khi không có lý do mới, là bình quân hóa sai lầm. Tính khi giá đóng cửa ngày mua thấp hơn giá vốn từ {formatRatio(data.under, 0)}; giá vốn là bình quân giá đóng cửa đã điều chỉnh của
      các lần mua trước, nên cổ phiếu thưởng không bị tính là lỗ.</p>
    <p data-testid="ad-summary"><strong>{downSummary(data)}</strong></p>
    <table className="fv-table" aria-label="Sau 6 tháng của từng kiểu mua"><thead><tr><th>Kiểu mua</th><th className="num">Số lần</th><th>Bình quân sau 6 tháng</th></tr></thead>
      <tbody>{KINDS.map(([k, name]) => <tr key={k}><td data-label="Kiểu mua">{name}</td><td data-label="Số lần" className="num">{data.groups[k].count}</td><td data-label="Bình quân sau 6 tháng">{groupResult(data.groups[k])}</td></tr>)}</tbody></table>
    {data.rows.length > 0 && <table className="fv-table" aria-label="Các lần mua thêm khi đang lỗ"><thead><tr><th>Lần mua</th><th className="num">Đang lỗ</th><th className="num">Tiền bỏ thêm</th><th>Vì sao</th><th>Sau 6 tháng</th><th className="num">Đến nay</th></tr></thead>
      <tbody>{data.rows.map((r) => <tr key={`${r.symbol}-${r.date}`}><td data-label="Lần mua"><strong>{r.symbol}</strong> {day(r.date)}<div className="caption">lần thứ {r.nth} trong đợt nắm từ {day(r.start)}</div></td>
        <td data-label="Đang lỗ" className="num">{formatRatio(r.loss.replace("-", ""), 1)}</td><td data-label="Tiền bỏ thêm" className="num">{formatVnd(r.outlay)}</td>
        <td data-label="Vì sao">{r.reason ? "có lý do ở Nhật ký" : "không có lý do ở Nhật ký"}<div className={`caption${r.thesis.state === "broken" ? " negative" : ""}`}>{thesisText(r.thesis)}</div></td>
        <td data-label="Sau 6 tháng">{horizonText(r.after)}</td><td data-label="Đến nay" className="num">{r.since ? signed(r.since) : "chưa có"}</td></tr>)}</tbody></table>}
    <p className="caption">Mỗi ngày mua một mã tính một lần, chưa gồm phí và thuế khi đo giá.{data.unknown > 0 ? ` ${data.unknown} lần mua thêm không đủ giá đã lưu để biết đang lời hay lỗ.` : ""} Giá hồi lại sau đó không có nghĩa quyết định lúc mua là đúng. Không phải khuyến nghị.</p>
  </>;
}
