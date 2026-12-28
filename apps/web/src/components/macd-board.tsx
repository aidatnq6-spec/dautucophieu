"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, percent } from "../lib/format";
import { ChartLink } from "./chart-link";
import { HeldFilter, type HeldMode, inHeld } from "./held-filter";
import { NotesButton, Short } from "./chart-notes";
import { PAIR_LIMITS, PAIR_RECORD, type WeekPair } from "./macd-divergence";

/** gap: the Confirm level against the last close; sessions: since the close that passed it. */
export type PairRow = WeekPair & { symbol: string; close: number; gap: number; sessions?: number };
type Board = { date: string | null; checked: number; waiting: PairRow[]; passed: PairRow[]; older: string[]; missing: string[]; held?: string[] | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number | string) => formatDecimal(String(v), 2);

export const stateText = (r: PairRow): string => (r.passed
  ? `Đã đóng cửa ${r.kind === "high" ? "dưới" : "trên"} mốc ngày ${dmy(r.passed)}, ${r.sessions ? `${r.sessions} phiên trước` : "phiên mới nhất"}`
  : `Còn cách ${percent(String(Math.abs(r.gap)))}, chờ đóng cửa ${r.kind === "high" ? "dưới" : "trên"} mốc`);

export function PairTable({ rows, label }: { rows: PairRow[]; label: string }) {
  return (
    <table className="fv-table" aria-label={label}>
      <thead><tr><th>Mã</th><th>Phân kỳ</th><th className="num">Confirm</th><th className="num">Giá đóng cửa</th><th>Tình trạng</th></tr></thead>
      <tbody>{rows.map((r) => <tr key={`${r.symbol}-${r.kind}`}><td data-label="Mã"><ChartLink symbol={r.symbol} interval="1W" /></td>
        <td data-label="Phân kỳ">{r.kind === "high" ? "Ở đỉnh" : "Ở đáy"}<div className="caption">{dmy(r.points[0].on)} và {dmy(r.points[1].on)}</div></td>
        <td data-label="Confirm" className="num">{num(r.confirm.price)}</td>
        <td data-label="Giá đóng cửa" className="num">{num(r.close)}</td>
        <td data-label="Tình trạng">{stateText(r)}</td></tr>)}</tbody>
    </table>
  );
}

/** Mã có phân kỳ MACD tuần (DHE cao cấp, Bài 02, 28/12/2026): the watched tickers whose weekly chart would show one. Not a buy or sell signal. */
export function MacdBoard() {
  const [board, setBoard] = useState<Board | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [mode, setMode] = useState<HeldMode>("all");
  useEffect(() => {
    let live = true;
    api<Board>("trend/macd-divergences").then((v) => { if (live) setBoard(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const shown = (rows: PairRow[]) => rows.filter((r) => inHeld(r.symbol, board?.held, mode));
  const parts = board ? [["Đang chờ Confirm", board.waiting, "Không có mã nào đang chờ."], ["Vừa qua Confirm trong 20 phiên", board.passed, "Không có mã nào vừa qua."]] as const : [];
  return (
    <section className="surface" aria-label="Mã có phân kỳ MACD tuần">
      <h2>Mã có phân kỳ MACD tuần</h2>
      <p className="caption">Phân kỳ ở đỉnh: đỉnh giá sau cao hơn hoặc bằng mà MACD tuần thấp hơn. Ở đáy thì ngược lại. Confirm là đáy (hoặc đỉnh) nằm giữa; bài học chỉ tính phân kỳ khi giá đóng cửa qua mốc này.
        Hình vẽ và nút đặt cảnh báo ở biểu đồ tuần của mã, tab Tra một mã.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!board && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {board && !board.date && <p className="notice">Kho giá dài hạn chưa có mã nào.</p>}
      {board?.date && <>
        <HeldFilter mode={mode} onChange={setMode} unknown={board.held == null} />
        <Short text="ở đỉnh thì kém hơn thường sau 60 phiên; ở đáy chỉ tốt hơn thường khi đã đóng cửa vượt Confirm" />
        {parts.map(([title, rows, none]) => <div key={title}>
          <h3>{title}</h3>
          {shown(rows).length > 0 ? <PairTable rows={shown(rows)} label={title} /> : <p>{rows.length > 0 ? "Không có mã nào khớp bộ lọc." : none}</p>}
        </div>)}
        <p className="caption">Xét {board.checked} mã đến phiên {dmy(board.date)}, giá đóng cửa đã điều chỉnh (nghìn đồng), MACD chỉ tính tuần đã xong.
          {board.older.length > 0 && ` Đã qua Confirm lâu hơn 20 phiên: ${board.older.join(", ")}.`}
          {board.missing.length > 0 && ` Chưa có giá phiên này: ${board.missing.join(", ")}.`} Không phải tín hiệu mua bán.</p>
        <NotesButton><p>{PAIR_RECORD.high}</p><p>{PAIR_RECORD.low}</p><p>{PAIR_LIMITS}</p></NotesButton>
      </>}
    </section>
  );
}
