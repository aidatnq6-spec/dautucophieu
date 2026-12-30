"use client";
import { useState } from "react";
import { ApiError, api } from "../lib/api";
import { percent } from "../lib/format";
import { NotesButton, Short } from "./chart-notes";

/** One calendar month over the years: rises, the middle change, the years it beat VN-Index of those compared, and the three months from it. */
export type SeasonMonth = { month: number; years: number; up: number; middle: number | null; compared: number; beat: number; span_years: number; span_up: number };
type Read = { symbol: string; seasons: { since: string; to: string; months: SeasonMonth[] } | null };
const my = (ym: string) => ym.split("-").reverse().join("/");
export const ofYears = (n: number, years: number) => (years ? `${n}/${years} năm` : "chưa có");
export const middleText = (v: number | null) => (v === null ? "chưa có" : `${v > 0 ? "+" : ""}${percent(String(v))}`);
export const FEW = 5;  // years under which a count says nothing yet

// Measured 30/12/2026 on 87 of today's VN100 tickers with at least 8 years of each month since 2013 (spec 2026-12-28-song-elliott-design.md); fixed records.
export const SEASON_SHORT = "mùa vụ riêng của từng mã gần như chỉ là may rủi, đừng dùng để chọn lúc mua";

/** Mùa vụ của một mã (Elliott, Bài 21, 30/12/2026): for checking a claim such as "it rises every March", not for choosing when to buy. */
export function Seasons() {
  const [typed, setTyped] = useState("");
  const [read, setRead] = useState<Read | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const clean = typed.trim().toUpperCase(), ready = /^[A-Z0-9]{3,10}$/.test(clean);
  async function look() {
    setBusy(true); setRead(null); setMessage(null);
    try { setRead(await api<Read>(`trend/seasons/${encodeURIComponent(clean)}`)); }
    catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Chưa đọc được giá."); } finally { setBusy(false); }
  }
  const s = read?.seasons;
  return (
    <section className="surface" aria-label="Mùa vụ của một mã">
      <h2>Mùa vụ của một mã</h2>
      <p className="caption">Để kiểm tra lời khuyên kiểu &quot;mã này hay tăng từ tháng 3&quot;. Tra được mọi mã HOSE có trong kho giá dài hạn.</p>
      <Short text={SEASON_SHORT} />
      <form className="actions" onSubmit={(e) => { e.preventDefault(); if (ready && !busy) void look(); }}>
        <label className="field">Mã cần tra<input value={typed} maxLength={10} onChange={(e) => setTyped(e.target.value)} placeholder="FPT" autoCapitalize="characters" /></label>
        <button type="submit" className="btn primary" disabled={!ready || busy}>Tra mùa vụ</button>
      </form>
      {message && <p className="errors" role="alert">{message}</p>}
      {read && !s && <p>Kho giá dài hạn chưa có đủ hai tháng liền nhau của {read.symbol}.</p>}
      {read && s && <>
        <table className="fv-table" aria-label={`Mùa vụ của ${read.symbol}`}>
          <thead><tr><th>Tháng</th><th className="num">Tăng giá</th><th className="num">Hơn VN-Index</th><th className="num">Mức giữa</th><th className="num">Ba tháng từ tháng này, tăng</th></tr></thead>
          <tbody>{s.months.map((m) => <tr key={m.month}><td><strong>Tháng {m.month}</strong></td><td className="num" data-label="Tăng giá">{ofYears(m.up, m.years)}</td>
            <td className="num" data-label="Hơn VN-Index">{ofYears(m.beat, m.compared)}</td><td className="num" data-label="Mức giữa">{middleText(m.middle)}</td>
            <td className="num" data-label="Ba tháng từ tháng này, tăng">{ofYears(m.span_up, m.span_years)}</td></tr>)}</tbody>
        </table>
        <p className="caption">{read.symbol} từ {my(s.since)} đến {my(s.to)}, giá đóng cửa đã điều chỉnh, tính từ cuối tháng trước đến cuối tháng này; tháng đang chạy chưa tính.
          {s.months.some((m) => m.years < FEW) && ` Có tháng dưới ${FEW} năm số liệu, quá ít để nói gì.`} Không phải tín hiệu mua bán.</p>
      </>}
      <NotesButton>
        <p>Đo trên 87 mã VN100 hiện nay có từ 8 năm số liệu, từ 2013: tháng tăng nhiều nhất của một mã tăng ở 76% số năm. Xáo trộn các tháng trong từng năm thì tháng tốt nhất cũng tăng ở 74% số năm, vì chọn tháng cao nhất trong 12 tháng thì lúc nào cũng thấy một tháng đẹp.</p>
        <p>Tháng hơn VN-Index nhiều nhất trong quá khứ, về sau chỉ hơn VN-Index ở 51% đến 56% số năm (năm cách chia, từ 2018 đến 2022).</p>
        <p>Ví dụ của bài: DRC được nói hay tăng từ tháng 3 và tháng 9. Từ 2013, ba tháng từ tháng 3 tăng 5/14 năm, ba tháng từ tháng 9 tăng 4/14 năm.</p>
        <p>Mức giữa là mức thay đổi đứng giữa các năm. Tháng mà cuối tháng trước không có giá thì không tính.</p>
      </NotesButton>
    </section>
  );
}
