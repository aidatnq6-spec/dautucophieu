"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDay } from "../lib/format";

// Sổ ESOP nhập tay (owner, 13/12/2026; Behind the Numbers buổi 2): ESOP shares sold below the market are pay that VAS keeps out of the
// income statement. The owner enters each issue; the market price left blank is VNDirect's unadjusted close of the day.
export type EsopEntry = { year: string; date: string; shares: string; price: string; market_price: string | null; market_source: string | null;
  source: string };
export type EsopYear = { year: string; shares: string; cost: string | null; profit: string | null; after: string | null; share: string | null;
  missing: string | null };
// Gợi ý đợt ESOP từ tin công bố (13/12/2026): VNDirect news whose title names an ESOP issue; titles only, no figure taken from them.
export type NewsKind = "ket_qua" | "thong_bao" | "nghi_quyet" | "khac";
export const NEWS_KIND: Record<NewsKind, string> = { ket_qua: "Kết quả phát hành", thong_bao: "Thông báo phát hành", nghi_quyet: "Nghị quyết", khac: "Tin khác" };
export type EsopNews = { id: string; ngay: string; tieu_de: string; kind: NewsKind; url: string | null; tep: string | null };
// loai "chua_ket_qua" (14/12/2026): a year with an ESOP resolution or notice but no result report seen, that year or the next.
export type EsopHint = { nam: string; tin: string[]; loai?: "ket_qua" | "chua_ket_qua" };
type View = { symbol: string; version: number; entries: EsopEntry[]; years: EsopYear[]; news?: { lay_luc: string | null; tin: EsopNews[] };
  hints?: EsopHint[] };
const vnDate = (d: string) => d.split("-").reverse().join("/");

/** A year to enter: it has a result report on VNDirect (the first one's date) but no issue in the book. */
export function hintText(h: EsopHint, news: EsopNews[]): string {
  const first = news.find((n) => n.id === h.tin[0]);
  const on = first ? ` ngày ${vnDate(first.ngay)}` : "";
  if (h.loai === "chua_ket_qua") {
    return `Năm ${h.nam}: có nghị quyết hoặc thông báo phát hành ESOP${on} trên VNDirect nhưng chưa thấy báo cáo kết quả phát hành; `
      + "sổ chưa có đợt nào của năm này. Xem văn bản gốc để biết đợt đã phát hành chưa.";
  }
  return `Năm ${h.nam}: có báo cáo kết quả phát hành ESOP${on} trên VNDirect nhưng sổ chưa có đợt nào của năm này.`;
}
export type Draft = { year: string; date: string; shares: string; price: string; market_price: string; market_source: string | null; source: string };

const FETCHED = "VNDirect, giá đóng cửa chưa điều chỉnh";
const SHARE = 0.1; // Chất lượng báo cáo flags the year from 10% of its profit (owner, 13/12/2026)
const EMPTY: Draft = { year: "", date: "", shares: "", price: "", market_price: "", market_source: null, source: "" };
const vnd = (v: string) => Number(v).toLocaleString("vi-VN", { maximumFractionDigits: 0 });

/** A sum in đồng in tỷ, or in triệu below one tỷ. */
export function money(v: string): string {
  const n = Number(v);
  return Math.abs(n) >= 1e9 ? `${(n / 1e9).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} tỷ`
    : `${(n / 1e6).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} triệu`;
}

/** The year's ESOP cost against its profit after tax, or what is missing. */
export function yearText(y: EsopYear): string {
  if (y.cost === null) return y.missing ?? "";
  const parts = [`Chi phí ESOP ${money(y.cost)}${y.share !== null && y.profit !== null
    ? ` = ${(Number(y.share) * 100).toLocaleString("vi-VN", { maximumFractionDigits: 1 })}% LNST ${money(y.profit)}` : ""}`];
  if (y.after !== null) parts.push(`LNST nếu ghi vào chi phí ${money(y.after)}`);
  if (y.missing) parts.push(y.missing);
  return parts.join("; ");
}

/** An issue to edit: a price VNDirect gave is left blank so a changed date reads the price again; one typed by hand stays. */
export function draftOf(e: EsopEntry): Draft {
  const fetched = e.market_source === FETCHED;
  return { year: e.year, date: e.date, shares: e.shares, price: e.price, market_price: fetched ? "" : e.market_price ?? "",
    market_source: fetched ? null : e.market_source, source: e.source };
}

/** The whole book to save: the edited issue replaced (index), or the draft added (null). */
export function nextEntries(entries: EsopEntry[], index: number | null, d: Draft): EsopEntry[] {
  const market = d.market_price.trim().replace(/\./g, "");
  const entry: EsopEntry = { year: d.year.trim(), date: d.date.trim(), shares: d.shares.trim().replace(/\./g, ""), price: d.price.trim().replace(/\./g, ""),
    market_price: market || null, market_source: market ? d.market_source : null, source: d.source };
  return index === null ? [...entries, entry] : entries.map((e, i) => (i === index ? entry : e));
}

export function EsopBook({ symbol }: { symbol: string }) {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState<Draft>({ ...EMPTY });
  const [editing, setEditing] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api<View>(`esop/${symbol}`).then(setView, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, [symbol]);
  if (!view) return error ? <section className="surface" aria-label="Sổ ESOP"><h2>Sổ ESOP</h2><p className="muted">{error}</p></section> : null;

  async function save(entries: EsopEntry[]) {
    setBusy(true); setError(null);
    try {
      setView(await api<View>(`esop/${symbol}`, { method: "PUT", body: { entries, expected_version: view!.version, request_id: requestId() } }));
      setDraft({ ...EMPTY }); setEditing(null);
    } catch (e) { setError(e instanceof ApiError ? e.failure.message : "Không lưu được."); } finally { setBusy(false); }
  }
  const set = (patch: Partial<Draft>) => setDraft({ ...draft, ...patch });

  return (
    <section className="surface" aria-label="Sổ ESOP">
      <h2>Sổ ESOP</h2>
      <p className="caption">Chép từng đợt phát hành cổ phiếu cho người lao động từ nghị quyết hoặc báo cáo kết quả phát hành (kèm nguồn). Chi phí ESOP = số cổ
        phiếu × (thị giá ngày phát hành − giá phát hành): chuẩn mực Việt Nam không ghi khoản này vào chi phí, IFRS 2 thì có. Để trống thị giá thì phần mềm lấy giá
        đóng cửa chưa điều chỉnh của VNDirect đúng ngày đó (ngày không có phiên thì báo, không lấy ngày gần nhất). Năm nào chi phí từ 10% LNST thì Chất lượng báo cáo
        bật dấu hiệu ở bước Động cơ. Số do bạn nhập; lưu trên máy, không gửi đi đâu.</p>
      {(view.hints ?? []).length > 0 && <div className="notice" role="status">{view.hints!.map((h) => <p key={h.nam}>{hintText(h, view.news?.tin ?? [])}
        {" "}Chép số cổ phiếu, giá phát hành và ngày từ báo cáo đó vào sổ.</p>)}</div>}
      {view.years.length > 0 && <ul className="quality-list" aria-label={`Chi phí ESOP theo năm của ${symbol}`}>{view.years.map((y) => (
        <li key={y.year}><strong>Năm {y.year}</strong>{y.share !== null && Number(y.share) >= SHARE && <> <span className="pill warn">từ 10% LNST</span></>}
          <span className="caption"> — {vnd(y.shares)} cổ phiếu. {yearText(y)}</span></li>))}</ul>}
      {view.entries.length > 0 && <div className="tablewrap"><table className="fv-table" aria-label={`Các đợt ESOP của ${symbol}`}>
        <thead><tr><th>Năm</th><th>Ngày</th><th className="num">Số cổ phiếu</th><th className="num">Giá phát hành</th><th className="num">Thị giá</th>
          <th>Nguồn</th><th /></tr></thead>
        <tbody>{view.entries.map((e, i) => (
          <tr key={`${e.date}-${i}`}>
            <td data-label="Năm">{e.year}</td><td data-label="Ngày">{formatDay(e.date)}</td><td data-label="Số cổ phiếu" className="num">{vnd(e.shares)}</td>
            <td data-label="Giá phát hành" className="num">{vnd(e.price)}</td>
            <td data-label="Thị giá" className="num">{e.market_price ? vnd(e.market_price) : "—"}<div className="caption">{e.market_source}</div></td>
            <td data-label="Nguồn">{e.source}</td>
            <td><button type="button" className="btn text" disabled={busy} onClick={() => { setDraft(draftOf(e)); setEditing(i); }}>Sửa</button>{" "}
              <button type="button" className="btn text" disabled={busy} onClick={() => save(view.entries.filter((_, k) => k !== i))}>Xóa</button></td>
          </tr>))}</tbody>
      </table></div>}
      {(view.news?.tin ?? []).length > 0 && <details>
        <summary>Tin công bố nhắc ESOP trên VNDirect ({view.news!.tin.length}, 3 năm gần nhất{view.news!.lay_luc ? `, lấy lúc ${vnDate(view.news!.lay_luc.slice(0, 10))}` : ""})</summary>
        <ul className="quality-list" aria-label={`Tin ESOP của ${symbol}`}>{view.news!.tin.map((n) => (
          <li key={n.id}>{vnDate(n.ngay)} <span className={`pill${n.kind === "ket_qua" ? " warn" : ""}`}>{NEWS_KIND[n.kind]}</span>{" "}
            {n.url ? <a href={n.url} target="_blank" rel="noreferrer">{n.tieu_de}</a> : n.tieu_de}
            {n.tep && <> · <a href={n.tep} target="_blank" rel="noreferrer">Tệp đính kèm</a></>}</li>))}</ul>
        <p className="caption">Chỉ lấy tiêu đề tin; số liệu bạn chép từ văn bản gốc.</p>
      </details>}
      <form className="formgrid" aria-label="Nhập đợt ESOP" onSubmit={(ev) => { ev.preventDefault(); save(nextEntries(view.entries, editing, draft)); }}>
        <label className="field">Năm tài chính<input value={draft.year} onChange={(e) => set({ year: e.target.value })} placeholder="2024" inputMode="numeric" /></label>
        <label className="field">Ngày phát hành<input type="date" value={draft.date} onChange={(e) => set({ date: e.target.value })} /></label>
        <label className="field">Số cổ phiếu<input value={draft.shares} onChange={(e) => set({ shares: e.target.value })} inputMode="numeric" /></label>
        <label className="field">Giá phát hành (đồng)<input value={draft.price} onChange={(e) => set({ price: e.target.value })} inputMode="numeric" placeholder="10000" /></label>
        <label className="field">Thị giá (đồng, để trống để lấy VNDirect)<input value={draft.market_price}
          onChange={(e) => set({ market_price: e.target.value, market_source: null })} inputMode="numeric" /></label>
        <label className="field">Nguồn<input value={draft.source} onChange={(e) => set({ source: e.target.value })} placeholder="Nghị quyết HĐQT số…, trang…" /></label>
        <div><button type="submit" className="btn primary" disabled={busy}>{editing === null ? "Thêm đợt" : "Lưu đợt"}</button>
          {editing !== null && <> <button type="button" className="btn text" onClick={() => { setDraft({ ...EMPTY }); setEditing(null); }}>Hủy</button></>}</div>
      </form>
      {error && <p className="notice" role="alert">{error}</p>}
    </section>
  );
}
