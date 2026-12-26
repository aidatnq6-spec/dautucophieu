"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatRatio } from "../lib/format";

const GROUPS = {
  profit_growth: ["Tăng trưởng lợi nhuận", "Lợi nhuận tăng cả 3 năm, bình quân từ 15% một năm, và ROE từ 15%."],
  sales_growth: ["Tăng trưởng doanh thu", "Doanh thu tăng bình quân từ 15% một năm trong 3 năm."],
  efficiency: ["Tăng trưởng hiệu quả", "Biên lợi nhuận ròng và vòng quay tài sản cùng cao hơn 3 năm trước, hoặc ROA cao hơn 3 năm trước và từ 8%."],
  cyclical: ["Chu kỳ và ngân hàng", "Trong 10 năm có một năm lợi nhuận giảm từ 50%, hoặc hai năm giảm từ 30%; và mọi ngân hàng."],
  defensive: ["Phòng thủ", "5 năm liền dòng tiền kinh doanh dương, trả cổ tức tiền mặt từ 40% lợi nhuận và không năm nào lợi nhuận giảm từ 30%; và mọi công ty bảo hiểm."],
  mature: ["Hết đà tăng trưởng", "5 năm gần nhất doanh thu và lợi nhuận tăng dưới 5% một năm, dù trước đó từng tăng từ 10%."],
  recovery: ["Cơ hội phục hồi", "Lợi nhuận từng rơi dưới nửa đỉnh, năm gần nhất hơn đáy từ 30% nhưng chưa về đỉnh, bốn quý gần nhất vẫn tăng. Buổi 4 xếp vào nhóm 6."],
} as const;
type Id = keyof typeof GROUPS;
type Stock = { symbol: string; held: boolean; year: number; why: string };
type Held = { groups: Record<Id, string | null>; none: string | null; unread: string[]; unpriced: string[] };
export type GroupsView = { rows: { id: Id; stocks: Stock[] }[]; none: string[]; unread: string[]; partial: string[]; held: Held | null };

/** Which kind holds the most of the owner's stocks; silent when nothing is held or priced. */
export function leanText(held: Held | null): string | null {
  if (!held) return null;
  const rows = (Object.keys(GROUPS) as Id[]).map((id) => [id, Number(held.groups[id] ?? 0)] as const).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
  if (rows.length === 0) return held.none === null ? null : "Cổ phiếu bạn đang nắm chưa rơi vào nhóm nào.";
  const [id, share] = rows[0];
  return `Cổ phiếu bạn đang nắm nghiêng nhiều nhất về nhóm ${GROUPS[id][0].toLowerCase()}: ${formatRatio(String(share), 1)}${Number(held.groups.defensive ?? 0) === 0 ? "; chưa có mã nào thuộc nhóm phòng thủ" : ""}.`;
}

/** Sáu nhóm cổ phiếu (My Portfolio buổi 3): the watched and held companies by the lesson's six kinds, each with the figures that put it there. */
export function StockGroups() {
  const [view, setView] = useState<GroupsView | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<GroupsView>("stock-groups").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const lean = view ? leanText(view.held) : null;
  return (
    <section className="surface" aria-label="Sáu nhóm cổ phiếu">
      <h2>Sáu nhóm cổ phiếu</h2>
      <p className="caption">Xếp mã theo sáu nhóm của bài My Portfolio buổi 3 và buổi 4, từ báo cáo năm đã lưu. Một mã có thể thuộc nhiều nhóm hoặc không nhóm nào.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && <>
        {lean && <p data-testid="sg-lean"><strong>{lean}</strong></p>}
        <table className="fv-table" aria-label="Mã theo sáu nhóm"><thead><tr><th>Nhóm</th><th className="num">Trong cổ phiếu của bạn</th><th>Mã</th></tr></thead>
          <tbody>{view.rows.map((r) => <tr key={r.id}><td data-label="Nhóm"><strong>{GROUPS[r.id][0]}</strong><div className="caption">{GROUPS[r.id][1]}</div></td>
            <td data-label="Trong cổ phiếu của bạn" className="num">{view.held?.groups[r.id] ? formatRatio(view.held.groups[r.id]!, 1) : "—"}</td>
            <td data-label="Mã">{r.stocks.length === 0 ? <span className="muted">không có mã nào</span> : <details><summary>{r.stocks.length} mã: {r.stocks.map((s) => s.symbol).join(", ")}</summary>
              <ul className="bm-list">{r.stocks.map((s) => <li key={s.symbol}><Link href={`/research/${s.symbol}`}>{s.symbol}</Link>{s.held && <> <span className="pill">đang nắm</span></>} ({s.year}): {s.why}</li>)}</ul></details>}</td></tr>)}</tbody></table>
        {view.none.length > 0 && <p className="caption">Chưa rơi vào nhóm nào: {view.none.join(", ")}.</p>}
        {view.unread.length > 0 && <p className="notice">Chưa có báo cáo năm trong kho: {view.unread.join(", ")}.</p>}
        {view.partial.length > 0 && <p className="caption">Thiếu số để xét đủ sáu nhóm (ngân hàng, bảo hiểm không có dòng doanh thu; công ty mới niêm yết chưa đủ năm): {view.partial.join(", ")}.</p>}
        <p className="caption">Bài chỉ mô tả các nhóm bằng lời; các mốc phần trăm là của ứng dụng, thử lại đúng với ví dụ của buổi 3 (FPT, ngân hàng, GAS, VNM) và nhóm 3 của buổi 4 (PNJ, MWG). Buổi 4 xếp GAS, PVT vào tăng trưởng lợi nhuận, số hiện nay không cho thấy vậy. Tỷ trọng các nhóm không cộng thành 100%. Số của những năm đã qua, năm sau mã có thể đổi nhóm. Mô tả, không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
