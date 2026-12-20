"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDecimal } from "../lib/format";

type Year = { year: number; value: string };
type Indicator = "gdp" | "gdp_target" | "cpi" | "cpi_target";
type Forecast = { id: string; indicator: Indicator; year: number; value: string; source_name: string; source_url: string | null; published: string;
  rank?: number; of?: number; highest_since?: Year | null; first?: number | null };
type Data = { version: number; latest: (Year & { rank: number; of: number; since: number }) | null; highest: Year | null; recent: Year[];
  forecasts: Forecast[]; lastupdated: string | null; updated_on: string | null; errors: string[]; source: string;
  indicators: Record<Indicator, string>; cpi_latest: { date: string; value: string } | null; nguyen_tac_vang?: GoldenRule;
  lam_phat_chi_tieu?: { nam: InflationRow[]; ly_do: string | null; luu_y: string } };
/** Nguyên tắc vàng (MAI buổi 1, 19/12/2026): real GDP growth against the year's average CPI (World Bank), year by year. */
export type GoldenRule = { nam: { nam: number; gdp: string; cpi: string; chenh: string; bao_mon: boolean }[]; so_nam: number; so_nam_bao_mon: number;
  nam_bao_mon: number[]; nam_chua_du: { nam: number; so_thang: number; cpi: string } | null; ly_do: string | null; luu_y: string;
  chi_tieu?: TargetRow | null };
/** The targets' row (19/12/2026): the GDP target the owner typed against the inflation target and Cục Thống kê's year-to-date average. */
export type TargetRow = { nam: number; gdp_chi_tieu: string; cpi_chi_tieu: string | null; chenh_chi_tieu: string | null; bao_mon_chi_tieu: boolean | null;
  cpi_binh_quan: string | null; so_thang: number | null; chenh_thuc_te: string | null; bao_mon_thuc_te: boolean | null; nguon_gdp: string;
  nguon_cpi: string | null; ly_do: string | null };

/** How many years real income eroded (CPI not below GDP), and the year still short of twelve months. */
export function goldenSummary(r: GoldenRule): string {
  if (r.ly_do || r.nam.length === 0) return `Chưa so được: ${r.ly_do ?? "thiếu số"}.`;
  const span = `Trong ${r.so_nam} năm có đủ số (${r.nam[0].nam}–${r.nam[r.nam.length - 1].nam}): `;
  const head = r.so_nam_bao_mon ? `${span}${r.so_nam_bao_mon} năm CPI không thấp hơn GDP, thu nhập thực bị bào mòn (${r.nam_bao_mon.join(", ")}).`
    : `${span}không năm nào CPI cao hơn hoặc bằng GDP.`;
  const p = r.nam_chua_du;
  return p ? `${head} Năm ${p.nam} mới có ${p.so_thang} tháng CPI (bình quân ${formatDecimal(p.cpi, 2)}%), chưa xếp loại.` : head;
}

/** CPI bình quân so với chỉ tiêu (MAI buổi 1, 19/12/2026): Cục Thống kê's year-to-date average against the target the owner typed. */
export type InflationRow = { nam: number; so_thang: number; ngay: string; cpi_binh_quan: string; lam_phat_co_ban: string | null;
  chi_tieu: string | null; nguon_chi_tieu: string | null; link_chi_tieu: string | null; ngay_chi_tieu: string | null; chenh: string | null;
  vuot: boolean | null; ly_do: string | null };

/** "Bình quân 11 tháng 4,44% (lạm phát cơ bản 4,19%), thấp hơn chỉ tiêu 4,50% là 0,06 điểm." */
export function targetText(r: InflationRow): string {
  const head = `Bình quân ${r.so_thang === 12 ? "cả năm" : `${r.so_thang} tháng`} ${pct(r.cpi_binh_quan)}${r.lam_phat_co_ban ? ` (lạm phát cơ bản ${pct(r.lam_phat_co_ban)})` : ""}`;
  if (r.chi_tieu === null || r.chenh === null) return `${head}. ${r.ly_do ?? "Chưa có chỉ tiêu"}.`;
  if (/^-?0(\.0*)?$/.test(r.chenh)) return `${head}, bằng chỉ tiêu ${pct(r.chi_tieu)}.`;
  const gap = formatDecimal(r.chenh.replace(/^-/, ""), 2);
  return `${head}, ${r.vuot ? "vượt" : "thấp hơn"} chỉ tiêu ${pct(r.chi_tieu)} là ${gap} điểm.`;
}

const signedGap = (v: string) => `${v.startsWith("-") ? "" : "+"}${formatDecimal(v, 2)}`;

/** "Năm 2026 theo chỉ tiêu: GDP 10,00% so với chỉ tiêu CPI 4,50% (chênh +5,50 điểm), so với CPI bình quân 11 tháng 4,44% …" */
export function targetRowText(r: TargetRow): string {
  const parts = [];
  if (r.cpi_chi_tieu !== null && r.chenh_chi_tieu !== null) parts.push(`so với chỉ tiêu CPI ${pct(r.cpi_chi_tieu)} (chênh ${signedGap(r.chenh_chi_tieu)} điểm)`);
  if (r.cpi_binh_quan !== null && r.chenh_thuc_te !== null) {
    parts.push(`so với CPI bình quân ${r.so_thang === 12 ? "cả năm" : `${r.so_thang} tháng`} ${pct(r.cpi_binh_quan)} của Cục Thống kê (chênh ${signedGap(r.chenh_thuc_te)} điểm)`);
  }
  const head = `Năm ${r.nam} theo chỉ tiêu: GDP ${pct(r.gdp_chi_tieu)}${parts.length ? ` ${parts.join(", ")}` : ""}.`;
  return `${head}${r.ly_do ? ` ${r.ly_do}.` : ""} Là chỉ tiêu, chưa phải số thực tế; không tính vào các năm trên.`;
}

/** The targets' sources, a resolution shared by both named once: the text before " (" is the document, the rest says which figure. */
export function targetSources(gdp: string, cpi: string | null): string {
  const doc = (name: string) => name.split(" (")[0].trim();
  if (!cpi || cpi === gdp) return doc(gdp) === gdp ? gdp : doc(gdp);
  return doc(gdp) === doc(cpi) ? doc(gdp) : `GDP: ${gdp}; lạm phát: ${cpi}`;
}

const dmy = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const pct = (v: string) => `${formatDecimal(v, 2)}%`;
const failure = (e: unknown, fallback: string) => (e instanceof ApiError ? e.failure.message : fallback);
const asSent = ({ id, indicator, year, value, source_name, source_url, published }: Forecast) =>
  ({ id, indicator, year, value, source_name, source_url, published });

/** Where a GDP forecast would stand among the years the World Bank gives: "cao nhất kể từ 1996 (9,34%)" or "cao nhất trong dữ liệu từ 1985". */
export function placeText(f: Pick<Forecast, "rank" | "of" | "highest_since" | "first">): string {
  if (f.rank === undefined || f.of === undefined) return "";
  const since = f.highest_since ? `cao nhất kể từ ${f.highest_since.year} (${pct(f.highest_since.value)})`
    : `cao hơn mọi năm có số liệu${f.first ? ` (từ ${f.first})` : ""}`;
  return `Nếu đạt: ${since}; đứng thứ ${f.rank} trong ${f.of} năm từ 1996.`;
}

/** Tăng trưởng GDP Việt Nam (spec 2026-12-11): the World Bank's yearly figures and the forecasts the owner typed with their source. */
export function VnGdp() {
  const blank = { indicator: "gdp" as Indicator, year: "", value: "", source_name: "", source_url: "", published: "" };
  const [d, setD] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState(blank);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api<Data>("macro/gdp").then(setD, (e) => setError(failure(e, "Lỗi tải."))); }, []);
  const save = async (forecasts: object[]) => {
    if (!d) return false;
    setBusy(true); setError(null);
    try { setD(await api<Data>("macro/gdp-forecasts", { method: "PUT", body: { forecasts, expected_version: d.version } })); return true; }
    catch (e) { setError(failure(e, "Không lưu được.")); return false; } finally { setBusy(false); }
  };
  const add = async () => {
    if (!form.year || !form.value.trim() || !form.source_name.trim() || !form.published) { setError("Nhập năm, giá trị, tên nguồn và ngày công bố."); return; }
    const entry = { id: requestId().slice(0, 32), ...form, year: Number(form.year), source_url: form.source_url.trim() || null };
    if (await save([...d!.forecasts.map(asSent), entry])) setForm(blank);
  };
  const drop = (id: string) => void save(d!.forecasts.filter((f) => f.id !== id).map(asSent));
  return (
    <section id="gdp-viet-nam" className="surface" aria-label="Tăng trưởng GDP Việt Nam">
      <h2>Tăng trưởng GDP Việt Nam</h2>
      <p className="caption">Số thực tế từng năm (GDP thực, % so với năm trước) theo API World Bank, đọc mỗi ngày. API không có dự báo:
        dự báo do bạn nhập kèm nguồn, và chỉ được so với các năm đã có số thực tế.</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && <>
        {d.latest ? <p data-testid="gdp-latest">Năm {d.latest.year}: <strong>{pct(d.latest.value)}</strong>, cao thứ {d.latest.rank} trong {d.latest.of} năm
          {" "}{d.latest.since}–{d.latest.year}{d.highest ? ` (cao nhất ${d.highest.year}: ${pct(d.highest.value)})` : ""}.</p>
          : <p className="muted">Chưa đọc được số của World Bank (lượt chạy hằng ngày sẽ đọc).</p>}
        {d.errors.length > 0 && d.latest && <p className="notice" role="status">Lần đọc gần nhất lỗi; đang hiện số đã lưu.</p>}
        {d.recent.length > 0 && <div className="tablewrap"><table className="pb-table" aria-label="GDP Việt Nam các năm gần đây">
          <thead><tr>{d.recent.map((y) => <th key={y.year}>{y.year}</th>)}</tr></thead>
          <tbody><tr>{d.recent.map((y) => <td key={y.year}>{formatDecimal(y.value, 2)}</td>)}</tr></tbody></table></div>}
        {d.lastupdated && <p className="caption"><a href={d.source} target="_blank" rel="noreferrer">Nguồn: World Bank</a>, cập nhật {dmy(d.lastupdated)}.</p>}
        {d.nguyen_tac_vang && <div data-testid="nguyen-tac-vang"><h3>Nguyên tắc vàng: GDP thực cao hơn lạm phát</h3>
          <p>{goldenSummary(d.nguyen_tac_vang)}</p>
          {d.nguyen_tac_vang.nam.length > 0 && <div className="tablewrap"><table className="fv-table" aria-label="GDP so với CPI theo năm">
            <thead><tr><th scope="col">Năm</th><th scope="col" className="num">GDP thực</th><th scope="col" className="num">CPI bình quân</th>
              <th scope="col" className="num">GDP − CPI</th><th scope="col">Thu nhập thực</th></tr></thead>
            <tbody>{[...d.nguyen_tac_vang.nam].reverse().map((y) => <tr key={y.nam}><th scope="row">{y.nam}</th><td className="num">{pct(y.gdp)}</td>
              <td className="num">{pct(y.cpi)}</td><td className="num">{formatDecimal(y.chenh, 2)} điểm</td>
              <td>{y.bao_mon ? <span className="pill warn">bị bào mòn</span> : "tăng"}</td></tr>)}</tbody></table></div>}
          {d.nguyen_tac_vang.chi_tieu && <p data-testid="nguyen-tac-vang-chi-tieu">{targetRowText(d.nguyen_tac_vang.chi_tieu)}{" "}
            {(d.nguyen_tac_vang.chi_tieu.bao_mon_chi_tieu || d.nguyen_tac_vang.chi_tieu.bao_mon_thuc_te) && <span className="pill warn">bị bào mòn</span>}
            <span className="caption">Nguồn chỉ tiêu: {targetSources(d.nguyen_tac_vang.chi_tieu.nguon_gdp, d.nguyen_tac_vang.chi_tieu.nguon_cpi)}.</span></p>}
          <p className="caption">{d.nguyen_tac_vang.luu_y}</p></div>}
        {d.lam_phat_chi_tieu && <div data-testid="lam-phat-chi-tieu"><h3>Lạm phát bình quân so với chỉ tiêu</h3>
          {d.lam_phat_chi_tieu.nam.length === 0 ? <p className="muted">{d.lam_phat_chi_tieu.ly_do}</p>
            : <ul className="bm-list" aria-label="CPI bình quân từ đầu năm so với chỉ tiêu">{d.lam_phat_chi_tieu.nam.slice(0, 5).map((r) => <li key={r.nam}>
              <strong>{r.nam}</strong>{r.vuot && <> <span className="pill warn">vượt chỉ tiêu</span></>}: {targetText(r)}
              {r.chi_tieu !== null && r.nguon_chi_tieu && <span className="caption"> Chỉ tiêu theo{" "}
                {r.link_chi_tieu ? <a href={r.link_chi_tieu} target="_blank" rel="noreferrer">{r.nguon_chi_tieu}</a> : r.nguon_chi_tieu}
                {r.ngay_chi_tieu ? `, công bố ${dmy(r.ngay_chi_tieu)}` : ""}.</span>}</li>)}</ul>}
          <p className="caption">{d.lam_phat_chi_tieu.luu_y} Nhập chỉ tiêu ở ô bên dưới, chọn “{d.indicators.cpi_target}”.</p></div>}
        <h3>Dự báo và chỉ tiêu đã nhập</h3>
        {d.forecasts.length === 0 ? <p className="muted">Chưa nhập dự báo hay chỉ tiêu nào.</p> : <ul className="bm-list" aria-label="Dự báo GDP và CPI đã nhập">
          {d.forecasts.map((f) => <li key={f.id}>
            <strong>{d.indicators[f.indicator]} {f.year}: {pct(f.value)}</strong> ({f.indicator.endsWith("_target") ? "chỉ tiêu" : "dự báo"}){" "}
            <span className="caption">{f.source_url ? <a href={f.source_url} target="_blank" rel="noreferrer">{f.source_name}</a> : f.source_name}, công bố {dmy(f.published)}</span>
            {(f.indicator === "gdp" || f.indicator === "gdp_target") && <div className="caption">{placeText(f)}</div>}
            {f.indicator === "cpi" && d.cpi_latest && <div className="caption">Lạm phát thực tế mới nhất {pct(d.cpi_latest.value)} (tháng {d.cpi_latest.date.slice(5, 7)}/{d.cpi_latest.date.slice(0, 4)}).</div>}
            <button type="button" className="btn" disabled={busy} onClick={() => drop(f.id)} aria-label={`Xóa ${d.indicators[f.indicator]} ${f.year}`}>Xóa</button>
          </li>)}</ul>}
        <form className="formgrid" aria-label="Nhập dự báo GDP hoặc CPI" onSubmit={(e) => { e.preventDefault(); void add(); }}>
          <label className="field">Chỉ tiêu<select aria-label="Chỉ tiêu dự báo" value={form.indicator} onChange={(e) => setForm({ ...form, indicator: e.target.value as Indicator })}>
            {(Object.keys(d.indicators) as Indicator[]).map((k) => <option key={k} value={k}>{d.indicators[k]}</option>)}</select></label>
          <label className="field">Năm<input aria-label="Năm dự báo" inputMode="numeric" maxLength={4} value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })} /></label>
          <label className="field">Giá trị (%)<input aria-label="Giá trị dự báo" inputMode="decimal" maxLength={8} value={form.value} onChange={(e) => setForm({ ...form, value: e.target.value })} /></label>
          <label className="field">Tên nguồn<input aria-label="Tên nguồn dự báo" maxLength={160} value={form.source_name} onChange={(e) => setForm({ ...form, source_name: e.target.value })} /></label>
          <label className="field">Link nguồn<input aria-label="Link nguồn dự báo" maxLength={490} value={form.source_url} onChange={(e) => setForm({ ...form, source_url: e.target.value })} /></label>
          <label className="field">Ngày công bố<input aria-label="Ngày công bố dự báo" type="date" value={form.published} onChange={(e) => setForm({ ...form, published: e.target.value })} /></label>
          <button type="submit" className="btn" disabled={busy}>Thêm dự báo hoặc chỉ tiêu</button>
        </form>
      </>}
    </section>
  );
}
