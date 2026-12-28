"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import { ChartLink } from "./chart-link";
import { HeldFilter, type HeldMode, inHeld } from "./held-filter";
import { NotesButton, Short } from "./chart-notes";

type At = { price: number; on: string };
export type Retest = { symbol: string; state: "waiting" | "passed" | "lost"; low: At; top: At; test: At; out: string | null; close: number; to_top: number; to_test: number; volume_share: number };
type Board = { date: string | null; recent: number; checked: number; missing: string[]; loud: number; unread: string[]; rows: Retest[]; held?: string[] | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);
const share = (v: number) => formatRatio(String(Math.abs(v)), 1);

export function stateText(r: Retest): string {
  if (r.state === "passed") return `Đã đóng cửa vượt đỉnh hồi ngày ${dmy(r.out!)}`;
  if (r.state === "lost") return `Đã đóng cửa dưới đáy vừa thử ngày ${dmy(r.out!)}`;
  return `Đang chờ: vượt đỉnh hồi cần tăng ${share(r.to_top)}, thủng đáy vừa thử nếu giảm quá ${share(r.to_test)}`;
}
// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-thu-lai-day-design.md); a fixed record, not worked out on the page.
export const RETEST_RECORD = "Đã đo 223 lần thử lại đáy với khối lượng thấp của các mã VN100 từ 2016: 125 lần vượt đỉnh hồi, 92 lần thủng đáy vừa thử trước, số còn lại chưa ngã ngũ sau 120 phiên hoặc đang chờ. "
  + "88 lần vượt đỉnh hồi ở mã có thanh khoản: 20 phiên sau hơn VN-Index trung bình 4,6%, bỏ 5 lần cao nhất thì còn 2,4%; mức đứng giữa là 1,6%, ngày thường −0,5%. "
  + "Phần hơn này chủ yếu đến từ sau giữa 2021. Khi khối lượng không thấp, vượt đỉnh hồi (202 lần) cũng hơn, trung bình 3,0% và mức đứng giữa 1,2%; so thẳng hai nhóm sau 20 phiên thì chưa rõ khác biệt. Đã thử hơn 40 cách đo nên có thể có phần do may rủi.";

/** Thử lại đáy (DHE Bài 08, 27/12/2026): the watched tickers back at a deep low on little volume. Not a buy or sell signal. */
export function Retests() {
  const [board, setBoard] = useState<Board | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [mode, setMode] = useState<HeldMode>("all");
  useEffect(() => {
    let live = true;
    api<Board>("trend/retests").then((v) => { if (live) setBoard(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const shown = board?.rows.filter((r) => inHeld(r.symbol, board.held, mode)) ?? [];
  return (
    <section className="surface" aria-label="Thử lại đáy khối lượng thấp">
      <h2>Thử lại đáy khối lượng thấp</h2>
      <p className="caption">Mô hình tích lũy Wyckoff của bài: mã theo dõi đã giảm từ 20%, hồi lên, rồi quay về gần đáy cũ với khối lượng thấp hơn hẳn. Hai mức cần canh là đỉnh hồi và đáy vừa thử.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!board && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {board && !board.date && <p className="notice">Kho giá dài hạn chưa có mã nào.</p>}
      {board?.date && <>
        <HeldFilter mode={mode} onChange={setMode} unknown={board.held == null} />
        <Short text="vượt đỉnh hồi thì hơn thường sau 20 phiên, nhưng ít lần và có thể do may rủi" />
        {shown.length === 0 ? <p>Hiện không có mã nào. Hình giá này hiếm nên danh sách thường trống hoặc rất ngắn.</p> : <table className="fv-table" aria-label="Các mã thử lại đáy">
          <thead><tr><th>Mã</th><th className="num">Đáy đầu</th><th className="num">Đỉnh hồi</th><th className="num">Đáy vừa thử</th><th className="num">Khối lượng</th><th>Tình trạng</th></tr></thead>
          <tbody>{shown.map((r) => <tr key={r.symbol}><td data-label="Mã"><ChartLink symbol={r.symbol} /></td>
            {([["Đáy đầu", r.low], ["Đỉnh hồi", r.top], ["Đáy vừa thử", r.test]] as const).map(([label, p]) => <td key={label} data-label={label} className="num">{num(p.price)}<div className="caption">{dmy(p.on)}</div></td>)}
            <td data-label="Khối lượng" className="num">{Math.round(r.volume_share * 100)}%<div className="caption">so với quanh đáy đầu</div></td>
            <td data-label="Tình trạng">{stateText(r)}<div className="caption">giá đóng cửa gần nhất {num(r.close)}</div></td></tr>)}</tbody>
        </table>}
        {board.loud > 0 && <p>{board.loud} mã khác có hình giá tương tự nhưng khối lượng lúc thử không thấp (từ 70% trở lên).</p>}
        {board.unread.length > 0 && <p>Chưa đọc được khối lượng nên không xét: {board.unread.join(", ")}.</p>}
        <p className="caption">Tính đến phiên {dmy(board.date)}, {board.checked} mã, giá đã điều chỉnh (nghìn đồng).
          {board.missing.length > 0 && ` Chưa có giá phiên này: ${board.missing.join(", ")}.`} Không phải tín hiệu mua bán.</p>
        <NotesButton><p>{RETEST_RECORD}</p>
          <p>Đáy vừa thử lệch đáy đầu không quá 7%, chỉ biết sau khi giá đã bật 10%. Mã đã vượt đỉnh hồi hoặc thủng đáy được giữ {board.recent} phiên.</p></NotesButton>
      </>}
    </section>
  );
}
