"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import type { ChartPick } from "../lib/chart-pick";
import { formatDecimal, longWhen, percent, shortWhen } from "../lib/format";
import { HeldFilter, type HeldMode, inHeld } from "./held-filter";
import { NotesButton, Short } from "./chart-notes";
import { RowList } from "./row-list";
import { earlyText, HOUR_KINDS, HOUR_TURNS, KINDS, type Measured, PAIR_LIMITS, type Pair } from "./price-divergence";

/** gap: the Confirm level against the last close; sessions: since the close that passed it, candles on an hourly line. */
export type PairRow = Pair & { symbol: string; close: number; gap: number; sessions?: number };
type Found = { waiting: PairRow[]; passed: PairRow[]; older: string[] };
type Board = { date: string | null; checked: number; kinds: Record<Measured, Found>; missing: string[]; held?: string[] | null;
  hours: { bar: string | null; checked: number; missing: string[] } };

const ALL = [...KINDS, ...HOUR_KINDS];
const frameOf = (id: Measured): ChartPick["interval"] => (id.endsWith("week") ? "1W" : id.endsWith("hour") ? "1H" : "1D");
const barOf = (iso: string) => (iso.length > 10 ? "nến" : "phiên");
const lower = (t: string) => t[0].toLowerCase() + t.slice(1);
const num = (v: number | string) => formatDecimal(String(v), 2);

export const stateText = (r: PairRow): string => (r.passed
  ? `Đã đóng cửa ${r.kind === "high" ? "dưới" : "trên"} mốc ${longWhen(r.passed)}, ${r.sessions ? `${r.sessions} ${barOf(r.passed)} trước` : `${barOf(r.passed)} mới nhất`}`
  : `Còn cách ${percent(String(Math.abs(r.gap)))}, chờ đóng cửa ${r.kind === "high" ? "dưới" : "trên"} mốc`);

export function PairTable({ rows, label, interval }: { rows: PairRow[]; label: string; interval: ChartPick["interval"] }) {
  const where = (r: PairRow) => (r.kind === "high" ? "Ở đỉnh" : "Ở đáy");
  return <RowList label={label} interval={interval} columns={[["Phân kỳ"], ["Confirm", true], ["Giá đóng cửa", true], ["Tình trạng"]]}
    rows={rows.map((r) => ({ key: `${r.symbol}-${r.kind}`, symbol: r.symbol, line: `${where(r)} · ${lower(stateText(r))}`,
      cells: [<>{where(r)}<div className="caption">{shortWhen(r.points[0].on)} và {shortWhen(r.points[1].on)}</div></>, num(r.confirm.price), num(r.close), stateText(r)] }))} />;
}

/** Mã có phân kỳ (28/12/2026): the watched tickers whose price and MACD or RSI part, one kind at a time; only weekly MACD measured apart from an
 * ordinary day, so it opens on that. Not a buy or sell signal. */
export function DivergenceBoard() {
  const [board, setBoard] = useState<Board | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [mode, setMode] = useState<HeldMode>("all");
  const [id, setId] = useState<Measured>("macd-week");
  useEffect(() => {
    let live = true;
    api<Board>("trend/divergences").then((v) => { if (live) setBoard(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const keep = (symbol: string) => inHeld(symbol, board?.held, mode), shown = (rows: PairRow[]) => rows.filter((r) => keep(r.symbol));
  const count = (k: Measured) => (board ? new Set([...shown(board.kinds[k].waiting), ...shown(board.kinds[k].passed)].map((r) => r.symbol)).size : 0);
  const kind = ALL.find((k) => k.id === id)!, found = board?.kinds[id], older = found?.older.filter(keep) ?? [];
  const frame = frameOf(id), hourly = frame === "1H", bars = hourly ? "nến" : "phiên";
  const seen = board && (hourly ? { on: board.hours.bar, ...board.hours } : { on: board.date, checked: board.checked, missing: board.missing });
  const parts = found && seen?.on ? [["Đang chờ Confirm", found.waiting, "Không có mã nào đang chờ."], [`Vừa qua Confirm trong 20 ${bars}`, found.passed, "Không có mã nào vừa qua."]] as const : [];
  return (
    <section className="surface" aria-label="Mã có phân kỳ">
      <h2>Mã có phân kỳ</h2>
      <p className="caption">Phân kỳ ở đỉnh: đỉnh giá sau cao hơn hoặc bằng mà MACD hoặc RSI thấp hơn. Ở đáy thì ngược lại. Confirm là đáy (hoặc đỉnh) nằm giữa; bài học chỉ tính phân kỳ khi giá đóng cửa qua mốc này.
        Bấm vào mã để mở biểu đồ của mã, tab Tra một mã.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!board && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {board && !board.date && !board.hours.bar && <p className="notice">Kho giá dài hạn chưa có mã nào.</p>}
      {board && seen && (board.date || board.hours.bar) && <>
        <div className="chips" role="group" aria-label="Loại phân kỳ">{ALL.map((k) => <button key={k.id} type="button" className={`chip${k.id === id ? " on" : ""}`} aria-pressed={k.id === id} onClick={() => setId(k.id)}>{k.name} ({count(k.id)})</button>)}</div>
        <HeldFilter mode={mode} onChange={setMode} unknown={board.held == null} />
        <Short text={kind.short} />
        {parts.map(([title, rows, none]) => <div key={title}>
          <h3>{title}</h3>
          {rows === found?.waiting && (["low", "high"] as const).filter((s) => shown(rows).some((r) => r.kind === s)).map((s) => <p key={s}>{earlyText([id], s)}</p>)}
          {shown(rows).length > 0 ? <PairTable rows={shown(rows)} label={title} interval={frame} /> : <p>{rows.length > 0 ? "Không có mã nào khớp bộ lọc." : none}</p>}
        </div>)}
        {!seen.on ? <p className="notice">{hourly ? "Kho nến giờ" : "Kho giá dài hạn"} chưa có mã nào.</p>
        : <p className="caption">Xét {seen.checked} mã đến {bars} {shortWhen(seen.on)}, giá đóng cửa đã điều chỉnh (nghìn đồng){hourly && "; nến giờ chỉ cập nhật sau khi hết phiên, trong phiên thì xem ở biểu đồ"}{kind.weekly && `, ${kind.name.split(" ")[0]} chỉ tính tuần đã xong`}.
          {older.length > 0 && ` Đã qua Confirm lâu hơn 20 ${bars}: ${older.join(", ")}.`}
          {seen.missing.length > 0 && ` Chưa có ${hourly ? "nến giờ" : "giá"} phiên này: ${seen.missing.join(", ")}.`} Không phải tín hiệu mua bán.</p>}
        <NotesButton>{kind.record.map((r) => <p key={r}>{r}</p>)}{!hourly && <p>{PAIR_LIMITS}</p>}
          <p>{hourly ? HOUR_TURNS : "Đỉnh, đáy tính trên giá đóng cửa ngày và chỉ biết khi giá đã đảo chiều 10%"}; theo dõi trong 120 {bars}.{id.startsWith("rsi") && " RSI phải lệch hơn 2 điểm."}</p></NotesButton>
      </>}
    </section>
  );
}
