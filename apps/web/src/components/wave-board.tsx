"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";
import { NotesButton, Short } from "./chart-notes";
import { WAVE_SHORT, balanceText, type Wave, WaveNotes, givenText, waveState } from "./first-wave";
import { HeldFilter, type HeldMode, inHeld } from "./held-filter";
import { RowList } from "./row-list";

type Row = Wave & { symbol: string; close: number };
type Board = { date: string | null; checked: number; waiting: Row[]; passed: Row[]; missing: string[]; held?: string[] | null };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);

function Waves({ rows, label }: { rows: Row[]; label: string }) {
  return <RowList label={label} interval="1D" columns={[["Đỉnh sóng 1", true], ["Lấy lại nhịp giảm trước"], ["Sóng 2 lùi lại", true], ["Đáy sóng 2", true], ["Giá đóng cửa", true], ["Tình trạng"]]}
    rows={rows.map((r) => ({ key: r.symbol, symbol: r.symbol, line: waveState(r),
      cells: [<>{num(r.top.price)}<div className="caption">{dmy(r.top.t)}</div></>, <>{balanceText(r)}<div className="caption">từ {num(r.before.price)}, {dmy(r.before.t)}</div></>, givenText(r), <>{num(r.low.price)}<div className="caption">{dmy(r.low.t)}</div></>, num(r.close), waveState(r)] }))} />;
}

/** Chờ vượt đỉnh sóng 1 (28/12/2026): the one wave sign of the Elliott course that measured apart from an ordinary day. A list with nobody in it is one line. */
export function WaveBoard() {
  const [board, setBoard] = useState<Board | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [mode, setMode] = useState<HeldMode>("all");
  useEffect(() => {
    let live = true;
    api<Board>("trend/waves").then((v) => { if (live) setBoard(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const shown = (rows: Row[]) => rows.filter((r) => inHeld(r.symbol, board?.held, mode));
  const parts = board ? [["Đang chờ vượt", board.waiting, "Không có mã nào đang chờ."], ["Vừa vượt trong 20 phiên", board.passed, "Không có mã nào vừa vượt."]] as const : [];
  const nobody = parts.every(([, rows]) => rows.length === 0);
  return (
    <section className="surface" aria-label="Chờ vượt đỉnh sóng 1">
      <h2>Chờ vượt đỉnh sóng 1</h2>
      <p className="caption">Sóng 1 là nhịp tăng từ 10% từ một đáy mới; sóng 2 là nhịp giảm sau đó mà không thủng đáy này. Cân bằng là sóng 1 đã lấy lại hết nhịp giảm trước nó. Bấm vào mã để mở biểu đồ của mã, tab Tra một mã.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!board && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {board && !board.date && <p className="notice">Kho giá dài hạn chưa có mã nào.</p>}
      {board?.date && <>
        <Short text={WAVE_SHORT} />
        {nobody ? <p>Hôm nay không có mã nào đang chờ, cũng không có mã nào vừa vượt trong 20 phiên.</p> : <>
          <HeldFilter mode={mode} onChange={setMode} unknown={board.held == null} />
          {parts.map(([title, rows, none]) => <div key={title}>
            <h3>{title}</h3>
            {shown(rows).length > 0 ? <Waves rows={shown(rows)} label={title} /> : <p>{rows.length > 0 ? "Không có mã nào khớp bộ lọc." : none}</p>}
          </div>)}</>}
        <p className="caption">Xét {board.checked} mã đến phiên {dmy(board.date)}, giá đóng cửa đã điều chỉnh (nghìn đồng).
          {board.missing.length > 0 && ` Chưa có giá phiên này: ${board.missing.join(", ")}.`} Không phải tín hiệu mua bán.</p>
        <NotesButton><WaveNotes /></NotesButton>
      </>}
    </section>
  );
}
