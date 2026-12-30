"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import { NotesButton, Short, shortRecord } from "./chart-notes";
import { HeldFilter, type HeldMode, inHeld } from "./held-filter";
import { RowList } from "./row-list";
import type { Rule } from "./rule-checks";

type Order = "up" | "down" | "open";
type Case = "pos_up" | "pos_down" | "neg_up" | "neg_down";
type Passed = { level: number; level_on: string; on: string };
/** What the finished week changed for one ticker. layers, macd: [the week before, this week]. */
export type WeekRow = { symbol: string; week: string; close: number; change: number; layers: [Order | null, Order | null]; macd: [Case | null, Case | null]; high: Passed | null; low: Passed | null;
  fell: { floor: number; top: number; top_on: string } | null; back: { top: number; top_on: string; on: string } | null; changed: boolean };
type Records = Record<"week_up" | "week_down" | "high_closed" | "low_closed", Rule | null>;
type Board = { week: string | null; index: WeekRow | null; checked: number; missing: string[]; rows: WeekRow[]; records: Records; held?: string[] | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);
const signed = (v: number) => `${v > 0 ? "+" : ""}${formatRatio(String(v), 1)}`;
const ORDER: Record<Order, string> = { up: "xác nhận tăng", down: "xác nhận giảm", open: "chưa xác nhận" };
const MACD: Record<Case, string> = { pos_up: "dương, trên Signal", pos_down: "dương, dưới Signal", neg_up: "âm, trên Signal", neg_down: "âm, dưới Signal" };

/** Each change of the week in a few words; what stayed as it was is not told. */
export function changesOf({ layers: [a, b], macd: [m, n], high, low, fell, back }: WeekRow): string[] {
  return [
    a && b && a !== b && `từ ${ORDER[a]} sang ${ORDER[b]}`,
    m && n && m !== n && `MACD tuần: từ ${MACD[m]} sang ${MACD[n]}`,
    high && `đóng cửa vượt đỉnh cũ ${num(high.level)} (${dmy(high.on)})`,
    low && `đóng cửa dưới đáy cũ ${num(low.level)} (${dmy(low.on)})`,
    fell && `lần đầu thấp hơn đỉnh ${num(fell.top)} (${dmy(fell.top_on)}) từ ${formatRatio(String(fell.floor), 0)}`,
    back && `về lại đỉnh cao nhất ${num(back.top)} (${dmy(back.on)})`,
  ].filter((t): t is string => !!t);
}

export function weekText(monday: string): string {
  const friday = new Date(`${monday}T00:00:00Z`);
  friday.setUTCDate(friday.getUTCDate() + 4);
  return `Tuần ${dmy(monday).slice(0, 5)} đến ${dmy(friday.toISOString().slice(0, 10))}`;
}

export function indexText(r: WeekRow | null): string {
  if (!r) return "Chưa có giá tuần này của VN-Index.";
  const now = [r.layers[1] && ORDER[r.layers[1]], r.macd[1] && `MACD tuần ${MACD[r.macd[1]]}`].filter(Boolean).join(", "), changes = changesOf(r);
  return `VN-Index ${num(r.close)}, tuần này ${signed(r.change)}${now ? `: ${now}` : ""}. ${changes.length ? `Thay đổi: ${changes.join("; ")}.` : "Không có gì đổi so với tuần trước."}`;
}

const SPEAKS: [keyof Records, string][] = [["week_up", "tuần xác nhận tăng"], ["week_down", "tuần xác nhận giảm"], ["high_closed", "đóng cửa vượt đỉnh cũ"], ["low_closed", "đóng cửa dưới đáy cũ"]];
/** What the monthly check says of these changes, the plain ones too, so that a change is not read as a signal. */
export const weekRecords = (records: Records): string | null =>
  SPEAKS.flatMap(([id, name]) => { const told = shortRecord(records[id], "20"); return told ? [`${name}: ${told}`] : []; }).join("; ") || null;

/** Đọc biểu đồ cuối tuần (Elliott, Bài 24, 30/12/2026): the tickers whose weekly picture changed, so the others need not be opened. Not a buy or sell signal. */
export function WeekRead() {
  const [board, setBoard] = useState<Board | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [mode, setMode] = useState<HeldMode>("all");
  useEffect(() => {
    let live = true;
    api<Board>("trend/week").then((v) => { if (live) setBoard(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const shown = board?.rows.filter((r) => inHeld(r.symbol, board.held, mode)) ?? [];
  return (
    <section className="surface" aria-label="Đọc biểu đồ cuối tuần">
      <h2>Đọc biểu đồ cuối tuần</h2>
      <p className="caption">Các mã theo dõi có gì đổi trong tuần vừa xong so với tuần trước. Mã không có trong bảng thì khung tuần vẫn như cũ, không cần mở biểu đồ.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!board && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {board && !board.week && <p className="notice">Kho giá dài hạn chưa đủ hai tuần.</p>}
      {board?.week && <>
        <h3>{weekText(board.week)}</h3>
        <p>{indexText(board.index)}</p>
        <HeldFilter mode={mode} onChange={setMode} unknown={board.held == null} />
        <p>{board.rows.length} trong {board.checked} mã có thay đổi.</p>
        <Short text={weekRecords(board.records)} />
        {shown.length > 0 && <RowList label="Mã có thay đổi trong tuần" interval="1W" columns={[["Tuần này", true], ["Thay đổi"]]}
          rows={shown.map((r) => { const changes = changesOf(r); return { key: r.symbol, symbol: r.symbol, line: `tuần này ${signed(r.change)} · ${changes.length} thay đổi`,
            cells: [<>{signed(r.change)}<div className="caption">giá {num(r.close)}</div></>, <>{changes.map((t) => <div key={t}>{t}</div>)}</>] }; })} />}
        {shown.length === 0 && board.rows.length > 0 && <p>Không có mã nào khớp bộ lọc.</p>}
        <p className="caption">Theo giá đóng cửa đã điều chỉnh (nghìn đồng), chỉ tính tuần đã xong.{board.missing.length > 0 && ` Chưa có giá tuần này: ${board.missing.join(", ")}.`} Dùng để xem lại, không phải tín hiệu mua bán.</p>
        <NotesButton>
          <p>Xác nhận tăng là giá đóng cửa tuần trên MA6, MA6 trên MA10; xác nhận giảm thì ngược lại; còn lại là chưa xác nhận. Đỉnh cũ, đáy cũ là chỗ giá đóng cửa đảo chiều từ 10%, trong 250 phiên. Mức thấp hơn đỉnh tính từ giá đóng cửa cao nhất trong kho,
            báo khi lần đầu qua 10%, 20%, 30% rồi 40%.</p>
          <p>Chuyển từ trạng thái này sang trạng thái khác của MACD tuần chưa đo riêng. Số đo của các thay đổi còn lại lấy từ Kiểm chứng quy tắc kỹ thuật, tính lại mỗi tháng.</p>
        </NotesButton>
      </>}
    </section>
  );
}
