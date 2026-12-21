"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

/** Đồng hồ đầu tư (MAI buổi 5, spec 2026-12-20): the lesson's four phases beside what HOSE's sectors did in the years of each. */
export type Period = { ky: string; ten: string; gdp: string; cpi: string; doi_gdp: string; doi_cpi: string; pha: string | null; nghieng: string | null; ly_do: string | null };
type Phase = { gdp: string; cpi: string; tai_san: string; bai_ghi: string };
export type Cell = { bai_neu: boolean; hon: number; so_nam: number; nam: { nam: number; chenh: string; ro: boolean }[] };
type Sector = { nganh: string; so_ma: number; pha: Record<string, Cell> };
export type ChainNow = { ten: string; da_duyet: boolean; nhan: string | null; ty_trong: Record<"tot" | "xau" | "trung_tinh" | "chua_danh_gia", string>;
  dang_tot: string[]; dang_xau: string[] };
export type LessonSector = { nganh: string; hon: number | null; so_nam: number | null; chuoi: ChainNow[] };
type ClockChains = { pha_mac_dinh: string | null; ro: boolean | null; pha: Record<string, LessonSector[]>; luu_y: string };
type Clock = { hien_tai: Period | null; ly_do_quy: string | null; nam: Period[]; cac_pha: Record<string, Phase>; nganh: Sector[];
  so_nam: Record<string, { ro: number; nghieng: number }>; luu_y: string; chuoi_theo_pha?: ClockChains };

const LABEL: Record<string, string> = { thuan_loi: "thuận lợi", trung_tinh: "trung tính", bat_loi: "bất lợi", chua_du_du_lieu: "chưa đủ dữ liệu" };
const pct = (v: string) => `${Math.round(Number(v) * 100)}%`;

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

/** A chain's current shares of weight, as Chuỗi giá trị gives them. */
export function chainText(c: ChainNow): string {
  const t = c.ty_trong;
  return `tốt ${pct(t.tot)} · xấu ${pct(t.xau)} · trung tính ${pct(t.trung_tinh)} · chưa đánh giá được ${pct(t.chua_danh_gia)}`;
}

export function historyText(s: LessonSector): string {
  return s.so_nam ? `hơn thị trường ${s.hon}/${s.so_nam} năm` : "chưa có năm nào";
}

/** Đồng hồ đầu tư → Chuỗi giá trị (spec 2026-12-21): each phase's lesson sectors with their value chains as they read now. */
function ClockChainsBlock({ d }: { d: ClockChains }) {
  const phases = Object.keys(d.pha);
  const [chosen, setChosen] = useState(d.pha_mac_dinh ?? phases[0]);
  const rows = d.pha[chosen] ?? [];
  return (
    <div data-testid="dong-ho-chuoi">
      <h3>Pha hiện tại → chuỗi giá trị</h3>
      <p className="muted">{d.pha_mac_dinh ? `Quý gần nhất: ${d.ro ? `pha ${d.pha_mac_dinh}` : `nghiêng về ${d.pha_mac_dinh} (chưa xếp pha)`}.` : "Chưa xếp được pha của quý gần nhất."} Chọn pha để xem ngành bài nêu và chuỗi giá trị của ngành đó hôm nay.</p>
      <div className="actions" role="group" aria-label="Pha">
        {phases.map((p) => <button key={p} type="button" className={p === chosen ? "primary" : "secondary"} aria-pressed={p === chosen} onClick={() => setChosen(p)}>
          {p}{p === d.pha_mac_dinh ? (d.ro ? " (hiện tại)" : " (đang nghiêng)") : ""}</button>)}
      </div>
      <div className="tablewrap"><table className="fv-table" aria-label={`Ngành bài nêu cho pha ${chosen} và chuỗi giá trị`}>
        <thead><tr><th scope="col">Ngành bài nêu</th><th scope="col">Trong các năm của pha</th><th scope="col">Chuỗi giá trị hôm nay</th></tr></thead>
        <tbody>{rows.map((s) => <tr key={s.nganh}>
          <th scope="row" style={{ whiteSpace: "normal" }}>{s.nganh}</th>
          <td>{historyText(s)}</td>
          <td style={{ whiteSpace: "normal" }}>{s.chuoi.length === 0 ? <span className="muted">chưa có chuỗi giá trị</span> :
            <ul className="bm-list">{s.chuoi.map((c) => <li key={c.ten}>
              <strong>{c.ten}</strong>{c.da_duyet ? (c.nhan ? <> <span className="pill">{LABEL[c.nhan] ?? c.nhan}</span></> : null) : <> <span className="pill">chưa duyệt</span></>}: {chainText(c)}
              {c.dang_tot.length > 0 && <><br /><span className="caption good">Đang tốt: {c.dang_tot.join("; ")}</span></>}
              {c.dang_xau.length > 0 && <><br /><span className="caption bad">Đang xấu: {c.dang_xau.join("; ")}</span></>}
            </li>)}</ul>}</td>
        </tr>)}</tbody>
      </table></div>
      <p className="caption">{d.luu_y}</p>
    </div>
  );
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
        {d.chuoi_theo_pha && <ClockChainsBlock d={d.chuoi_theo_pha} />}
        {d.nam.length > 0 && <details><summary>Pha của từng năm</summary>
          <ul className="bm-list" aria-label="Pha của từng năm">{[...d.nam].reverse().map((y) => <li key={y.ky}>{phaseText(y)}</li>)}</ul></details>}
        <p className="caption">{d.luu_y}</p>
      </>}
    </section>
  );
}
