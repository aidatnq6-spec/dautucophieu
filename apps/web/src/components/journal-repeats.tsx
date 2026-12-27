"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDecimal, formatVnd } from "../lib/format";

type Mark = "real" | "repeat" | null;
type Group = { id: string; on: string; kind: string; symbol: string; reason: string; count: number; asset: string | null; ticker: string | null; qty: string | null; price: string | null;
  total: string | null; adjacent: boolean; mark: Mark };
type View = { version: number; groups: Group[] };
/** Sent after a mark is saved, so Hậu kiểm quyết định on the same page counts again. */
export const REPEATS_CHANGED = "journal-repeats-changed";
const KIND: Record<string, string> = { buy: "Mua", sell: "Bán", hold: "Đang giữ", view: "Nhận định" };
const day = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;

/** Identical lines of the imported journal: only the owner knows which are real orders and which were written twice. */
export function JournalRepeats({ entries }: { entries: number }) {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api<View>("journal/repeats").then(setView, (e) => setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải các dòng giống nhau.")); }, [entries]);
  async function mark(ids: string[], value: Mark) {
    if (!view) return;
    setBusy(true);
    try {
      setView(await api<View>("journal/repeats", { method: "PUT", body: { ids, mark: value, expected_version: view.version, request_id: requestId() } }));
      setMessage(null);
      window.dispatchEvent(new Event(REPEATS_CHANGED));
    } catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); } finally { setBusy(false); }
  }
  if (!view) return message ? <p className="errors" role="alert">{message}</p> : null;
  if (view.groups.length === 0) return null;
  const extra = view.groups.reduce((n, g) => n + g.count - 1, 0);
  const open = view.groups.filter((g) => g.mark === null).map((g) => g.id);
  const rest = (value: "real" | "repeat", label: string) => {
    if (window.confirm(`Đánh dấu ${open.length} nhóm chưa xem là "${label}"? Có thể đổi lại từng nhóm sau.`)) void mark(open, value);
  };
  return (
    <details className="surface" aria-label="Dòng giống hệt nhau">
      <summary><strong>Dòng giống hệt nhau trong nhật ký đã nhập</strong> · {view.groups.length} nhóm, dư {extra} dòng · {open.length ? `còn ${open.length} nhóm chưa xem` : "đã xem hết"}</summary>
      <p className="caption">Các dòng cùng ngày, lệnh, mã, số lượng, giá và lý do trong file cũ. Có thể là nhiều lệnh thật giống nhau, hoặc một lệnh bị ghi lặp; phần mềm không biết, hãy đối chiếu sao kê.
        Nhóm “ghi lặp” chỉ tính một lần trong Hậu kiểm quyết định; nhóm chưa xem và “lệnh thật” tính đủ. Không dòng nào bị xóa, và các số tổng của Nhật ký không đổi.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {open.length > 0 && <div className="actions">
        <button type="button" className="btn" disabled={busy} onClick={() => rest("real", "lệnh thật")}>Các nhóm chưa xem đều là lệnh thật</button>
        <button type="button" className="btn" disabled={busy} onClick={() => rest("repeat", "ghi lặp")}>Các nhóm chưa xem đều là ghi lặp</button></div>}
      <div className="tablewrap"><table aria-label="Nhóm dòng giống hệt nhau">
        <thead><tr><th>Ngày</th><th>Lệnh</th><th>Tài sản</th><th className="num">Số lượng</th><th className="num">Giá vốn</th><th className="num">Số lần</th><th>Trong file</th><th>Lý do</th><th>Đánh dấu</th></tr></thead>
        <tbody>{view.groups.map((g) => <tr key={g.id}>
          <td>{day(g.on)}</td><td>{KIND[g.kind] ?? g.kind} {g.ticker || g.symbol}</td><td>{g.asset ?? "—"}</td>
          <td className="num">{g.qty ? formatDecimal(g.qty, 0) : "—"}</td><td className="num">{formatVnd(g.price)}</td><td className="num">{g.count}</td>
          <td>{g.adjacent ? "liền nhau" : "cách nhau"}</td><td className="wrap">{g.reason || "—"}</td>
          <td><div className="actions" role="group" aria-label={`${KIND[g.kind] ?? g.kind} ${g.ticker || g.symbol} ${day(g.on)}`}>
            {([["real", "Lệnh thật"], ["repeat", "Ghi lặp"]] as const).map(([value, label]) =>
              <button key={value} type="button" className={`btn${g.mark === value ? " primary" : ""}`} aria-pressed={g.mark === value} disabled={busy}
                onClick={() => void mark([g.id], g.mark === value ? null : value)}>{label}</button>)}
          </div></td></tr>)}</tbody></table></div>
    </details>
  );
}
