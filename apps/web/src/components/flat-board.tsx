"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, percent } from "../lib/format";
import { ChartLink } from "./chart-link";
import { HeldFilter, type HeldMode, inHeld } from "./held-filter";
import { NotesButton, Short } from "./chart-notes";

export type Flat = { flat: boolean; kept: number; change: number; low: number; high: number; sessions: number; week_changes: number | null };
type Row = Flat & { symbol: string; close: number };
type Board = { date: string | null; checked: number; short: string[]; missing: string[]; rows: Row[]; held?: string[] | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);
const signed = (v: number) => `${v > 0 ? "+" : ""}${percent(String(v))}`;

export const changesText = (n: number | null) => (n === null ? "chưa đủ tuần" : n === 0 ? "không lần nào" : `${n} lần`);
/** One line about a ticker, for the card of Sáu bước. */
export const flatText = (f: Flat): string =>
  `${f.flat ? "Đang đi ngang" : "Không đi ngang"}: 60 phiên qua giá đổi ${signed(f.change)}, giữ được ${percent(String(Math.abs(f.kept)))} quãng đường đã đi. Giá đóng cửa tuần đổi bên so với MA10 trong 12 tuần: ${changesText(f.week_changes)}.`;
// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-di-ngang-design.md); fixed records, not worked out on the page.
export const FLAT_RECORD = "Đã đo 3.752 lần như vậy của các mã VN100 từ 2016: sau 20 phiên kém ngày thường khoảng 0,8 điểm % so với VN-Index, sau 60 phiên khoảng 1,4 điểm %, đều rõ. Chênh lệch nhỏ: 45% số lần vẫn hơn VN-Index sau 20 phiên, ngày thường là 47%. "
  + "Xét 40 hoặc 120 phiên thay cho 60 thì chênh lệch yếu hơn.";
export const CROSS_RECORD = "Với tín hiệu cắt lên MA10 tuần: trong 2.981 lần, khoảng một nửa (52%) giá đóng cửa tuần lại xuống dưới trong 4 tuần sau. Mã hay đổi bên bị cắt ngược 55%, mã ít đổi bên 50%, nên tín hiệu này nhiễu ở mọi lúc chứ không riêng khi đi ngang.";

/** Mã đang đi ngang (DHE Bài 09, 27/12/2026): watched tickers that walked a lot and went nowhere. Not a buy or sell signal. */
export function FlatBoard() {
  const [board, setBoard] = useState<Board | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [mode, setMode] = useState<HeldMode>("all");
  useEffect(() => {
    let live = true;
    api<Board>("trend/flat").then((v) => { if (live) setBoard(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const shown = board?.rows.filter((r) => inHeld(r.symbol, board.held, mode)) ?? [];
  return (
    <section className="surface" aria-label="Mã đang đi ngang">
      <h2>Mã đang đi ngang</h2>
      <p className="caption">Mã theo dõi có 60 phiên đi lên đi xuống nhiều nhưng cuối cùng gần như đứng yên: giữ được dưới 10% quãng đường đã đi. Bài học khuyên đứng ngoài ở vùng này vì đường trung bình và kênh giá bị nhiễu.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!board && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {board && !board.date && <p className="notice">Kho giá dài hạn chưa có mã nào.</p>}
      {board?.date && <>
        <HeldFilter mode={mode} onChange={setMode} unknown={board.held == null} />
        <p>{board.rows.length} trong {board.checked} mã xét được đang đi ngang.</p>
        <Short text="kém hơn thường sau 20 và 60 phiên, chênh lệch nhỏ" />
        {shown.length > 0 && <table className="fv-table" aria-label="Các mã đang đi ngang">
          <thead><tr><th>Mã</th><th className="num">Đổi bên MA10 tuần</th><th className="num">60 phiên</th><th className="num">Vùng giá 60 phiên</th><th className="num">Đã kéo dài</th></tr></thead>
          <tbody>{shown.map((r) => <tr key={r.symbol}><td data-label="Mã"><ChartLink symbol={r.symbol} /></td>
            <td data-label="Đổi bên MA10 tuần" className="num">{changesText(r.week_changes)}<div className="caption">trong 12 tuần</div></td>
            <td data-label="60 phiên" className="num">{signed(r.change)}<div className="caption">giữ {percent(String(Math.abs(r.kept)))} quãng đường</div></td>
            <td data-label="Vùng giá 60 phiên" className="num">{num(r.low)} đến {num(r.high)}<div className="caption">nay {num(r.close)}</div></td>
            <td data-label="Đã kéo dài" className="num">{r.sessions} phiên</td></tr>)}</tbody>
        </table>}
        {shown.length === 0 && board.rows.length > 0 && <p>Không có mã nào khớp bộ lọc.</p>}
        <p className="caption">Tính đến phiên {dmy(board.date)}, giá đóng cửa đã điều chỉnh (nghìn đồng), tuần đã xong.{board.short.length > 0 && ` Chưa đủ 60 phiên: ${board.short.join(", ")}.`}
          {board.missing.length > 0 && ` Chưa có giá phiên này: ${board.missing.join(", ")}.`} Không phải tín hiệu mua bán.</p>
        <NotesButton><p>{FLAT_RECORD}</p><p>{CROSS_RECORD}</p></NotesButton>
      </>}
    </section>
  );
}
