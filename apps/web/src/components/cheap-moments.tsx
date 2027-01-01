"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Change = { change: string; tickers: number; up: number } | null;
type Pair = { all: Change; ex_vin: Change };
export type Moment = { now: boolean; date: string; close: string; high_date: string; fall: string; pe: string | null; pb: string | null;
  month_pe: { month: string; all: string | null; ex_vin: string | null }; quarter: string; before: Pair; after: Pair | null };
type UnderRow = { symbol: string; price: string; date: string; low: string; gap: string; profit_then: string; profit_now: string; profit_change: string };
export type CheapView = { rows: Moment[]; under: { year: number; compared: number; under: number; then: string; now: string; rows: UnderRow[] } | null; reason: string | null; joined_out?: number };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const quarter = (q: string) => `quý ${q.slice(-1)}/${q.slice(0, 4)}`;
const signed = (v: string) => (Number(v) > 0 ? `+${formatRatio(v, 1)}` : formatRatio(v, 1));
const tone = (v: string) => (Number(v) > 0 ? "positive" : Number(v) < 0 ? "negative" : "");
const bn = (v: string) => `${Math.round(Number(v) / 1e9).toLocaleString("vi-VN")} tỷ`;

/** What the past lows say about "profits are still growing": counted from the rows, nothing typed in. */
export function cheapLead(rows: Moment[]): string | null {
  const now = rows.find((r) => r.now), past = rows.filter((r) => !r.now && r.before.all && r.after?.all);
  if (!now?.before.all || !past.length) return null;
  const grew = past.filter((r) => Number(r.before.all!.change) > 0);
  const fell = grew.filter((r) => Number(r.after!.all!.change) < 0);
  const today = `Lợi nhuận 4 quý đã công bố đang ${Number(now.before.all.change) >= 0 ? "tăng" : "giảm"} ${formatRatio(now.before.all.change.replace("-", ""), 1)}.`;
  if (!grew.length) return `${today} Ở ${past.length} lần giảm sâu trước, lợi nhuận đã công bố lúc đó đều không tăng.`;
  return `${today} Ở ${grew.length}/${past.length} lần giảm sâu trước, lợi nhuận đã công bố lúc đó cũng đang tăng, và ${fell.length} trong ${grew.length} lần ấy lợi nhuận 4 quý kế tiếp giảm.`;
}

/** The P/E without Vingroup against the same figure at the earlier lows. */
export function exVinText(rows: Moment[]): string | null {
  const now = rows.find((r) => r.now)?.month_pe.ex_vin, past = rows.filter((r) => !r.now && r.month_pe.ex_vin);
  if (!now || !past.length) return null;
  const lower = past.filter((r) => Number(now) < Number(r.month_pe.ex_vin)).length;
  return `Bỏ nhóm Vingroup, P/E là ${formatDecimal(now, 2)}, ${lower === past.length ? `thấp hơn cả ${past.length} lần trước` : lower === 0 ? `không thấp hơn lần nào trong ${past.length} lần trước` : `thấp hơn ${lower} trong ${past.length} lần trước`}.`;
}

function Profit({ value }: { value: Pair | null }) {
  const one = (c: Change) => (c ? <span className={tone(c.change)}>{signed(c.change)}</span> : <span className="muted">thiếu</span>);
  return value ? <>{one(value.all)}<div className="caption">trừ Vingroup {one(value.ex_vin)}</div></> : <span className="muted">chưa có</span>;
}

/** Rẻ như 2022, nhưng khác gì? (26/12/2026): today beside VN-Index's earlier falls of 20% or more. */
export function CheapMoments() {
  const [view, setView] = useState<CheapView | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<CheapView>("history-stats/cheap").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const lead = view && cheapLead(view.rows), ex = view && exVinText(view.rows), under = view?.under;
  return (
    <section className="surface" aria-label="Rẻ như 2022, nhưng khác gì">
      <h2>Rẻ như 2022, nhưng khác gì?</h2>
      <p className="caption">Hôm nay đặt cạnh các lần VN-Index giảm từ 20% trở lên so với mức cao nhất 12 tháng, từ năm 2013. P/E chia cho lợi nhuận <strong>đã công bố</strong>, nên cần xem thêm lợi nhuận
        sau đó ra sao.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {view?.reason && <p className="notice">Chưa có lịch sử VN-Index.</p>}
      {view && !view.reason && <>
        {lead && <p data-testid="cm-lead"><strong>{lead}</strong></p>}
        {ex && <p data-testid="cm-exvin">{ex}</p>}
        <table className="fv-table" aria-label="Hôm nay và các lần giảm sâu trước">
          <thead><tr><th>Phiên thấp nhất</th><th className="num">Giảm từ đỉnh</th><th className="num">P/E</th><th className="num">P/B</th><th className="num">P/E cuối tháng, trừ Vingroup</th>
            <th className="num">Lợi nhuận lúc đó</th><th className="num">Lợi nhuận 4 quý sau</th></tr></thead>
          <tbody>{view.rows.map((r) => <tr key={r.date}>
            <td data-label="Phiên thấp nhất">{r.now ? <strong>Hôm nay</strong> : dmy(r.date)}<div className="caption">{r.now ? `phiên ${dmy(r.date)}, ` : ""}VN-Index {formatDecimal(r.close, 0)}</div></td>
            <td data-label="Giảm từ đỉnh" className="num negative">{formatRatio(r.fall, 1)}<div className="caption">đỉnh {dmy(r.high_date)}</div></td>
            <td data-label="P/E" className="num">{r.pe ? formatDecimal(r.pe, 2) : "thiếu"}</td><td data-label="P/B" className="num">{r.pb ? formatDecimal(r.pb, 2) : "thiếu"}</td>
            <td data-label="P/E cuối tháng, trừ Vingroup" className="num">{r.month_pe.ex_vin ? formatDecimal(r.month_pe.ex_vin, 2) : "thiếu"}
              <div className="caption">cả sàn {r.month_pe.all ? formatDecimal(r.month_pe.all, 2) : "thiếu"}, {r.month_pe.month.split("-").reverse().join("/")}</div></td>
            <td data-label="Lợi nhuận lúc đó" className="num"><Profit value={r.before} /><div className="caption">đến {quarter(r.quarter)}</div></td>
            <td data-label="Lợi nhuận 4 quý sau" className="num"><Profit value={r.after} /></td></tr>)}</tbody>
        </table>
        {!view.rows.some((r) => !r.now) && <p className="notice">Kho chưa có lần nào VN-Index giảm từ 20% để so.</p>}
        <p className="caption">Lợi nhuận: lợi nhuận sau thuế của cổ đông công ty mẹ trong 4 quý so với 4 quý liền trước, cộng các mã HOSE có đủ 8 quý; mã đã hủy niêm yết không còn trong kho.{view.joined_out ? ` Bỏ ${view.joined_out} mã vào HOSE từ 28/12/2026, để mọi cột so cùng nhóm mã.` : ""} P/E, P/B: VNDirect.
          P/E cuối tháng trừ Vingroup (VIC, VHM, VRE, VPL) là số tự tính, nên đi kèm số cả sàn tính cùng cách.</p>
        {under && <details>
          <summary>{under.under}/{under.compared} mã có giá thấp hơn mức thấp nhất năm {under.year}; {under.rows.length} mã trong đó có lợi nhuận cao hơn lúc đó</summary>
          <table className="fv-table" aria-label={`Mã rẻ hơn đáy ${under.year} mà lợi nhuận cao hơn`}>
            <thead><tr><th>Mã</th><th className="num">Giá</th><th className="num">Thấp nhất {under.year}</th><th className="num">So với đáy</th><th className="num">Lợi nhuận 4 quý</th><th className="num">Đổi</th></tr></thead>
            <tbody>{under.rows.map((r) => <tr key={r.symbol}><td data-label="Mã"><Link href={`/research/${r.symbol}`}>{r.symbol}</Link></td>
              <td data-label="Giá" className="num">{formatDecimal(r.price, 2)}<div className="caption">{dmy(r.date)}</div></td><td data-label={`Thấp nhất ${under.year}`} className="num">{formatDecimal(r.low, 2)}</td>
              <td data-label="So với đáy" className="num negative">{formatRatio(r.gap, 1)}</td><td data-label="Lợi nhuận 4 quý" className="num">{bn(r.profit_then)} → {bn(r.profit_now)}</td>
              <td data-label="Đổi" className="num positive">{signed(r.profit_change)}</td></tr>)}</tbody>
          </table>
          <p className="caption">Giá nghìn đồng, đã điều chỉnh cổ tức và chia tách. Lợi nhuận 4 quý đến {quarter(under.then)} và đến {quarter(under.now)}, chưa tính số cổ phiếu phát hành thêm và khoản lãi một lần.
            Đây là danh sách để đọc thêm, không phải gợi ý mua.</p>
        </details>}
        <p className="caption">Rất ít lần để so, nên đây là mô tả quá khứ, không phải dự báo hay khuyến nghị.</p>
      </>}
    </section>
  );
}
