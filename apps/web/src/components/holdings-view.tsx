"use client";
import { useState } from "react";
import { Minus, Pencil, Plus, Trash2, XCircle } from "lucide-react";
import { ApiError, api, requestId, type ApiFailure } from "../lib/api";
import { formatVnd, formatDay } from "../lib/format";
import { FormErrors } from "./form-errors";
import { LEDGER_ERRORS, TYPE_LABEL, TransactionForm, type LedgerEvent } from "./transaction-form";

export type Holding = { security_id: string; quantity: number; pending_quantity: number; total_cost: string; average_cost: string; blocked_by: string[] };

/** The ledger lines a holding is made of: its own, and the dividend receipts that name only their entitlement. */
export function linesOf(events: LedgerEvent[], symbol: string): LedgerEvent[] {
  const own = events.filter((e) => e.security_id === symbol);
  const actions = new Set(own.map((e) => e.action_id).filter(Boolean));
  return events.filter((e) => e.security_id === symbol || (!e.security_id && !!e.action_id && actions.has(e.action_id)));
}
const isTrade = (e: LedgerEvent) => e.type === "buy" || e.type === "sell";
type Task = { kind: "add"; type: "buy" | "sell"; symbol: string } | { kind: "lines"; symbol: string } | { kind: "edit"; line: LedgerEvent };

/** Cổ phiếu đang nắm giữ. Shares and cost always come from Sổ giao dịch, so adding, correcting and removing here all write to the ledger.
 * `open` is false while another form of the page is in use. */
export function HoldingsView({ positions, events, version, stale, open, onOpen, onSaved, onCancelLine }: { positions: Holding[]; events: LedgerEvent[]; version: number; stale: boolean;
  open: boolean; onOpen: () => void; onSaved: () => void; onCancelLine: (id: string) => void }) {
  const [task, setTask] = useState<Task | null>(null);
  const [failure, setFailure] = useState<ApiFailure | null>(null);
  const [busy, setBusy] = useState(false);
  const now = open ? task : null;
  const start = (t: Task) => { setFailure(null); setTask(t); onOpen(); };
  const close = () => setTask(null);
  const saved = () => { close(); onSaved(); };

  function edit(symbol: string) {
    const lines = linesOf(events, symbol);
    start(lines.length === 1 && isTrade(lines[0]) ? { kind: "edit", line: lines[0] } : { kind: "lines", symbol });
  }
  async function remove(symbol: string) {
    const count = linesOf(events, symbol).length, opening = events.some((e) => e.type === "opening_balance" && (e.positions as { security_id: string }[] | undefined)?.some((p) => p.security_id === symbol));
    if (!window.confirm(`Xóa ${symbol} khỏi sổ? ${count} dòng của mã này (mua, bán, cổ tức) sẽ bị hủy${opening ? ", và mã được bỏ khỏi số dư đầu kỳ" : ""}; tiền trong sổ và lãi/lỗ đã thực hiện được tính lại như chưa từng có các lệnh đó.\n\nNếu bạn đã bán thật, đừng xóa: hãy ghi lệnh Bán. Các dòng bị hủy có thể khôi phục ở Sổ giao dịch.`)) return;
    setBusy(true); setFailure(null);
    try {
      await api("ledger/holdings/remove", { method: "POST", body: { security_id: symbol, expected_version: version, request_id: requestId() } });
      saved();
    } catch (e) { if (e instanceof ApiError) setFailure({ ...e.failure, message: LEDGER_ERRORS[e.failure.code] ?? e.failure.message }); } finally { setBusy(false); }
  }
  return (
    <section className="surface">
      <div className="row"><h2>Cổ phiếu đang nắm giữ</h2>
        <button type="button" className="btn primary" disabled={stale} onClick={() => start({ kind: "add", type: "buy", symbol: "" })}><Plus size={16} aria-hidden="true" />Thêm cổ phiếu</button></div>
      <p className="caption">Số lượng và giá vốn tính từ Sổ giao dịch. Thêm và Mua thêm ghi một lệnh mua, Bán ghi một lệnh bán; Sửa mở các dòng sổ của mã; Xóa hủy các dòng đó, khôi phục được.</p>
      <FormErrors failure={failure} />
      {now?.kind === "add" && <div className="surface">
        {now.type === "sell" && <p className="caption">Sổ đang có {(positions.find((h) => h.security_id === now.symbol)?.quantity ?? 0).toLocaleString("vi-VN")} cổ phiếu {now.symbol} bán được.</p>}
        <TransactionForm key={`${now.type} ${now.symbol}`} initialType={now.type} initialTicker={now.symbol} ledgerVersion={version} events={events} editing={null} onSaved={saved} onCancel={close} /></div>}
      {now?.kind === "edit" && <div className="surface"><TransactionForm key={now.line.event_id} ledgerVersion={version} events={events} editing={now.line} onSaved={saved} onCancel={close} /></div>}
      {now?.kind === "lines" && <div className="surface">
        <h3>Sửa {now.symbol}: chọn dòng cần sửa</h3>
        <div className="tablewrap"><table aria-label={`Các dòng sổ của ${now.symbol}`}>
          <thead><tr><th>Ngày</th><th>Loại</th><th className="num">Số lượng</th><th className="num">Giá</th><th></th></tr></thead>
          <tbody>{linesOf(events, now.symbol).map((e) => <tr key={e.event_id}>
            <td>{formatDay(e.effective_at)}</td><td>{TYPE_LABEL[e.type] ?? e.type}</td><td className="num">{e.quantity?.toLocaleString("vi-VN") ?? ""}</td><td className="num">{formatVnd(e.price ?? null)}</td>
            <td>{isTrade(e) && <><button type="button" className="btn text" aria-label={`Sửa dòng ${formatDay(e.effective_at)} thứ tự ${e.sequence}`} onClick={() => start({ kind: "edit", line: e })}><Pencil size={15} aria-hidden="true" />Sửa</button>{" "}
              <button type="button" className="btn text" aria-label={`Hủy dòng ${formatDay(e.effective_at)} thứ tự ${e.sequence}`} onClick={() => onCancelLine(e.event_id)}><XCircle size={15} aria-hidden="true" />Hủy</button></>}</td>
          </tr>)}</tbody></table></div>
        {events.some((e) => e.type === "opening_balance") && <p className="caption">Phần có từ số dư đầu kỳ không nằm trong các dòng này.</p>}
        <div className="actions"><button type="button" className="btn" onClick={close}>Đóng</button></div></div>}
      {positions.length === 0 ? <p className="muted">Chưa có cổ phiếu trong sổ.</p> : (
        <div className="tablewrap"><table aria-label="Cổ phiếu đang nắm giữ">
          <thead><tr><th>Mã</th><th className="num">Số lượng</th><th className="num">Chờ về</th><th className="num">Giá vốn bình quân (đ/cp)</th><th className="num">Tổng giá vốn</th><th>Ghi chú</th><th>Thao tác</th></tr></thead>
          <tbody>{positions.map((h) => (
            <tr key={h.security_id} data-testid={`holding-${h.security_id}`}>
              <td><strong>{h.security_id}</strong></td><td className="num">{h.quantity.toLocaleString("vi-VN")}</td>
              <td className="num">{h.pending_quantity.toLocaleString("vi-VN")}</td>
              <td className="num" data-testid={`avg-${h.security_id}`}>{formatVnd(h.average_cost, { unit: false })}</td>
              <td className="num">{formatVnd(h.total_cost)}</td>
              <td className="wrap">{h.blocked_by.length ? `Có sự kiện chưa hỗ trợ: ${h.blocked_by.join(", ")}` : ""}</td>
              <td><button type="button" className="btn text" disabled={stale || busy} aria-label={`Mua thêm ${h.security_id}`} onClick={() => start({ kind: "add", type: "buy", symbol: h.security_id })}><Plus size={15} aria-hidden="true" />Mua thêm</button>{" "}
                <button type="button" className="btn text" disabled={stale || busy} aria-label={`Bán ${h.security_id}`} onClick={() => start({ kind: "add", type: "sell", symbol: h.security_id })}><Minus size={15} aria-hidden="true" />Bán</button>{" "}
                <button type="button" className="btn text" disabled={stale || busy} aria-label={`Sửa cổ phiếu ${h.security_id}`} onClick={() => edit(h.security_id)}><Pencil size={15} aria-hidden="true" />Sửa</button>{" "}
                <button type="button" className="btn text" disabled={stale || busy} aria-label={`Xóa cổ phiếu ${h.security_id}`} onClick={() => void remove(h.security_id)}><Trash2 size={15} aria-hidden="true" />Xóa</button></td>
            </tr>))}</tbody>
        </table></div>
      )}
    </section>
  );
}
