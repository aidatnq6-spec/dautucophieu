"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, percent } from "../lib/format";
import { HeldFilter, type HeldMode, inHeld } from "./held-filter";
import { NotesButton, Short } from "./chart-notes";
import { RowList } from "./row-list";
import { PAIR_LIMITS, PAIR_RECORD, type WeekPair } from "./macd-divergence";

/** gap: the Confirm level against the last close; sessions: since the close that passed it. */
export type PairRow = WeekPair & { symbol: string; close: number; gap: number; sessions?: number };
type Found = { waiting: PairRow[]; passed: PairRow[]; older: string[] };
type KindId = "macd-week" | "macd-day" | "rsi-week" | "rsi-day";
type Board = { date: string | null; checked: number; kinds: Record<KindId, Found>; missing: string[]; held?: string[] | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const lower = (t: string) => t[0].toLowerCase() + t.slice(1);
const num = (v: number | string) => formatDecimal(String(v), 2);

export const stateText = (r: PairRow): string => (r.passed
  ? `Đã đóng cửa ${r.kind === "high" ? "dưới" : "trên"} mốc ngày ${dmy(r.passed)}, ${r.sessions ? `${r.sessions} phiên trước` : "phiên mới nhất"}`
  : `Còn cách ${percent(String(Math.abs(r.gap)))}, chờ đóng cửa ${r.kind === "high" ? "dưới" : "trên"} mốc`);

const SAME = "không khác ngày thường rõ, cả ở đỉnh lẫn đáy, chưa phải lý do để mua hay bán";
// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-ma-co-phan-ky-design.md); fixed records, not worked out on the page.
export const KINDS: { id: KindId; name: string; weekly: boolean; short: string; record: string[] }[] = [
  { id: "macd-week", name: "MACD tuần", weekly: true, short: "ở đỉnh thì kém hơn thường sau 60 phiên; ở đáy chỉ tốt hơn thường khi đã đóng cửa vượt Confirm", record: [PAIR_RECORD.high, PAIR_RECORD.low] },
  { id: "macd-day", name: "MACD ngày", weekly: false, short: `phân kỳ MACD ngày ${SAME}`,
    record: ["Đã đo 373 lần phân kỳ MACD ngày ở đỉnh và 317 lần ở đáy: giá sau 20 và 60 phiên không khác ngày thường rõ. Khi đã đóng cửa qua Confirm (209 lần ở đỉnh, 193 lần ở đáy) cũng không rõ."] },
  { id: "rsi-week", name: "RSI tuần", weekly: true, short: `phân kỳ RSI tuần ${SAME}`,
    record: ["Đã đo 277 lần phân kỳ RSI tuần ở đỉnh và 103 lần ở đáy: giá sau 20 và 60 phiên không khác ngày thường rõ. Khi đã đóng cửa qua Confirm (151 lần ở đỉnh, 70 lần ở đáy) cũng không rõ."] },
  { id: "rsi-day", name: "RSI ngày", weekly: false, short: `phân kỳ RSI ngày ${SAME}`,
    record: ["Đã đo 372 lần phân kỳ RSI ngày ở đỉnh và 203 lần ở đáy: giá sau 20 và 60 phiên không khác ngày thường rõ. Khi đã đóng cửa qua Confirm (181 lần ở đỉnh, 133 lần ở đáy) cũng không rõ. "
      + "Riêng từ giữa 2021, ở đáy hơn khoảng 3 điểm % sau 60 phiên; nhưng cả giai đoạn thì không rõ, và đó là 1 trong 24 phép so của giai đoạn này nên có thể do may rủi."] },
];

export function PairTable({ rows, label, weekly }: { rows: PairRow[]; label: string; weekly: boolean }) {
  const where = (r: PairRow) => (r.kind === "high" ? "Ở đỉnh" : "Ở đáy");
  return <RowList label={label} interval={weekly ? "1W" : "1D"} columns={[["Phân kỳ"], ["Confirm", true], ["Giá đóng cửa", true], ["Tình trạng"]]}
    rows={rows.map((r) => ({ key: `${r.symbol}-${r.kind}`, symbol: r.symbol, line: `${where(r)} · ${lower(stateText(r))}`,
      cells: [<>{where(r)}<div className="caption">{dmy(r.points[0].on)} và {dmy(r.points[1].on)}</div></>, num(r.confirm.price), num(r.close), stateText(r)] }))} />;
}

/** Mã có phân kỳ (28/12/2026): the watched tickers whose price and MACD or RSI part, one kind at a time; only weekly MACD measured apart from an
 * ordinary day, so it opens on that. Not a buy or sell signal. */
export function DivergenceBoard() {
  const [board, setBoard] = useState<Board | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [mode, setMode] = useState<HeldMode>("all");
  const [id, setId] = useState<KindId>("macd-week");
  useEffect(() => {
    let live = true;
    api<Board>("trend/divergences").then((v) => { if (live) setBoard(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const keep = (symbol: string) => inHeld(symbol, board?.held, mode), shown = (rows: PairRow[]) => rows.filter((r) => keep(r.symbol));
  const count = (k: KindId) => (board ? new Set([...shown(board.kinds[k].waiting), ...shown(board.kinds[k].passed)].map((r) => r.symbol)).size : 0);
  const kind = KINDS.find((k) => k.id === id)!, found = board?.kinds[id], older = found?.older.filter(keep) ?? [];
  const parts = found ? [["Đang chờ Confirm", found.waiting, "Không có mã nào đang chờ."], ["Vừa qua Confirm trong 20 phiên", found.passed, "Không có mã nào vừa qua."]] as const : [];
  return (
    <section className="surface" aria-label="Mã có phân kỳ">
      <h2>Mã có phân kỳ</h2>
      <p className="caption">Phân kỳ ở đỉnh: đỉnh giá sau cao hơn hoặc bằng mà MACD hoặc RSI thấp hơn. Ở đáy thì ngược lại. Confirm là đáy (hoặc đỉnh) nằm giữa; bài học chỉ tính phân kỳ khi giá đóng cửa qua mốc này.
        Bấm vào mã để mở biểu đồ của mã, tab Tra một mã.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!board && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {board && !board.date && <p className="notice">Kho giá dài hạn chưa có mã nào.</p>}
      {board?.date && <>
        <div className="chips" role="group" aria-label="Loại phân kỳ">{KINDS.map((k) => <button key={k.id} type="button" className={`chip${k.id === id ? " on" : ""}`} aria-pressed={k.id === id} onClick={() => setId(k.id)}>{k.name} ({count(k.id)})</button>)}</div>
        <HeldFilter mode={mode} onChange={setMode} unknown={board.held == null} />
        <Short text={kind.short} />
        {parts.map(([title, rows, none]) => <div key={title}>
          <h3>{title}</h3>
          {shown(rows).length > 0 ? <PairTable rows={shown(rows)} label={title} weekly={kind.weekly} /> : <p>{rows.length > 0 ? "Không có mã nào khớp bộ lọc." : none}</p>}
        </div>)}
        <p className="caption">Xét {board.checked} mã đến phiên {dmy(board.date)}, giá đóng cửa đã điều chỉnh (nghìn đồng){kind.weekly && `, ${kind.name.split(" ")[0]} chỉ tính tuần đã xong`}.
          {older.length > 0 && ` Đã qua Confirm lâu hơn 20 phiên: ${older.join(", ")}.`}
          {board.missing.length > 0 && ` Chưa có giá phiên này: ${board.missing.join(", ")}.`} Không phải tín hiệu mua bán.</p>
        <NotesButton>{kind.record.map((r) => <p key={r}>{r}</p>)}<p>{PAIR_LIMITS}</p>
          <p>Đỉnh, đáy tính trên giá đóng cửa ngày và chỉ biết khi giá đã đảo chiều 10%; theo dõi trong 120 phiên.{id.startsWith("rsi") && " RSI phải lệch hơn 2 điểm."}</p></NotesButton>
      </>}
    </section>
  );
}
