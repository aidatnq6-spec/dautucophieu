"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

/** Bốn cú sốc cung – cầu (MAI buổi 3, 19/12/2026): the direction of GDP growth and inflation against the period before. */
export type Shock = { ky: string; ten: string; gdp: string | null; cpi: string | null; doi_gdp: string | null; doi_cpi: string | null; loai: string | null;
  ly_do: string | null };
type Kind = { gdp: string; cpi: string; vi_du: string; phan_ung: string };
type Shocks = { quy: Shock[]; nam: Shock[]; hien_tai: Shock | null; ly_do_quy: string | null; cac_loai: Record<string, Kind>; nguong: string; luu_y: string };

const pct = (v: string | null) => (v === null ? "thiếu" : `${formatDecimal(v, 2)}%`);
const signed = (v: string) => `${v.startsWith("-") || v === "0" ? "" : "+"}${formatDecimal(v, 2)}`;

/** The latest quarter in one line: both figures, how they moved, and the shock or why there is none. */
export function shockText(s: Shock): string {
  const name = `${s.ten.charAt(0).toUpperCase()}${s.ten.slice(1)}`;
  const moved = s.doi_gdp !== null && s.doi_cpi !== null;
  const figures = moved ? `GDP tăng trưởng ${pct(s.gdp)} (${signed(s.doi_gdp!)} điểm so với quý trước), CPI ${pct(s.cpi)} (${signed(s.doi_cpi!)} điểm)`
    : `GDP ${pct(s.gdp)}, CPI ${pct(s.cpi)}`;
  return `${name}: ${figures}. ${s.loai === null ? `${s.ly_do}.` : s.ly_do ? `Không rõ: ${s.ly_do}.` : `Dấu hiệu của sốc ${s.loai}.`}`;
}

function ShockTable({ rows, label }: { rows: Shock[]; label: string }) {
  return <div className="tablewrap"><table className="fv-table" aria-label={label}>
    <thead><tr><th scope="col">Kỳ</th><th scope="col" className="num">GDP</th><th scope="col" className="num">Đổi (điểm)</th><th scope="col" className="num">CPI</th>
      <th scope="col" className="num">Đổi (điểm)</th><th scope="col">Xếp loại</th></tr></thead>
    <tbody>{[...rows].reverse().map((r) => <tr key={r.ky}><th scope="row">{r.ten}</th><td className="num">{pct(r.gdp)}</td>
      <td className="num">{r.doi_gdp === null ? "—" : signed(r.doi_gdp)}</td><td className="num">{pct(r.cpi)}</td><td className="num">{r.doi_cpi === null ? "—" : signed(r.doi_cpi)}</td>
      <td style={{ whiteSpace: "normal" }}>{r.loai && !r.ly_do ? <strong>{r.loai}</strong> : <span className="muted">{r.loai ? `${r.loai}: ${r.ly_do}` : r.ly_do}</span>}</td></tr>)}</tbody>
  </table></div>;
}

export function MacroShocks() {
  const [d, setD] = useState<Shocks | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Shocks>("macro/shocks").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  return (
    <section id="bon-cu-soc" className="surface" aria-label="Bốn cú sốc cung – cầu">
      <h2>Bốn cú sốc cung – cầu</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && <>
        <p data-testid="cu-soc-hien-tai">{d.hien_tai ? shockText(d.hien_tai) : <span className="muted">{d.ly_do_quy ?? "Chưa có quý nào so được với quý liền trước"}.</span>}</p>
        <div className="tablewrap"><table className="fv-table" aria-label="Bốn cú sốc theo bài học">
          <thead><tr><th scope="col">Cú sốc</th><th scope="col">GDP</th><th scope="col">Lạm phát</th><th scope="col">Ví dụ nguyên nhân</th><th scope="col">Phản ứng chính sách theo bài</th></tr></thead>
          <tbody>{Object.entries(d.cac_loai).map(([name, k]) => <tr key={name}><th scope="row">{name}{d.hien_tai?.loai === name && <> <span className="pill">Quý gần nhất</span></>}</th>
            <td>{k.gdp}</td><td>{k.cpi}</td><td style={{ whiteSpace: "normal" }}>{k.vi_du}</td><td style={{ whiteSpace: "normal" }}>{k.phan_ung}</td></tr>)}</tbody>
        </table></div>
        {d.quy.length > 0 && <><h3>Theo quý (Cục Thống kê)</h3><ShockTable rows={d.quy} label="Cú sốc theo quý" /></>}
        {d.nam.length > 0 && <><h3>Theo năm (World Bank)</h3><ShockTable rows={d.nam} label="Cú sốc theo năm" /></>}
        <p className="caption">{d.luu_y}</p>
      </>}
    </section>
  );
}
