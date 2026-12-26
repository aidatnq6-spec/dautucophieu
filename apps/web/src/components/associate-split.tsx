"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Reading = "only_associates" | "partly" | "cushioned" | "own" | "dragged" | "flat";
type Span = "quarter" | "year";
export type SplitRow = { symbol: string; quarter: string; reading: Reading; now: { parent: string; associates: string }; base: { parent: string; associates: string };
  change: { parent: string; associates: string; own: string; minority: string }; growth: string | null; part_of_rise: string | null; part_of_profit: string | null;
  scope: { kind: string; date: string | null; text: string }[] };
type Board = { rows: SplitRow[]; none: string[]; no_line: string[]; missing: string[] };

const SPANS: [Span, string][] = [["quarter", "Quý gần nhất"], ["year", "4 quý gần nhất"]];
const SCOPE: Record<string, string> = { phuong_phap: "đổi cách hợp nhất một công ty", ra: "một công ty con rời tập đoàn", vao: "thêm công ty con" };
const tone = (v: string) => (Number(v) > 0 ? "positive" : Number(v) < 0 ? "negative" : "");
const quarterLabel = (q: string) => `Q${q.slice(-1)}/${q.slice(0, 4)}`;
/** Đồng as tỷ, whole; a change carries its sign and a rounded nothing is plain 0. */
export function ty(v: string, change = false): string {
  const n = Math.round(Number(v) / 1e9);
  return n === 0 ? "0" : `${change && n > 0 ? "+" : ""}${formatDecimal(String(n), 0)}`;
}

export function splitReading(r: SplitRow): string {
  switch (r.reading) {
    case "only_associates": return "Chỉ tăng nhờ liên kết: nếu phần này giữ như kỳ trước thì lợi nhuận không tăng";
    case "partly": return Number(r.part_of_rise) < 0.01 ? "Liên kết góp dưới 1% mức tăng" : `Liên kết góp ${formatRatio(r.part_of_rise!, 1)} mức tăng`;
    case "cushioned": return "Giảm, liên kết đỡ bớt";
    case "own": return "Tăng không nhờ liên kết";
    case "dragged": return "Giảm, liên kết cũng giảm";
    default: return "Không đổi";
  }
}

export function scopeNote(r: SplitRow): string | null {
  if (r.scope.length === 0) return null;
  const what = r.scope.map((s) => `${SCOPE[s.kind] ?? s.kind}${s.date ? ` từ ${s.date.split("-").reverse().join("/")}` : ""}`).join("; ");
  return `Đổi phạm vi hợp nhất (${what}): lợi nhuận có thể chỉ chuyển từ phần này sang phần kia${Number(r.change.own) < 0 ? ", đừng đọc phần tự làm ra giảm là kinh doanh kém đi" : ", hai kỳ không hoàn toàn so được với nhau"}.`;
}

/** Lợi nhuận từ công ty liên kết (26/12/2026): how much of each watched ticker's profit change came from associates. */
export function AssociateSplit() {
  const [span, setSpan] = useState<Span>("quarter");
  const [loaded, setLoaded] = useState<{ span: Span; board: Board } | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<Board>(`market/associate-split/${span}`).then((board) => { if (live) { setLoaded({ span, board }); setMessage(null); } },
      (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [span]);
  const b = loaded?.span === span ? loaded.board : null;
  const only = b?.rows.filter((r) => r.reading === "only_associates") ?? [];
  const cell = (label: string, v: string) => <td data-label={label} className={`num ${tone(v)}`}>{ty(v, true)}</td>;
  return (
    <section className="surface" id="lien-ket" aria-label="Lợi nhuận từ công ty liên kết">
      <h2>Lợi nhuận từ công ty liên kết</h2>
      <p className="caption">Lợi nhuận tăng do chính công ty làm ra, hay do phần lãi được chia từ công ty liên doanh, liên kết? Phần lãi được chia này chưa phải tiền: tiền chỉ về khi nhận cổ tức.</p>
      <div className="chips" role="radiogroup" aria-label="Khoảng so sánh">
        {SPANS.map(([id, label]) => <button key={id} type="button" role="radio" aria-checked={span === id} className={`chip${span === id ? " on" : ""}`} onClick={() => setSpan(id)}>{label}</button>)}
      </div>
      {message && <p className="errors" role="alert">{message}</p>}
      {!b && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {b && <>
        {b.rows.length > 0 && <p data-testid="as-lead"><strong>{only.length > 0 ? `${only.length} mã chỉ tăng lợi nhuận nhờ công ty liên kết: ${only.map((r) => r.symbol + (r.scope.length > 0 ? " (có đổi phạm vi hợp nhất, xem ghi chú)" : "")).join(", ")}.`
          : "Không có mã nào chỉ tăng lợi nhuận nhờ công ty liên kết."}</strong></p>}
        {b.rows.length === 0 ? <p className="notice">Chưa có mã nào đủ số để tách.</p> : <div className="tablewrap"><table className="fv-table" aria-label="Lợi nhuận tách theo nguồn">
          <thead><tr><th>Mã</th><th className="num">LNST công ty mẹ (tỷ)</th><th className="num">Đổi so cùng kỳ</th><th className="num">Từ liên kết</th><th className="num">Tự làm ra</th>
            <th className="num">Cổ đông thiểu số</th><th className="num">Liên kết trong LNST kỳ này</th><th>Đọc thế nào</th></tr></thead>
          <tbody>{b.rows.map((r) => { const note = scopeNote(r); return <tr key={r.symbol} data-testid={`as-${r.symbol}`}>
            <td data-label="Mã"><Link href={`/research/${r.symbol}`}><strong>{r.symbol}</strong></Link> <span className="muted">{quarterLabel(r.quarter)}</span></td>
            <td data-label="LNST công ty mẹ (tỷ)" className="num">{ty(r.now.parent)}</td>
            <td data-label="Đổi so cùng kỳ" className={`num ${tone(r.change.parent)}`}>{ty(r.change.parent, true)}{r.growth !== null && ` (${Number(r.growth) > 0 ? "+" : ""}${formatRatio(r.growth, 1)})`}</td>
            {cell("Từ liên kết", r.change.associates)}{cell("Tự làm ra", r.change.own)}{cell("Cổ đông thiểu số", r.change.minority)}
            <td data-label="Liên kết trong LNST kỳ này" className="num">{r.part_of_profit === null ? "—" : formatRatio(r.part_of_profit, 1)}</td>
            <td data-label="Đọc thế nào">{splitReading(r)}.{note && <span className="caption" title={r.scope.map((s) => s.text).join(" · ")}> {note}</span>}</td>
          </tr>; })}</tbody>
        </table></div>}
        <p className="caption">{span === "quarter" ? "Quý mới nhất so với cùng quý năm trước." : "4 quý gần nhất cộng lại so với 4 quý trước đó."} Ba phần cộng lại đúng bằng mức đổi của LNST công ty mẹ, đơn vị tỷ đồng. “Tự làm ra” là lợi nhuận
          sau thuế của cả tập đoàn trừ phần liên kết, nên vẫn gồm lãi tài chính và khoản một lần. “Cổ đông thiểu số” là phần lãi thuộc về cổ đông khác ở công ty con: số dương là họ hưởng ít đi.
          {b.none.length > 0 && ` Không có lãi, lỗ từ công ty liên kết trong cả hai kỳ: ${b.none.join(", ")}.`}
          {b.no_line.length > 0 && ` Nguồn không có dòng này trong bảng rút gọn của ngân hàng, chứng khoán: ${b.no_line.join(", ")}.`}
          {b.missing.length > 0 && ` Thiếu số của ít nhất một quý: ${b.missing.join(", ")}.`} Báo cáo tài chính công khai trên VNDirect; không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
