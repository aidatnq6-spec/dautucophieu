"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatVnd } from "../lib/format";

export type HalfReviewOk = { status: "ok"; from: string; to: string; months: string[]; rate: string; rate_from: "goal" | "deposit_12m"; start: string; end: string; planned_end: string;
  gap: string; put_in: string; planned_put_in: string | null; parts: { market: string; own: string; contribution: string | null }; verdict: "on_track" | "goal" | "habits";
  savings: { rate: string | null; goal: string | null; months: number; missing: string[] }; inflation: { assumed: string | null; latest: string | null; date: string | null } };
type Missing = { status: "missing"; reason: string; symbols?: string[] };

const dmy = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const signed = (v: string) => `${Number(v) > 0 ? "+" : ""}${formatVnd(v)}`;
const pct = (share: string) => `${(Number(share) * 100).toFixed(1).replace(".", ",")}%`;
const vn = (v: string) => v.replace(".", ",");

/** Why there is no review yet. */
export function whyNot(m: Missing): string {
  if (m.reason === "no_ledger") return "sổ giao dịch chưa có giao dịch nào";
  if (m.reason === "no_index") return "chưa có VN-Index của tháng vừa xong trên máy";
  if (m.reason === "no_rate") return "chưa có tỷ suất giả định ở Mục tiêu dòng tiền thụ động, cũng chưa có lãi tiền gửi 12 tháng ở trang Vĩ mô";
  if (m.reason === "no_prices") return `thiếu giá đóng cửa đầu kỳ hoặc cuối kỳ của ${(m.symbols ?? []).join(", ")}`;
  return "sổ giao dịch chưa đủ một tháng trọn";
}

/** Which side the shortfall mostly came from, and what the lesson says to look at. */
export function verdictText(r: HalfReviewOk): string {
  if (r.verdict === "on_track") return "Không thấp hơn kế hoạch: chưa cần đổi gì.";
  const short = `Thấp hơn kế hoạch ${formatVnd(String(Math.abs(Number(r.gap))))}. `;
  return short + (r.verdict === "goal" ? "Phần lớn do thị trường, ngoài tầm kiểm soát: nên xem lại mục tiêu hoặc thời hạn."
    : "Phần lớn do phần bạn kiểm soát được (chọn mã, quản trị danh mục, góp vốn): nên xem lại cách làm, giữ mục tiêu.");
}

/** Rà soát 6 tháng (26/12/2026): the gap against the plan, split into what the market did and what the owner did. */
export function HalfReview() {
  const [view, setView] = useState<HalfReviewOk | Missing | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<HalfReviewOk | Missing>("half-review").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const r = view?.status === "ok" ? view : null;
  return (
    <section className="surface" aria-label="Rà soát 6 tháng">
      <h2>Rà soát 6 tháng</h2>
      <p className="caption">Tài khoản chứng khoán lệch bao nhiêu so với kế hoạch, và lệch do thị trường hay do cách làm.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted" role="status">Đang tải…</p>}
      {view?.status === "missing" && <p className="notice">Chưa rà soát được: {whyNot(view)}.</p>}
      {r && <>
        <p data-testid="hr-verdict"><strong>{verdictText(r)}</strong></p>
        <p>Từ {dmy(r.from)} đến {dmy(r.to)} ({r.months.length} tháng{r.months.length < 6 ? ", sổ giao dịch chưa đủ 6 tháng" : ""}): từ {formatVnd(r.start)} thành {formatVnd(r.end)}, theo kế hoạch là {formatVnd(r.planned_end)}.</p>
        <table className="fv-table" aria-label="Phần lệch so với kế hoạch">
          <thead><tr><th>Phần</th><th>Thuộc về</th><th className="num">Lệch</th></tr></thead>
          <tbody>
            <tr><td data-label="Phần">VN-Index so với tỷ suất giả định</td><td data-label="Thuộc về">khách quan</td><td data-label="Lệch" className="num">{signed(r.parts.market)}</td></tr>
            <tr><td data-label="Phần">Danh mục so với VN-Index</td><td data-label="Thuộc về">cách làm</td><td data-label="Lệch" className="num">{signed(r.parts.own)}</td></tr>
            <tr><td data-label="Phần">Tiền góp so với Góp vốn đều</td><td data-label="Thuộc về">cách làm</td><td data-label="Lệch" className="num">{r.parts.contribution === null ? "chưa đặt Góp vốn đều"
              : signed(r.parts.contribution)}</td></tr>
            <tr><td data-label="Phần"><strong>Tổng phần lệch</strong></td><td data-label="Thuộc về" /><td data-label="Lệch" className="num"><strong>{signed(r.gap)}</strong></td></tr>
          </tbody>
        </table>
        <ul className="perf-bench" aria-label="Yếu tố đi kèm">
          <li>Lạm phát: {r.inflation.latest === null ? "chưa có CPI" : `CPI tháng ${r.inflation.date!.slice(5, 7)}/${r.inflation.date!.slice(0, 4)} tăng ${vn(r.inflation.latest)}% so cùng kỳ`}
            {r.inflation.assumed === null ? "; mục tiêu đang dùng chính CPI mới nhất, chưa đặt lạm phát giả định" : `; bạn giả định ${vn(r.inflation.assumed)}%`} <span className="caption">(khách quan)</span></li>
          <li>Tiết kiệm: {r.savings.rate === null ? "chưa có Thu chi trong kỳ" : `${pct(r.savings.rate)} thu nhập trong ${r.savings.months} tháng có Thu chi`}
            {r.savings.goal === null ? "; chưa đặt mục tiêu tiết kiệm cho năm" : `; mục tiêu ${pct(r.savings.goal)}`} <span className="caption">(cách làm)</span></li>
        </ul>
        <p className="caption">Kế hoạch là giá trị đầu kỳ tăng {vn(r.rate)}%/năm ({r.rate_from === "goal" ? "tỷ suất bạn đặt ở Mục tiêu dòng tiền thụ động" : "lãi tiền gửi 12 tháng, vì bạn chưa đặt tỷ suất"}) cộng tiền góp cuối mỗi
          tháng. Ba phần cộng lại bằng tổng phần lệch (sai khác vài đồng do làm tròn). VN-Index chỉ tính giá, chưa gồm cổ tức. Đây là so sánh điều đã xảy ra, không phải dự báo hay khuyến nghị.</p>
      </>}
    </section>
  );
}
