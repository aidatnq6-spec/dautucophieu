"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatRatio, formatVnd, groupDigitsInput, parseMoneyInput } from "../lib/format";
import { compact, niceTicks } from "./growth-path";

export type PlanRow = { month: string; plan: string | null; actual: string | null; taken_on: string | null; gap: string | null; ratio: string | null; state: "before" | "start" | "closed" | "running" | "missing" };
type Ahead = { month: string; plan: string };
type Plan = { monthly: string; raise_yearly: string; rate: string; capital: string; saved_on: string };
type View = { version: number; plan: Plan | null; earlier: Plan[]; capital: string | null; rows: PlanRow[]; ahead: Ahead[] };

const my = (month: string) => `${month.slice(5, 7)}/${month.slice(0, 4)}`;
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const pct = (v: string) => `${v.replace(".", ",")}%`;
const abs = (v: string) => v.replace("-", "");

export function readTerms(f: { monthly: string; raise: string; rate: string }): { ok: { monthly: string; raise_yearly: string; rate: string } } | { error: string } {
  const monthly = parseMoneyInput(f.monthly), rate = parseMoneyInput(f.rate), raise = f.raise.trim() ? parseMoneyInput(f.raise) : "0";
  if (monthly === null || monthly.includes(".")) return { error: "Góp mỗi tháng: nhập số đồng, 0 nếu không góp." };
  if (rate === null || raise === null || Number(rate) > 100 || Number(raise) > 100) return { error: "Lợi suất và mức tăng góp: nhập số từ 0 đến 100." };
  return { ok: { monthly, raise_yearly: raise, rate } };
}

/** Where the last closed month stands against the plan. */
export function planHeadline(rows: PlanRow[]): string {
  const last = rows.filter((r) => r.state === "closed").at(-1);
  if (!last) return "Chưa có tháng nào đã xong sau ngày chốt để so.";
  if (last.gap === "0") return `Cuối tháng ${my(last.month)}: đúng bằng kế hoạch.`;
  return `Cuối tháng ${my(last.month)}: ${last.gap!.startsWith("-") ? "thấp" : "cao"} hơn kế hoạch ${formatVnd(abs(last.gap!))}${last.ratio ? ` (${formatRatio(abs(last.ratio), 1)})` : ""}.`;
}

export function chartPoints(rows: PlanRow[], ahead: Ahead[]): { months: string[]; plan: (number | null)[]; actual: (number | null)[] } {
  const n = (v: string | null) => (v === null ? null : Number(v));
  return { months: [...rows.map((r) => r.month), ...ahead.map((a) => a.month)], plan: [...rows.map((r) => n(r.plan)), ...ahead.map((a) => Number(a.plan))],
    actual: [...rows.map((r) => n(r.actual)), ...ahead.map(() => null)] };
}

const W = 640, H = 220, L = 52, R = 14, T = 12, B = 26;

function Chart({ rows, ahead }: { rows: PlanRow[]; ahead: Ahead[] }) {
  const p = chartPoints(rows, ahead);
  const ticks = niceTicks(Math.max(1, ...[...p.plan, ...p.actual].filter((v): v is number => v !== null)));
  const x = (i: number) => L + ((W - L - R) * i) / Math.max(p.months.length - 1, 1), y = (v: number) => H - B - ((H - B - T) * v) / ticks[ticks.length - 1];
  const path = (s: (number | null)[]) => s.map((v, i) => (v === null ? "" : `${i && s[i - 1] !== null ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`)).join(" ");
  const step = Math.max(1, Math.ceil(p.months.length / 6));
  return (
    <svg viewBox={`0 0 ${W} ${H}`} role="img" className="gp-chart" style={{ width: "100%", height: "auto" }} aria-label="Kế hoạch và thực tế theo tháng, số liệu ở bảng bên dưới">
      {ticks.map((v) => <g key={v}><line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke="var(--line)" /><text x={L - 6} y={y(v) + 4} textAnchor="end" className="gp-tick">{compact(v)}</text></g>)}
      {p.months.map((m, i) => (i % step === 0 ? <text key={m} x={x(i)} y={H - 8} textAnchor={i === 0 ? "start" : x(i) > W - R - 34 ? "end" : "middle"} className="gp-tick">{my(m)}</text> : null))}
      <path d={path(p.plan)} fill="none" stroke="var(--brand)" strokeWidth={2} strokeDasharray="5 4" />
      <path d={path(p.actual)} fill="none" stroke="var(--warn-ink)" strokeWidth={2.5} />
      {p.actual.map((v, i) => (v === null ? null : <circle key={p.months[i]} cx={x(i)} cy={y(v)} r={3.5} fill="var(--warn-ink)" />))}
    </svg>
  );
}

const NOTE: Record<PlanRow["state"], string> = { before: "trước khi chốt", start: "tháng chốt", closed: "", running: "tháng đang chạy, chưa so", missing: "không có ảnh chụp" };

/** Kế hoạch và thực tế (26/12/2026): the plan the owner fixed, against Tháp tài sản month by month. */
export function WealthPlan({ monthly, rate, refresh }: { monthly: string; rate: string; refresh?: string }) {
  const [view, setView] = useState<View | null>(null);
  const [form, setForm] = useState<{ monthly: string; raise: string; rate: string } | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let live = true;
    api<View>("wealth-plan").then((v) => { if (live) { setView(v); setMessage(null); } }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [refresh]);
  async function fix() {
    if (!view || !form) return;
    const terms = readTerms(form);
    if ("error" in terms) { setMessage(terms.error); return; }
    setBusy(true);
    try {
      setView(await api<View>("wealth-plan", { method: "PUT", body: { ...terms.ok, expected_version: view.version, request_id: requestId() } }));
      setForm(null); setMessage(null);
    } catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); } finally { setBusy(false); }
  }
  const p = view?.plan;
  const field = (key: "monthly" | "raise" | "rate", label: string) => <label className="field">{label}<input inputMode="decimal" value={form![key]}
    onChange={(e) => setForm({ ...form!, [key]: key === "monthly" ? groupDigitsInput(e.target.value) : e.target.value })} /></label>;
  return (
    <section aria-label="Kế hoạch và thực tế">
      <h3>Kế hoạch và thực tế</h3>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && <>
        {p ? <>
          <p data-testid="wp-headline"><strong>{planHeadline(view.rows)}</strong></p>
          <p className="caption" data-testid="wp-plan">Kế hoạch chốt ngày {dmy(p.saved_on)}: vốn {formatVnd(p.capital)}, góp {formatVnd(p.monthly)}/tháng{p.raise_yearly !== "0" && `, tăng ${pct(p.raise_yearly)} mỗi năm`}, lợi suất giả định {pct(p.rate)}/năm.
            {view.earlier.length > 0 && ` Đã chốt lại ${view.earlier.length} lần; lần trước ngày ${dmy(view.earlier.at(-1)!.saved_on)}, lợi suất ${pct(view.earlier.at(-1)!.rate)}/năm.`}</p>
        </> : <p>Chưa chốt kế hoạch. Chốt một lần để mỗi tháng so tài sản thật với đường đã định.</p>}
        {view.rows.length > 0 && <>
          <Chart rows={view.rows} ahead={view.ahead} />
          <p className="caption">Nét đứt: kế hoạch. Nét liền: thực tế.</p>
          <details className="mc-table"><summary>Xem số liệu theo tháng</summary><table className="fv-table" aria-label="Kế hoạch và thực tế theo tháng">
            <thead><tr><th>Tháng</th><th className="num">Kế hoạch</th><th className="num">Thực tế</th><th className="num">Chênh lệch</th></tr></thead>
            <tbody>{view.rows.map((r) => <tr key={r.month}><td data-label="Tháng">{my(r.month)}{NOTE[r.state] && <div className="caption">{NOTE[r.state]}</div>}</td><td data-label="Kế hoạch" className="num">{formatVnd(r.plan)}</td>
              <td data-label="Thực tế" className="num">{formatVnd(r.actual)}{r.taken_on && <div className="caption">ngày {dmy(r.taken_on)}</div>}</td><td data-label="Chênh lệch" className="num">{formatVnd(r.gap)}</td></tr>)}</tbody></table></details>
        </>}
        {form ? <form onSubmit={(e) => { e.preventDefault(); void fix(); }}>
          <div className="gp-inputs">{field("monthly", "Góp mỗi tháng (đ)")}{field("raise", "Tăng góp mỗi năm theo kế hoạch (%)")}{field("rate", "Lợi suất kế hoạch (%/năm)")}</div>
          <p className="caption">Vốn bắt đầu là số hiện tại: {formatVnd(view.capital)} (Tháp tài sản trừ quỹ dự phòng).{p && " Kế hoạch đang dùng được giữ lại trong lịch sử."}</p>
          <div className="actions"><button type="submit" className="btn primary" disabled={busy}>Lưu kế hoạch</button><button type="button" className="btn" onClick={() => { setForm(null); setMessage(null); }}>Hủy</button></div>
        </form> : view.capital !== null ? <button type="button" className="btn" onClick={() => setForm({ monthly: groupDigitsInput(p?.monthly ?? monthly), raise: p && p.raise_yearly !== "0" ? p.raise_yearly.replace(".", ",") : "", rate: (p?.rate ?? rate).replace(".", ",") })}>{p ? "Chốt lại kế hoạch" : "Chốt kế hoạch"}</button>
          : <p className="notice">Cần Tháp tài sản theo từng lớp để có vốn bắt đầu.</p>}
        <p className="caption">Thực tế là ảnh chụp Tháp tài sản trừ quỹ dự phòng mỗi tháng, có từ 11/2026. Chênh lệch gồm cả tiền nộp vào, rút ra và giá lên xuống, không phải lợi suất. So sánh, không phải dự báo.</p>
      </>}
    </section>
  );
}
