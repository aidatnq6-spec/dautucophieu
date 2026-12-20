"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

/** Đồng hồ đầu tư (MAI buổi 5, spec 2026-12-20): the lesson's four phases beside what HOSE's sectors did in the years of each. */
export type Period = { ky: string; ten: string; gdp: string; cpi: string; doi_gdp: string; doi_cpi: string; pha: string | null; nghieng: string | null; ly_do: string | null };
type Phase = { gdp: string; cpi: string; tai_san: string; bai_ghi: string };
export type Cell = { bai_neu: boolean; hon: number; so_nam: number; nam: { nam: number; chenh: string; ro: boolean }[] };
type Sector = { nganh: string; so_ma: number; pha: Record<string, Cell> };
type Clock = { hien_tai: Period | null; ly_do_quy: string | null; nam: Period[]; cac_pha: Record<string, Phase>; nganh: Sector[];
  so_nam: Record<string, { ro: number; nghieng: number }>; luu_y: string };

const signed = (v: string, digits: number) => `${v.startsWith("-") || Number(v) === 0 ? "" : "+"}${formatDecimal(v, digits)}`;

export function phaseText(p: Period): string {
  const name = `${p.ten.charAt(0).toUpperCase()}${p.ten.slice(1)}`;
  const label = p.pha ? `pha ${p.pha}` : `chưa rõ pha, vì ${p.ly_do}${p.nghieng ? `; nghiêng về ${p.nghieng}` : ""}`;
  return `${name}: ${label}. GDP ${formatDecimal(p.gdp, 2)}% (${signed(p.doi_gdp, 2)} điểm), CPI ${formatDecimal(p.cpi, 2)}% (${signed(p.doi_cpi, 2)} điểm) so với kỳ trước.`;
}

/** The years behind a count, a year that only leaned to the phase marked with a star. */
export function yearsText(c: Cell): string {
  return c.nam.map((y) => `${y.nam}${y.ro ? "" : "*"} ${signed(y.chenh, 1)}`).join("; ");
}

export function InvestmentClock() {
  const [d, setD] = useState<Clock | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Clock>("macro/clock").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const counted = d?.nganh.filter((s) => Object.values(s.pha).some((c) => c.so_nam > 0)) ?? [];
  return (
    <section id="dong-ho-dau-tu" className="surface" aria-label="Đồng hồ đầu tư">
      <h2>Đồng hồ đầu tư</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && <>
        <p data-testid="dong-ho-hien-tai">{d.hien_tai ? phaseText(d.hien_tai) : <span className="muted">{d.ly_do_quy ?? "Chưa có quý nào so được với quý liền trước"}.</span>}</p>
        <div className="tablewrap"><table className="fv-table" aria-label="Bốn pha theo bài học">
          <thead><tr><th scope="col">Pha</th><th scope="col">GDP</th><th scope="col">Lạm phát</th><th scope="col">Tài sản theo bài</th><th scope="col">Ngành theo bài</th></tr></thead>
          <tbody>{Object.entries(d.cac_pha).map(([name, p]) => <tr key={name}><th scope="row">{name}{d.hien_tai?.pha === name && <> <span className="pill">Quý gần nhất</span></>}</th>
            <td>{p.gdp}</td><td>{p.cpi}</td><td style={{ whiteSpace: "normal" }}>{p.tai_san}</td><td style={{ whiteSpace: "normal" }}>{p.bai_ghi}</td></tr>)}</tbody>
        </table></div>
        {counted.length > 0 && <>
          <h3>Đối chiếu với HOSE: số năm ngành tăng hơn thị trường</h3>
          <div className="tablewrap"><table className="fv-table" aria-label="Số năm ngành hơn thị trường theo pha">
            <thead><tr><th scope="col">Ngành</th>{Object.keys(d.cac_pha).map((p) => <th key={p} scope="col">{p} ({d.so_nam[p].ro} năm rõ, {d.so_nam[p].nghieng} nghiêng)</th>)}</tr></thead>
            <tbody>{counted.map((s) => <tr key={s.nganh}><th scope="row" style={{ whiteSpace: "normal" }}>{s.nganh}</th>
              {Object.keys(d.cac_pha).map((p) => { const c = s.pha[p]; return <td key={p} style={{ whiteSpace: "normal" }}>
                {c.so_nam === 0 ? "–" : <>{c.bai_neu ? <strong>{c.hon}/{c.so_nam}</strong> : `${c.hon}/${c.so_nam}`}{c.bai_neu && <> <span className="pill">bài nêu</span></>}
                  <br /><span className="caption">{yearsText(c)}</span></>}</td>; })}</tr>)}</tbody>
          </table></div>
          <p className="caption">Dưới mỗi tỷ lệ là từng năm và mức chênh của ngành so với thị trường (điểm %). Dấu * là năm chỉ nghiêng về pha đó.</p></>}
        {d.nam.length > 0 && <details><summary>Pha của từng năm</summary>
          <ul className="bm-list" aria-label="Pha của từng năm">{[...d.nam].reverse().map((y) => <li key={y.ky}>{phaseText(y)}</li>)}</ul></details>}
        <p className="caption">{d.luu_y}</p>
      </>}
    </section>
  );
}
