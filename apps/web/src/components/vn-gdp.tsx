"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDecimal } from "../lib/format";

type Year = { year: number; value: string };
type Indicator = "gdp" | "cpi";
type Forecast = { id: string; indicator: Indicator; year: number; value: string; source_name: string; source_url: string | null; published: string;
  rank?: number; of?: number; highest_since?: Year | null; first?: number | null };
type Data = { version: number; latest: (Year & { rank: number; of: number; since: number }) | null; highest: Year | null; recent: Year[];
  forecasts: Forecast[]; lastupdated: string | null; updated_on: string | null; errors: string[]; source: string;
  indicators: Record<Indicator, string>; cpi_latest: { date: string; value: string } | null };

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
    <section className="surface" aria-label="Tăng trưởng GDP Việt Nam">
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
        <h3>Dự báo đã nhập</h3>
        {d.forecasts.length === 0 ? <p className="muted">Chưa nhập dự báo nào.</p> : <ul className="bm-list" aria-label="Dự báo GDP và CPI đã nhập">
          {d.forecasts.map((f) => <li key={f.id}>
            <strong>{d.indicators[f.indicator]} {f.year}: {pct(f.value)}</strong> (dự báo){" "}
            <span className="caption">{f.source_url ? <a href={f.source_url} target="_blank" rel="noreferrer">{f.source_name}</a> : f.source_name}, công bố {dmy(f.published)}</span>
            {f.indicator === "gdp" && <div className="caption">{placeText(f)}</div>}
            {f.indicator === "cpi" && d.cpi_latest && <div className="caption">Lạm phát thực tế mới nhất {pct(d.cpi_latest.value)} (tháng {d.cpi_latest.date.slice(5, 7)}/{d.cpi_latest.date.slice(0, 4)}).</div>}
            <button type="button" className="btn" disabled={busy} onClick={() => drop(f.id)} aria-label={`Xóa dự báo ${d.indicators[f.indicator]} ${f.year}`}>Xóa</button>
          </li>)}</ul>}
        <form className="formgrid" aria-label="Nhập dự báo GDP hoặc CPI" onSubmit={(e) => { e.preventDefault(); void add(); }}>
          <label className="field">Chỉ tiêu<select aria-label="Chỉ tiêu dự báo" value={form.indicator} onChange={(e) => setForm({ ...form, indicator: e.target.value as Indicator })}>
            {(Object.keys(d.indicators) as Indicator[]).map((k) => <option key={k} value={k}>{d.indicators[k]}</option>)}</select></label>
          <label className="field">Năm<input aria-label="Năm dự báo" inputMode="numeric" maxLength={4} value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })} /></label>
          <label className="field">Giá trị (%)<input aria-label="Giá trị dự báo" inputMode="decimal" maxLength={8} value={form.value} onChange={(e) => setForm({ ...form, value: e.target.value })} /></label>
          <label className="field">Tên nguồn<input aria-label="Tên nguồn dự báo" maxLength={160} value={form.source_name} onChange={(e) => setForm({ ...form, source_name: e.target.value })} /></label>
          <label className="field">Link nguồn<input aria-label="Link nguồn dự báo" maxLength={490} value={form.source_url} onChange={(e) => setForm({ ...form, source_url: e.target.value })} /></label>
          <label className="field">Ngày công bố<input aria-label="Ngày công bố dự báo" type="date" value={form.published} onChange={(e) => setForm({ ...form, published: e.target.value })} /></label>
          <button type="submit" className="btn" disabled={busy}>Thêm dự báo</button>
        </form>
      </>}
    </section>
  );
}
