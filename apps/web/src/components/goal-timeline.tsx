"use client";
import { useEffect, useState } from "react";
import { Plus, Save, Trash2 } from "lucide-react";
import { ApiError, api, requestId } from "../lib/api";
import { formatVnd, groupDigitsInput, parseMoneyInput } from "../lib/format";
import { type BookLoan } from "./loan-calc";
import { bookLoanInput, paymentsByMonth, timeline, type GoalRow } from "./goal-timeline-calc";

type Stored = { id: string; name: string; due: string; amount: string; funded: string };
type Plan = { goals: Stored[]; available: string; monthly: string | null; loans_apart: boolean };
type View = { version: number; today: string; plan: Plan; profile_goals: Stored[]; average: { amount: string; months: string[] } | null; loans: BookLoan[] };

const vnd = (v: number) => (Math.round(v) < 0 ? `−${formatVnd(String(Math.round(-v)))}` : formatVnd(String(Math.round(v))));
const mmyy = (iso: string) => `${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const money = (v: string) => formatVnd(v, { unit: false });
const draftOf = (p: Plan) => ({ goals: p.goals.map((g) => ({ ...g, amount: money(g.amount), funded: g.funded === "0" ? "" : money(g.funded) })), available: p.available === "0" ? "" : money(p.available),
  monthly: p.monthly === null ? "" : money(p.monthly), loans_apart: p.loans_apart });
type Draft = ReturnType<typeof draftOf>;

/** The boxes as typed → the plan, or the first thing wrong with them. Blank available and funded are nothing set aside; blank monthly is the average. */
export function planOf(d: Draft): { ok: Plan } | { error: string } {
  const whole = (raw: string, blank: string | null) => { if (raw.trim() === "") return blank; const v = parseMoneyInput(raw); return v === null || v.includes(".") ? undefined : v; };
  const goals: Stored[] = [];
  for (const [i, g] of d.goals.entries()) {
    const amount = whole(g.amount, null), funded = whole(g.funded, "0"), label = g.name.trim() || `Mục tiêu ${i + 1}`;
    if (!g.name.trim()) return { error: `Mục tiêu ${i + 1}: chưa có tên.` };
    if (!g.due) return { error: `${label}: chưa có ngày cần tiền.` };
    if (!amount || Number(amount) <= 0) return { error: `${label}: số tiền cần là số đồng lớn hơn 0.` };
    if (funded === undefined) return { error: `${label}: số đã dành là số đồng, hoặc để trống.` };
    goals.push({ id: g.id, name: g.name.trim(), due: g.due, amount, funded: funded! });
  }
  const available = whole(d.available, "0"), monthly = whole(d.monthly, null);
  if (available === undefined || monthly === undefined) return { error: "Tiền có sẵn và tiền dư là số đồng, hoặc để trống." };
  return { ok: { goals, available: available!, monthly, loans_apart: d.loans_apart } };
}

export function rowText(r: GoalRow): string {
  if (r.short < 1) return `đủ, còn dư ${vnd(r.have - r.need)}`;
  return `thiếu ${vnd(r.short)}${r.alone ? ", vì tiền đã dùng cho mục tiêu trước" : ""}`;
}

/** Trục thời gian các mục tiêu lớn: the owner's goals with their days, against the money put by each month. Its own list: the profile is not touched. */
export function GoalTimeline({ refresh }: { refresh?: string } = {}) {
  const [view, setView] = useState<View | null>(null);
  const [d, setD] = useState<Draft | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const fail = (e: unknown, other: string) => setMessage(e instanceof ApiError ? e.failure.message : other);
  // A change elsewhere on the page reloads what the plan is set against; what is being typed stays.
  useEffect(() => { api<View>("goal-timeline").then((v) => { setView(v); setD((old) => old ?? draftOf(v.plan)); }, (e) => fail(e, "Lỗi tải.")); }, [refresh]);
  const change = (patch: Partial<Draft>) => { setSaved(false); setD((old) => (old ? { ...old, ...patch } : old)); };
  const row = (i: number, patch: Partial<Stored>) => d && change({ goals: d.goals.map((g, j) => (j === i ? { ...g, ...patch } : g)) });
  const read = d ? planOf(d) : null;
  async function save() {
    if (!view || !read) return;
    if ("error" in read) { setMessage(read.error); return; }
    setBusy(true); setMessage(null);
    try {
      const next = await api<View>("goal-timeline", { method: "PUT", body: { ...read.ok, expected_version: view.version, request_id: requestId() } });
      setView(next); setD(draftOf(next.plan)); setSaved(true);
    } catch (e) { fail(e, "Lỗi lưu."); } finally { setBusy(false); }
  }
  const plan = read && "ok" in read ? read.ok : null;
  const monthly = plan ? (plan.monthly ?? view?.average?.amount ?? null) : null;
  const inputs = (view?.loans ?? []).map((l) => ({ name: l.name, input: view ? bookLoanInput(l, view.today) : null }));
  const unread = inputs.filter((x) => x.input === null).map((x) => x.name);
  const result = plan && view && monthly !== null && plan.goals.length > 0 ? timeline({ today: view.today, start: Number(plan.available), monthly: Number(monthly),
    goals: plan.goals.map((g) => ({ ...g, amount: Number(g.amount), funded: Number(g.funded) })), loanPayments: plan.loans_apart ? paymentsByMonth(inputs.flatMap((x) => (x.input ? [x.input] : []))) : [] }) : null;
  return (
    <section className="surface" aria-label="Trục thời gian các mục tiêu lớn">
      <h2>Trục thời gian các mục tiêu lớn</h2>
      <p className="caption wrap">Xếp các khoản chi lớn, như sinh con, mua nhà, học phí, lên cùng một trục để thấy lúc nào thiếu tiền và thiếu bao nhiêu. Danh sách này để thử kế hoạch, không đổi hồ sơ tài chính hay số tiền dành cho cổ phiếu.</p>
      {!d && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && view && <form onSubmit={(e) => { e.preventDefault(); void save(); }}>
        <div className="formgrid">
          <label className="field">Tiền dư mỗi tháng (đ)<input inputMode="numeric" value={d.monthly} onChange={(e) => change({ monthly: groupDigitsInput(e.target.value) })} /></label>
          <label className="field">Tiền có sẵn dành cho các mục tiêu (đ)<input inputMode="numeric" value={d.available} onChange={(e) => change({ available: groupDigitsInput(e.target.value) })} /></label>
        </div>
        <p className="caption wrap" data-testid="gt-average">{view.average ? `Để trống tiền dư thì dùng bình quân thu trừ chi ${view.average.months.length} tháng gần nhất đã xong trong Thu chi hằng tháng: ${vnd(Number(view.average.amount))}.`
          : "Chưa có Thu chi hằng tháng nên cần nhập tiền dư."} Tiền có sẵn không gồm quỹ dự phòng và phần đã ghi ở từng mục tiêu.</p>
        {view.loans.length > 0 && <label className="choice"><input type="checkbox" checked={d.loans_apart} onChange={(e) => change({ loans_apart: e.target.checked })} />Tiền dư ở trên chưa trừ khoản trả nợ: trừ thêm theo lịch của sổ khoản vay</label>}
        {d.loans_apart && unread.length > 0 && <p className="notice pv-note">Chưa trừ được, cần dư nợ, lãi và số tháng còn lại: {unread.join(", ")}.</p>}
        {d.goals.map((g, i) => <fieldset key={g.id}><legend>{g.name.trim() || `Mục tiêu ${i + 1}`}</legend>
          <div className="formgrid">
            <label className="field">Tên<input maxLength={60} value={g.name} onChange={(e) => row(i, { name: e.target.value })} /></label>
            <label className="field">Ngày cần tiền<input type="date" value={g.due} onChange={(e) => row(i, { due: e.target.value })} /></label>
            <label className="field">Số tiền cần (đ)<input inputMode="numeric" value={g.amount} onChange={(e) => row(i, { amount: groupDigitsInput(e.target.value) })} /></label>
            <label className="field">Đã dành riêng (đ)<input inputMode="numeric" value={g.funded} onChange={(e) => row(i, { funded: groupDigitsInput(e.target.value) })} /></label>
          </div>
          <button type="button" className="btn text" aria-label={`Bỏ ${g.name.trim() || `mục tiêu ${i + 1}`}`} onClick={() => change({ goals: d.goals.filter((_, j) => j !== i) })}><Trash2 size={16} aria-hidden="true" />Bỏ mục tiêu</button>
        </fieldset>)}
        {message && <p className="errors" role="alert">{message}</p>}
        <div className="actions">
          <button type="button" className="btn" disabled={d.goals.length >= 20} onClick={() => change({ goals: [...d.goals, { id: requestId(), name: "", due: "", amount: "", funded: "" }] })}><Plus size={16} aria-hidden="true" />Thêm mục tiêu lớn</button>
          {d.goals.length === 0 && view.profile_goals.length > 0 && <button type="button" className="btn" onClick={() => change({ goals: draftOf({ ...view.plan, goals: view.profile_goals }).goals })}>Lấy {view.profile_goals.length} mục tiêu từ hồ sơ</button>}
          <button type="submit" className="btn primary" disabled={busy}><Save size={16} aria-hidden="true" />Lưu kế hoạch</button>
          {saved && <span role="status" className="caption">Đã lưu.</span>}
        </div>
      </form>}
      {!d && message && <p className="errors" role="alert">{message}</p>}
      {d && d.goals.length > 0 && read && "error" in read && <p className="muted" data-testid="gt-wait">{read.error}</p>}
      {plan && plan.goals.length > 0 && monthly === null && <p className="muted" data-testid="gt-wait">Nhập tiền dư mỗi tháng để xếp các mục tiêu.</p>}
      {result && <>
        {result.rows.length > 0 && <div className="tablewrap"><table className="fv-table" aria-label="Các mục tiêu theo thời gian">
          <thead><tr><th scope="col">Cần vào</th><th scope="col">Mục tiêu</th><th scope="col" className="num">Còn phải lo</th><th scope="col" className="num">Để dành được tới lúc đó</th><th scope="col">Kết quả</th></tr></thead>
          <tbody>{result.rows.map((r) => <tr key={r.id}><td>{mmyy(r.due)}</td><th scope="row" style={{ whiteSpace: "normal" }}>{r.name}</th><td className="num">{vnd(r.need)}</td><td className="num">{vnd(r.have)}</td>
            <td style={{ whiteSpace: "normal" }} className={r.short >= 1 ? "negative" : undefined}>{rowText(r)}</td></tr>)}</tbody>
        </table></div>}
        {result.rows.length > 0 && <p data-testid="gt-needed">{result.needed === null ? "Có mục tiêu đến hạn ngay tháng này mà tiền có sẵn chưa đủ: để dành thêm mỗi tháng không kịp."
          : <>Để đủ mọi mục tiêu đúng hạn cần dư <strong>{vnd(Math.ceil(result.needed))}</strong> mỗi tháng, đang tính {vnd(Number(monthly))}.</>}</p>}
        {result.past.length > 0 && <p className="caption">Đã qua ngày nên không tính: {result.past.join(", ")}.</p>}
        <p className="caption wrap">Tiền dư được coi là đều mỗi tháng, chưa tính lãi trên tiền để dành và chưa tính giá tăng. Một mục tiêu bị thiếu thì coi phần thiếu đến từ nguồn khác và đếm lại từ 0 cho mục tiêu sau. Đây là phép tính trên số bạn nhập, không phải dự báo.</p>
      </>}
    </section>
  );
}
