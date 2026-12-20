"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

/** Tương quan ngành với VN-Index (MAI buổi 5, spec 2026-12-20): every HOSE ticker by sector, not only the watched ones. */
type Window = { phien: number; tuong_quan: string | null; beta: string | null; ly_do: string | null };
export type Falls = { so_phien: number; nganh: string; vn_index: string };
type Row = { nganh: string; so_ma: number; khung: Window[]; nhan: string | null; ly_do_nhan: string | null; phien_giam: Falls | null; den_ngay: string | null };
type Board = { nganh: Row[]; den_ngay: string; luu_y: string } | { ly_do: string };

const dmy = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const two = (v: string | null) => (v === null ? "–" : formatDecimal(v, 2));

/** The sector's average move on the sessions VN-Index fell 1% or more, beside the index's own. */
export function fallsText(f: Falls | null): string {
  return f === null ? "–" : `${formatDecimal(f.nganh, 2)}% (VN-Index ${formatDecimal(f.vn_index, 2)}%, ${f.so_phien} phiên)`;
}

/** The sectors' data end on different sessions, since prices are refreshed in turns. */
export function untilText(days: (string | null)[]): string {
  const known = days.filter((d): d is string => d !== null).sort();
  if (known.length === 0) return "";
  const [first, last] = [known[0], known[known.length - 1]];
  return first === last ? `Số tính đến phiên ${dmy(last)}.` : `Số tính đến phiên ${dmy(first)} – ${dmy(last)} tùy ngành, vì giá các mã được làm mới lần lượt.`;
}

export function SectorCorrelation() {
  const [d, setD] = useState<Board | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Board>("market/sector-correlation").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  return (
    <section className="surface" aria-label="Tương quan ngành với VN-Index">
      <h2>Tương quan ngành với VN-Index</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && ("ly_do" in d ? <p className="muted">{d.ly_do}.</p> : <>
        <div className="tablewrap"><table className="fv-table" aria-label="Tương quan và beta theo ngành">
          <thead><tr><th scope="col">Ngành</th><th scope="col" className="num">Số mã</th><th scope="col">Nhãn</th><th scope="col" className="num">Tương quan 250 phiên</th>
            <th scope="col" className="num">500 phiên</th><th scope="col" className="num">Beta 250 phiên</th><th scope="col" className="num">500 phiên</th>
            <th scope="col">Bình quân phiên VN-Index giảm từ 1%</th></tr></thead>
          <tbody>{d.nganh.map((r) => <tr key={r.nganh}><th scope="row" style={{ whiteSpace: "normal" }}>{r.nganh}</th><td className="num">{r.so_ma}</td>
            <td style={{ whiteSpace: "normal" }}>{r.nhan ? <strong>{r.nhan}</strong> : <span className="muted">{r.ly_do_nhan}</span>}</td>
            {r.khung.map((k) => <td key={`r${k.phien}`} className="num" title={k.ly_do ?? undefined}>{two(k.tuong_quan)}</td>)}
            {r.khung.map((k) => <td key={`b${k.phien}`} className="num" title={k.ly_do ?? undefined}>{two(k.beta)}</td>)}
            <td style={{ whiteSpace: "normal" }}>{fallsText(r.phien_giam)}</td></tr>)}</tbody>
        </table></div>
        <p className="caption">{untilText(d.nganh.map((r) => r.den_ngay))} {d.luu_y}</p>
      </>)}
    </section>
  );
}
