"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Row = { kind: "up" | "down"; on: string; close: number; open: boolean; months: number; change: number; after: number | null };
type Side = { count: number; done: number; in_range: number; shortest: number | null; longest: number | null; known: number; rose: number; median: number | null };
export type Crosses = { date: string; close: number; fast: number; slow: number; range: [number, number]; rows: Row[]; up: Side; down: Side; usual: { median: number; rose: number } | null;
  falls: { from: string; to: string; downs: number }[] };
type View = { reason: "no_index" } | ({ reason: null } & Crosses);

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const level = (v: number) => formatDecimal(String(v), 2);
const months = (v: number) => formatDecimal(String(v), 1);
const signed = (v: number) => (v > 0 ? `+${formatRatio(String(v), 1)}` : formatRatio(String(v), 1));
const tone = (v: number) => (v > 0 ? "positive" : v < 0 ? "negative" : "");

export function crossNow(d: Crosses): string {
  const last = d.rows.at(-1)!, up = last.kind === "up";
  return `Lần gần nhất: MA50 cắt ${up ? "lên trên" : "xuống dưới"} MA200 ngày ${dmy(last.on)}, đến nay ${months(last.months)} tháng, VN-Index ${last.change >= 0 ? "tăng" : "giảm"} ${formatRatio(String(Math.abs(last.change)), 1)}. `
    + `Phiên ${dmy(d.date)}: MA50 ${level(d.fast)}, MA200 ${level(d.slow)}.`;
}

/** What the lesson calls laws, against what happened. */
export function lawTexts(d: Crosses): string[] {
  const out: string[] = [], after = (s: Side) => `${s.rose}/${s.known} lần VN-Index cao hơn sau 250 phiên, mức đứng giữa ${signed(s.median!)}`;
  if (d.up.done && d.up.shortest !== null) out.push(`Bài nói cắt lên mở chu kỳ tăng ${d.range[0]} đến ${d.range[1]} tháng: thực tế ${d.up.in_range}/${d.up.done} lần MA50 ở trên MA200 lâu như vậy, ngắn nhất ${months(d.up.shortest)} tháng, dài nhất ${months(d.up.longest!)} tháng.`);
  if (d.falls.length) out.push(`Bài nói đợt giảm dài luôn có đủ 2 lần cắt xuống: trong ${d.falls.length} đợt VN-Index giảm từ 25% đã xong, ${d.falls.filter((f) => f.downs === 2).length} đợt có đúng 2 lần, các đợt lần lượt có ${d.falls.map((f) => f.downs).join(", ")} lần.`);
  if (d.up.median !== null && d.down.median !== null && d.usual) out.push(`Sau khi cắt lên: ${after(d.up)}. Sau khi cắt xuống: ${after(d.down)}. Bình thường ${formatRatio(String(d.usual.rose), 0)} số phiên cao hơn, mức đứng giữa ${signed(d.usual.median)}.`);
  return out;
}

/** Các lần MA50 cắt MA200 (DHE Bài 03, 27/12/2026): every golden and death cross of VN-Index since 2009, never a forecast. */
export function IndexCrosses() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("history-stats/crosses").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const v = view && view.reason === null ? view : null;
  return (
    <section className="surface" aria-label="Các lần MA50 cắt MA200 của VN-Index">
      <h2>Các lần MA50 cắt MA200 của VN-Index</h2>
      <p className="caption">Đường trung bình 50 phiên cắt lên đường 200 phiên (golden cross) hoặc cắt xuống (death cross), kể từ năm 2009.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {view?.reason === "no_index" && <p className="notice">Chưa có đủ lịch sử VN-Index.</p>}
      {v && <>
        <p data-testid="ix-now"><strong>{crossNow(v)}</strong></p>
        <ul data-testid="ix-laws">{lawTexts(v).map((t) => <li key={t}>{t}</li>)}</ul>
        <details>
          <summary>Xem {v.rows.length} lần cắt</summary>
          <table className="fv-table" aria-label="Các lần MA50 cắt MA200">
            <thead><tr><th>Lần cắt</th><th className="num">Ngày</th><th className="num">Kéo dài (tháng)</th><th className="num">Đến lần cắt sau</th><th className="num">Sau 250 phiên</th></tr></thead>
            <tbody>{[...v.rows].reverse().map((r) => <tr key={r.on}><td data-label="Lần cắt">{r.kind === "up" ? "Cắt lên" : "Cắt xuống"}</td>
              <td data-label="Ngày" className="num">{dmy(r.on)}<div className="caption">{level(r.close)}</div></td>
              <td data-label="Kéo dài (tháng)" className="num">{months(r.months)}{r.open && <div className="caption">chưa xong</div>}</td>
              <td data-label="Đến lần cắt sau" className={`num ${tone(r.change)}`}>{signed(r.change)}{r.open && <div className="caption">đến nay</div>}</td>
              <td data-label="Sau 250 phiên" className={`num ${r.after === null ? "muted" : tone(r.after)}`}>{r.after === null ? "chưa tới" : signed(r.after)}</td></tr>)}</tbody>
          </table>
        </details>
        <p className="caption">Ít lần, và các khoảng 250 phiên chồng lên nhau, nên đây là mô tả quá khứ chứ không phải bằng chứng hay dự báo. VN-Index chưa tính cổ tức.</p>
      </>}
    </section>
  );
}
