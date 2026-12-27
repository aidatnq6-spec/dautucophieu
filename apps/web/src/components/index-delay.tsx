"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, percent } from "../lib/format";

export type Told = { state: "ok"; on: string; months: number; moved: number; left: number | null } | { state: "before" | "late" | "waiting" };
type Spread = { count: number; ok: number; late: number; before: number; months: number | null; moved: number | null };
type Way = "week_ma10" | "week_order" | "macd_week" | "ma50_200" | "macd_month";
export type Delay = { date: string; turn: number; rows: { kind: "low" | "high"; on: string; close: number; next: string | null; ways: Record<Way, Told> }[]; ways: Record<Way, { low: Spread; high: Spread; changes: number }> };
type View = { reason: "no_index" } | ({ reason: null } & Delay);

export const WAYS: [Way, string][] = [["week_ma10", "Giá qua MA10 tuần"], ["week_order", "Tuần xác nhận (giá, MA6, MA10)"], ["macd_week", "MACD tuần qua Signal"], ["ma50_200", "MA50 qua MA200"], ["macd_month", "MACD tháng qua Signal"]];
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const signed = (v: number) => `${v > 0 ? "+" : ""}${percent(String(v))}`;
const months = (v: number) => formatDecimal(String(v), 1);
const GONE = { before: "đã ở phía này từ trước", late: "chưa kịp báo thì đã đảo chiều", waiting: "chưa báo" };

export const toldText = (t: Told): string => (t.state === "ok" ? `${months(t.months)} tháng, chỉ số đã ${signed(t.moved)}` : GONE[t.state]);
export function spreadText(s: Spread): string {
  if (s.months === null) return "không lần nào báo kịp";
  return `chậm ${months(s.months)} tháng, đã ${signed(s.moved!)}`;
}
export const restText = (s: Spread): string => [`${s.ok}/${s.count} lần báo kịp`, s.late ? `${s.late} lần lỡ` : "", s.before ? `${s.before} lần đã ở phía đó từ trước` : ""].filter(Boolean).join(", ");
export function tradeOff(d: Delay): string {
  const fast = d.ways.week_ma10, slow = d.ways.macd_month;
  return `Báo sớm thì đổi ý nhiều: từ 2009, giá đổi bên so với MA10 tuần ${fast.changes} lần, còn MACD tháng chỉ ${slow.changes} lần, trong khi mới có ${d.rows.length} đỉnh, đáy lớn.`;
}

/** Độ trễ khi xác nhận đỉnh, đáy (DHE Bài 09, 27/12/2026): how late five usual ways told VN-Index's large turns. Never a forecast. */
export function IndexDelay() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("history-stats/delay").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const v = view && view.reason === null ? view : null;
  return (
    <section className="surface" aria-label="Độ trễ khi xác nhận đỉnh, đáy VN-Index">
      <h2>Độ trễ khi xác nhận đỉnh, đáy VN-Index</h2>
      <p className="caption">Sau mỗi đỉnh, đáy lớn của VN-Index từ 2009 (đảo chiều từ 25%), từng cách xác nhận quen dùng báo chậm bao lâu và lúc đó chỉ số đã đi bao xa.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {view?.reason === "no_index" && <p className="notice">Chưa có đủ lịch sử VN-Index.</p>}
      {v && <>
        <p><strong>{tradeOff(v)}</strong></p>
        <table className="fv-table" aria-label="Độ trễ của từng cách">
          <thead><tr><th>Cách xác nhận</th><th>Sau đáy</th><th>Sau đỉnh</th><th className="num">Đổi bên từ 2009</th></tr></thead>
          <tbody>{WAYS.map(([id, name]) => <tr key={id}><td data-label="Cách xác nhận">{name}</td>
            {([["Sau đáy", v.ways[id].low], ["Sau đỉnh", v.ways[id].high]] as const).map(([label, s]) => <td key={label} data-label={label}>{spreadText(s)}<div className="caption">{restText(s)}</div></td>)}
            <td data-label="Đổi bên từ 2009" className="num">{v.ways[id].changes} lần</td></tr>)}</tbody>
        </table>
        <details>
          <summary>Xem từng đỉnh, đáy ({v.rows.length})</summary>
          {[...v.rows].reverse().map((r) => <div key={r.on}>
            <h3>{r.kind === "low" ? "Đáy" : "Đỉnh"} {dmy(r.on)}, {formatDecimal(String(r.close), 2)} điểm</h3>
            <ul>{WAYS.map(([id, name]) => { const t = r.ways[id];
              return <li key={id}>{name}: {toldText(t)}{t.state === "ok" && <span className="caption"> ({dmy(t.on)}{t.left !== null ? `, từ đó tới ${r.kind === "low" ? "đỉnh" : "đáy"} sau còn ${signed(t.left)}` : ""})</span>}.</li>; })}</ul>
          </div>)}
        </details>
        <p className="caption">Số ở bảng là mức đứng giữa của các lần báo kịp. Đỉnh, đáy chỉ biết sau khi đã qua, nên bảng cho biết cái giá của việc chờ xác nhận, không cho biết đỉnh, đáy tới. Rất ít lần, không phải dự báo. Giá đóng cửa đến {dmy(v.date)}.</p>
      </>}
    </section>
  );
}
