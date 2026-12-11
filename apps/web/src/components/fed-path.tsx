"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

type Year = { year: number; median: string | null; previous: string | null; low: string | null; high: string | null; steps: number | null;
  gdp: string | null; pce: string | null; core_pce: string | null; unemployment: string | null };
type Data = { status: "missing" } | {
  status?: undefined; date: string; previous_date: string | null; source: string; updated_on: string | null;
  target: { date: string; lower: string; upper: string; mid: string } | null; effr: { date: string; value: string } | null;
  years: Year[]; longer_run: { median: string | null; previous: string | null };
};

export function dayText(iso: string): string {
  return `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
}

/** The plain count of 0.25-point moves from today's range to a year's median: "+2 lần tăng 0,25", "giữ nguyên", "−1 lần giảm 0,25". */
export function stepsText(steps: number | null): string {
  if (steps === null) return "—";
  if (steps === 0) return "giữ nguyên";
  return steps > 0 ? `${steps} lần tăng 0,25` : `${-steps} lần giảm 0,25`;
}

const pct = (v: string | null) => (v === null ? "—" : `${formatDecimal(v, 1)}%`);

/** Lộ trình Fed dự kiến (spec 2026-12-11): the FOMC's projections, the round before, today's range and EFFR. */
export function FedPath() {
  const [d, setD] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Data>("macro/fed-path").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  return (
    <section className="surface" aria-label="Lộ trình Fed dự kiến">
      <h2>Lộ trình Fed dự kiến (dot plot)</h2>
      <p className="caption">Trung vị dự báo lãi suất cuối mỗi năm của các thành viên FOMC và dự báo GDP, lạm phát PCE, thất nghiệp đi kèm
        (Summary of Economic Projections, qua FRED; kỳ trước qua ALFRED). Cột quy đổi là (trung vị − điểm giữa biên độ hiện hành) / 0,25,
        làm tròn: chỉ là quy đổi, không phải dự báo của ứng dụng.</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d?.status === "missing" && <p className="muted">Chưa đọc được dự báo (lượt chạy hằng ngày sẽ đọc).</p>}
      {d && d.status !== "missing" && <>
        <p data-testid="fed-now">
          {d.target ? <>Biên độ mục tiêu hiện hành <strong>{formatDecimal(d.target.lower, 2)}–{formatDecimal(d.target.upper, 2)}%</strong> (từ {dayText(d.target.date)})</>
            : "Chưa đọc được biên độ mục tiêu"}
          {d.effr ? <>; lãi suất qua đêm thực tế (EFFR) {formatDecimal(d.effr.value, 2)}% ngày {dayText(d.effr.date)}.</> : "; chưa có EFFR."}
        </p>
        <div className="tablewrap">
          <table className="pb-table" aria-label="Dự báo của FOMC theo năm">
            <caption className="caption">Kỳ dự báo {dayText(d.date)}{d.previous_date ? `, so với kỳ ${dayText(d.previous_date)}` : " (chưa có kỳ trước)"}</caption>
            <thead><tr><th>Năm</th><th>Lãi suất cuối năm</th><th>Kỳ trước</th><th>Thấp–cao</th><th>So với hiện hành</th>
              <th>GDP</th><th>PCE</th><th>PCE lõi</th><th>Thất nghiệp</th></tr></thead>
            <tbody>
              {d.years.map((y) => (
                <tr key={y.year}><td>{y.year}</td><td><strong>{pct(y.median)}</strong></td><td>{pct(y.previous)}</td>
                  <td>{y.low && y.high ? `${formatDecimal(y.low, 1)}–${formatDecimal(y.high, 1)}%` : "—"}</td><td>{stepsText(y.steps)}</td>
                  <td>{pct(y.gdp)}</td><td>{pct(y.pce)}</td><td>{pct(y.core_pce)}</td><td>{pct(y.unemployment)}</td></tr>))}
              <tr><td>Dài hạn</td><td><strong>{pct(d.longer_run.median)}</strong></td><td>{pct(d.longer_run.previous)}</td>
                <td colSpan={6} className="muted">—</td></tr>
            </tbody>
          </table>
        </div>
        <p className="caption"><a href={d.source} target="_blank" rel="noreferrer">Nguồn: FRED</a>
          {d.updated_on ? ` · đọc ngày ${dayText(d.updated_on)}` : ""}. Fed công bố dự báo mới sau các kỳ họp tháng 3, 6, 9 và 12;
          ứng dụng nhắc qua Telegram khi có kỳ mới.</p>
      </>}
    </section>
  );
}
