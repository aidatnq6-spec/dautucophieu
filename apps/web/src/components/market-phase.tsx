"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

type Band = "dip" | "correction" | "bear";
type Data = { status: "missing" } | {
  status?: undefined; date: string; year: { base_date: string; base: string; date: string; close: string; change: string } | null;
  peak: { date: string; close: string }; now: string; deepest: { date: string; close: string; depth: string }; band: Band;
  rates: { basis: "vietnam" | "us_reference" | null; phase: "up" | "down" | "flat" | null };
};

const dmy = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const points = (v: string) => formatDecimal(v, 2);
export const BAND: Record<Band, string> = {
  dip: "nhịp giảm (dưới 10%)", correction: "vùng điều chỉnh (10% đến dưới 20%)", bear: "vùng thị trường giá xuống (từ 20%)",
};

/** "−6,97%" from a ratio such as "-0.0697". */
export function ratioText(r: string): string {
  return `${formatDecimal(String(Number(r) * 100), 2)}%`;
}

/** What the rate direction says next to the fall, worded as a reading of the data, never as a verdict. */
export function ratesText(rates: Extract<Data, { band: Band }>["rates"]): string {
  if (!rates.phase) return "Chưa đủ 6 tháng số liệu lãi suất để xem chiều chính sách.";
  if (rates.basis === "us_reference") {  // a reference only: the US direction says nothing about Vietnam's policy turning
    const us = { up: "đang tăng", down: "đang giảm", flat: "đi ngang" }[rates.phase];
    return `Chưa đủ 6 tháng số liệu lãi suất Việt Nam để xem chiều chính sách trong nước. Tham chiếu: lãi suất Mỹ ${us} trong 6 tháng qua.`;
  }
  const who = "Lãi suất Việt Nam";
  if (rates.phase === "up") return `${who} đang tăng trong 6 tháng qua: chiều lãi suất đã đổi sang thắt chặt, là dấu hiệu cần xem kỹ khả năng đảo chiều.`;
  if (rates.phase === "down") return `${who} đang giảm trong 6 tháng qua: chiều lãi suất vẫn nới lỏng, chưa có dấu hiệu chính sách đảo chiều theo thước đo này.`;
  return `${who} đi ngang trong 6 tháng qua: chưa có dấu hiệu chính sách đảo chiều theo thước đo này.`;
}

/** Điều chỉnh hay đảo chiều (spec 2026-12-11): VN-Index's fall from its peak of the past year beside the six-month rate direction. */
export function MarketPhase() {
  const [d, setD] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Data>("macro/phase").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  return (
    <section className="surface" aria-label="Điều chỉnh hay đảo chiều">
      <h2>Điều chỉnh hay đảo chiều?</h2>
      <p className="caption">Đặt mức giảm của VN-Index cạnh chiều lãi suất 6 tháng (Mốc chu kỳ lãi suất). Điều chỉnh là giảm giá trong khi chính sách
        vĩ mô chưa đổi hướng; đảo chiều là khi chính sách đổi hẳn từ nới lỏng sang thắt chặt. Vùng giảm theo quy ước chung của thị trường.
        Ứng dụng chỉ mô tả số liệu, không kết luận và không khuyến nghị mua bán.</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d?.status === "missing" && <p className="muted">Chưa có giá đóng cửa VN-Index.</p>}
      {d && d.status !== "missing" && <ul className="bm-list" data-testid="market-phase">
        <li>{d.year ? <>Từ đầu năm: <strong>{ratioText(d.year.change)}</strong> <span className="caption">({points(d.year.base)} ngày {dmy(d.year.base_date)}
          → {points(d.year.close)} ngày {dmy(d.year.date)})</span></> : <span className="muted">Chưa có giá đóng cửa cuối năm trước để tính từ đầu năm.</span>}</li>
        <li>Đỉnh trong 1 năm: {points(d.peak.close)} ngày {dmy(d.peak.date)}; hiện cách đỉnh <strong>{ratioText(d.now)}</strong>.</li>
        <li>Giảm sâu nhất từ đỉnh: <strong>{ratioText(d.deepest.depth)}</strong> ({points(d.deepest.close)} ngày {dmy(d.deepest.date)}), thuộc {BAND[d.band]}.</li>
        <li>{ratesText(d.rates)}</li>
      </ul>}
    </section>
  );
}
