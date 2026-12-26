"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatVnd, percent } from "../lib/format";

type Row = { symbol: string; reason: "no_price" | "unknown_issue" | null; cash: string; yield: string | null; net: string | null; over: string | null; years: number; of: number; held: boolean };
export type DividendView = { rows: Row[]; unread: string[]; since: number; tax: string; deposit: { rate: string; date: string } | null };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const FIRST = 10;

export function overText(v: DividendView): string {
  if (!v.deposit) return "Chưa có lãi tiền gửi 12 tháng trong kho nên chưa so được.";
  const over = v.rows.filter((r) => r.over !== null && Number(r.over) > 0), steady = over.filter((r) => r.of > 0 && r.years === r.of);
  return `${over.length}/${v.rows.filter((r) => r.net !== null).length} mã trả cổ tức tiền mặt sau thuế cao hơn lãi gửi 12 tháng (${percent(v.deposit.rate)}); trong đó ${steady.length} mã năm nào cũng trả từ ${v.since}.`;
}

/** Cổ tức so với tiền gửi (My Portfolio buổi 4, nhóm phòng thủ). */
export function DividendDeposit() {
  const [view, setView] = useState<DividendView | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [all, setAll] = useState(false);
  useEffect(() => {
    let live = true;
    api<DividendView>("dividend-deposit").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const rows = view ? all ? view.rows : view.rows.filter((r, i) => i < FIRST || r.held) : [];
  return (
    <section className="surface" aria-label="Cổ tức so với tiền gửi">
      <h2>Cổ tức so với tiền gửi</h2>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && <>
        <p data-testid="dd-lead"><strong>{overText(view)}</strong></p>
        <table className="fv-table" aria-label="Cổ tức tiền mặt từng mã"><thead><tr><th>Mã</th><th className="num">Cổ tức 12 tháng</th><th className="num">Sau thuế trên giá nay</th><th className="num">So với tiền gửi</th><th className="num">Số năm có trả</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.symbol}><td data-label="Mã"><Link href={`/research/${r.symbol}`}>{r.symbol}</Link>{r.held && <> <span className="pill">đang nắm</span></>}</td>
            <td data-label="Cổ tức 12 tháng" className="num">{formatVnd(r.cash)}</td><td data-label="Sau thuế trên giá nay" className="num">{r.net !== null ? percent(r.net) : r.reason === "no_price" ? "chưa có giá" : "chưa rõ tỷ lệ chia cổ phiếu"}</td>
            <td data-label="So với tiền gửi" className="num">{r.over !== null ? `${Number(r.over) > 0 ? "+" : ""}${percent(r.over).replace("%", " điểm")}` : "—"}</td><td data-label="Số năm có trả" className="num">{r.years}/{r.of}</td></tr>)}</tbody></table>
        {view.rows.length > rows.length || all ? <button type="button" className="btn" onClick={() => setAll(!all)}>{all ? "Thu gọn" : `Xem cả ${view.rows.length} mã`}</button> : null}
        {view.unread.length > 0 && <p className="notice">Chưa có dữ liệu cổ tức trong kho: {view.unread.join(", ")}.</p>}
        <p className="caption">Cổ tức tiền mặt có ngày chốt quyền trong 12 tháng qua, chia lại theo số cổ phiếu sau các đợt cổ phiếu thưởng, trừ thuế {percent(view.tax)}, chia cho giá gần nhất. {view.deposit && `Lãi gửi 12 tháng ngày ${dmy(view.deposit.date)}. `}Số
          năm có trả đếm từ {view.since} (năm đầu kho có) đến năm trước. Cổ tức đã trả không hứa hẹn kỳ sau, đợt trả đặc biệt làm tỷ lệ cao bất thường, và giá cổ phiếu có thể giảm còn tiền gửi thì không. Mô tả, không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
