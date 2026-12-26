"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatVnd } from "../lib/format";

export type InvestYear = { year: number; months: number; missing: string[]; income: string; put_in: string; accumulation: string; rate: string | null; change: string | null;
  met: boolean | null; running: boolean };
type View = { years: InvestYear[]; reason: string | null };

const REASON: Record<string, string> = { no_cashflow: "chưa nhập Thu chi hằng tháng", no_ledger: "sổ giao dịch chưa có giao dịch nào",
  no_months: "chưa có tháng nào đã xong có Thu chi kể từ khi có sổ giao dịch" };
const one = (v: string) => (Number(v) * 100).toFixed(1).replace(".", ",");

/** The change against the year before, in points, and whether it reaches the lesson's one point. */
export function changeText(y: InvestYear): string {
  if (y.change === null) return "chưa có năm liền trước để so";
  const x = Number(y.change), points = (Math.abs(x) * 100).toFixed(2).replace(".", ",");
  const move = points === "0,00" ? "không đổi" : `${x > 0 ? "tăng" : "giảm"} ${points} điểm`;
  return `${move}, ${y.met ? "đạt" : "chưa đạt"} mốc tăng ít nhất 1 điểm`;
}

/** Gia tốc đầu tư (26/12/2026): the share of income really put into investing each year. */
export function InvestRate() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("invest-rate").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  return (
    <section className="surface" aria-label="Gia tốc đầu tư">
      <h2>Gia tốc đầu tư</h2>
      <p className="caption">Bao nhiêu phần trăm thu nhập của năm thật sự được đưa vào đầu tư. Khác tỷ lệ tiết kiệm: tiền chưa tiêu mà chưa đầu tư thì không tính. Tài liệu Wealth
        Intelligence đặt mốc tăng ít nhất 1 điểm phần trăm mỗi năm.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted" role="status">Đang tải…</p>}
      {view?.reason && <p className="notice">Chưa tính được: {REASON[view.reason] ?? view.reason}.</p>}
      {view && view.years.length > 0 && <>
        <table className="fv-table" aria-label="Gia tốc đầu tư theo năm">
          <thead><tr><th>Năm</th><th className="num">Đưa vào đầu tư</th><th className="num">Thu nhập</th><th className="num">Gia tốc</th><th>So với năm trước</th></tr></thead>
          <tbody>{view.years.map((y) => <tr key={y.year}><td data-label="Năm">{y.year} <span className="caption">({y.months} tháng{y.running ? ", đang chạy" : ""})</span></td>
            <td data-label="Đưa vào đầu tư" className="num">{formatVnd(y.put_in)}{Number(y.accumulation) > 0 && <span className="caption"> (tích sản {formatVnd(y.accumulation)})</span>}</td><td data-label="Thu nhập" className="num">{formatVnd(y.income)}</td>
            <td data-label="Gia tốc" className="num">{y.rate === null ? "chưa có thu nhập" : `${one(y.rate)}%`}</td><td data-label="So với năm trước">{changeText(y)}</td></tr>)}</tbody>
        </table>
        {view.years.filter((y) => y.missing.length > 0).map((y) => <p key={y.year} className="notice">Năm {y.year} chưa có Thu chi các tháng {y.missing.map((m) => Number(m.slice(5))).join(", ")}: những tháng này
          không tính ở cả tiền đầu tư lẫn thu nhập.</p>)}
        <p className="caption">Tiền đưa vào đầu tư là nộp trừ rút của sổ giao dịch, cộng các lần mua ở Kế hoạch tích sản, kể từ tháng đầu của sổ. Tiền gửi ngân hàng và nhà đất không tính vì
          Sổ tài sản không ghi ngày nộp. Khoản nộp đầu tiên có thể là tiền dành dụm từ trước, không phải thu nhập của năm đó.</p>
      </>}
    </section>
  );
}
