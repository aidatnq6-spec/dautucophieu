"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatVnd, percent } from "../lib/format";

type Named = { symbol: string; gain: string };
export type Turns = { months: { month: string; missing: string[]; total: string | null; best: Named | null; worst: Named | null; rose: number; held: number }[]; stocks: Named[]; leaders: string[]; top_share: string | null };
const month = (m: string) => m.split("-").reverse().join("/");
const FEW = 6;  // months counted before the turns are read as a habit

export function turnText(t: Turns): string {
  const counted = t.months.filter((m) => m.total !== null).length;
  const led = t.leaders.length ? `${t.leaders.length} mã từng dẫn đầu (${t.leaders.join(", ")})` : "không tháng nào có mã lãi";
  return `Trong ${counted} tháng tính được, ${led}.${counted < FEW ? " Chưa đủ 6 tháng nên chưa kết luận." : ""}`;
}

/** The whole gain resting on one stock, once there is more than one to share it. */
export function loneText(t: Turns): string | null {
  if (t.top_share === null || t.stocks.length < 2 || Number(t.top_share) <= 0.5) return null;
  return `${percent(t.top_share)} phần lãi đến từ riêng ${t.stocks[0].symbol}. Bỏ mã này ra thì kết quả của sổ khác hẳn.`;
}

/** Các mã có thay nhau tăng không (My Portfolio buổi 5, mục 2). */
export function StockTurns() {
  const [view, setView] = useState<Turns | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<Turns>("portfolio-links/turns").then((v) => { if (live) setView(v); }, (e) => { if (live) setError(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const named = (n: Named | null) => (n ? `${n.symbol} ${formatVnd(n.gain)}` : "không có");
  return (
    <section className="surface" aria-label="Các mã có thay nhau tăng không">
      <h2>Các mã có thay nhau tăng không</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!view && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && view.stocks.length === 0 && <p className="muted">Chưa có tháng nào tính được lãi lỗ từng mã.</p>}
      {view && view.stocks.length > 0 && <>
        <p data-testid="st-lead"><strong>{turnText(view)}</strong></p>
        {loneText(view) && <p className="notice" data-testid="st-lone">{loneText(view)}</p>}
        <table className="fv-table" aria-label="Mã kéo lên và kéo xuống từng tháng"><thead><tr><th>Tháng</th><th className="num">Cả danh mục</th><th>Kéo lên nhiều nhất</th><th>Kéo xuống nhiều nhất</th><th className="num">Số mã lãi</th></tr></thead>
          <tbody>{[...view.months].reverse().map((m) => <tr key={m.month}><td data-label="Tháng">{month(m.month)}</td>{m.total === null ? <td colSpan={4} data-label="Cả danh mục">thiếu giá cuối tháng của {m.missing.join(", ")}</td> : <>
            <td data-label="Cả danh mục" className="num">{formatVnd(m.total)}</td><td data-label="Kéo lên nhiều nhất">{named(m.best)}</td><td data-label="Kéo xuống nhiều nhất">{named(m.worst)}</td><td data-label="Số mã lãi" className="num">{m.rose}/{m.held}</td></>}</tr>)}</tbody></table>
        <details><summary>Cả thời gian, từng mã</summary><ul>{view.stocks.map((s) => <li key={s.symbol}>{s.symbol}: {formatVnd(s.gain)}</li>)}</ul></details>
        <p className="caption">Lãi lỗ của một mã trong tháng = giá trị cuối tháng trừ đầu tháng, trừ tiền mua thêm (cả phí), cộng tiền bán và cổ tức đã nhận. Nhiều nhất 12 tháng gần nhất, tháng này tính tới phiên mới nhất, giá đã điều chỉnh như trang Hiệu suất. Thử với các danh mục 6 mã VN100 từ 2020:
          chọn mã ít tương quan không làm các mã thay nhau dẫn đầu nhiều hơn, nhưng đợt giảm sâu nhất nhẹ hơn (24% so với 26%). Mô tả quá khứ, không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
