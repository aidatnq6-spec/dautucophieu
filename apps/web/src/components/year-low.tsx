"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Told = { counted: number; up: number; median: number | null };
type Row = { date: string; close: number; off_high: number; further: number; further_after: number; finished: boolean; after60: number | null; after250: number | null };
export type YearLowView = { reason: null; from: string; date: string; close: number; low: { date: string; close: number }; above_low: number; off_high: number; open: string | null;
  table: { sessions: number; low: Told; usual: Told; falling: Told }[]; finished: number; deeper: number; recent: Told; rows: Row[] };
type View = YearLowView | { reason: "no_index" };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const level = (v: number) => formatDecimal(v.toFixed(2), 2);
const pct = (v: number) => `${v > 0 ? "+" : ""}${formatRatio(String(v), 1)}`;
const size = (v: number) => formatRatio(String(Math.abs(v)), 1);
const tone = (v: number | null) => (v === null || v === 0 ? "" : v > 0 ? "positive" : "negative");
const COLUMNS: ["low" | "usual" | "falling", string][] = [["low", "Sau đáy 1 năm"], ["usual", "Bình thường"], ["falling", "Đang giảm, chưa thủng đáy"]];

export function yearLowNow(v: YearLowView): string {
  const at = v.date === v.low.date ? `Phiên ${dmy(v.date)}, VN-Index đóng cửa ở mức thấp nhất 1 năm: ${level(v.close)} điểm`
    : `Phiên ${dmy(v.date)}, VN-Index ${level(v.close)} điểm, cao hơn đáy 1 năm ${size(v.above_low)} (${level(v.low.close)} điểm ngày ${dmy(v.low.date)})`;
  return `${at}, thấp hơn đỉnh 1 năm ${size(v.off_high)}.${v.open ? ` Lần về đáy 1 năm này bắt đầu ngày ${dmy(v.open)}.` : ""}`;
}

export function yearLowRecord(v: YearLowView): string {
  if (!v.finished) return "Chưa có lần nào trước đây đủ 250 phiên để so.";
  return `Đáy 1 năm không cho biết chỉ số sắp hồi hay còn giảm: ${v.deeper}/${v.finished} lần trước, VN-Index còn giảm thêm hơn 10% trong 250 phiên sau đó.`;
}

const told = (t: Told) => (t.median === null ? "—" : <>{t.up}/{t.counted} lần tăng<div className={`caption ${tone(t.median)}`}>giữa {pct(t.median)}</div></>);

/** VN-Index ở đáy 1 năm (01/01/2027): whether a close at the lowest of a year told anything about what came next. */
export function YearLow() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("history-stats/year-low").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const v = view && view.reason === null ? view : null;
  const after = (r: number | null, name: string) => <td data-label={name} className={`num ${tone(r)}`}>{r === null ? "chưa đủ" : pct(r)}</td>;
  return (
    <section className="surface" aria-label="VN-Index ở đáy 1 năm: các lần trước ra sao">
      <h2>VN-Index ở đáy 1 năm: các lần trước ra sao</h2>
      <p className="caption">Khi chỉ số về mức thấp nhất 1 năm, nhiều người muốn mua vì nghĩ đã rẻ. Phần này xem những lần trước chỉ số đi tiếp thế nào.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {view?.reason && <p className="notice">Chưa đủ một năm lịch sử VN-Index.</p>}
      {v && <>
        <p data-testid="yl-now">{yearLowNow(v)}</p>
        <p data-testid="yl-record"><strong>{yearLowRecord(v)}</strong></p>
        <table className="fv-table" aria-label="Sau đáy 1 năm so với bình thường">
          <thead><tr><th>Sau</th>{COLUMNS.map(([id, name]) => <th key={id} className="num">{name}</th>)}</tr></thead>
          <tbody>{v.table.map((r) => <tr key={r.sessions}><td data-label="Sau">{r.sessions} phiên</td>{COLUMNS.map(([id, name]) => <td key={id} data-label={name} className="num">{told(r[id])}</td>)}</tr>)}</tbody>
        </table>
        {v.recent.median !== null && <p>Riêng từ 2013: sau 60 phiên tăng {v.recent.up}/{v.recent.counted} lần, mức giữa {pct(v.recent.median)}. Quá ít lần để kết luận.</p>}
        {v.rows.length > 0 && <details><summary>Từng lần VN-Index về đáy 1 năm ({v.rows.length})</summary>
          <table className="fv-table" aria-label="Từng lần VN-Index về đáy 1 năm">
            <thead><tr><th>Ngày</th><th className="num">VN-Index</th><th className="num">Thấp hơn đỉnh 1 năm</th><th className="num">Giảm thêm sâu nhất</th><th className="num">Sau 60 phiên</th><th className="num">Sau 250 phiên</th></tr></thead>
            <tbody>{v.rows.map((r) => <tr key={r.date}><td data-label="Ngày">{dmy(r.date)}</td><td data-label="VN-Index" className="num">{level(r.close)}</td><td data-label="Thấp hơn đỉnh 1 năm" className="num">{size(r.off_high)}</td>
              <td data-label="Giảm thêm sâu nhất" className={`num ${tone(r.further)}`}>{r.further === 0 ? "không" : pct(r.further)}<div className="caption">{r.further === 0 ? "" : `sau ${r.further_after} phiên`}{r.finished ? "" : `${r.further === 0 ? "" : ", "}chưa đủ 250 phiên`}</div></td>
              {after(r.after60, "Sau 60 phiên")}{after(r.after250, "Sau 250 phiên")}</tr>)}</tbody>
          </table></details>}
        <p className="caption">Tính từ {dmy(v.from)}. Đáy 1 năm là giá đóng cửa thấp nhất trong 250 phiên; mỗi lần là phiên đáy đầu tiên sau ít nhất 60 phiên không có. Đang giảm, chưa thủng đáy: thấp hơn đỉnh 1 năm từ 12% đến 25% nhưng không phải đáy 1 năm.
          Các mốc của hai nhóm so sánh gối lên nhau nên không phải các lần độc lập; trước 2013 thị trường còn nhỏ và ít mã. Đây là mô tả quá khứ, không phải dự báo hay khuyến nghị.</p>
      </>}
    </section>
  );
}
