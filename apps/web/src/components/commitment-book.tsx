"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";

type Terms = { lt1: string | null; "1to5": string | null; gt5: string | null; total: string | null };
type Change = { pct: string; against: string; before: string } | null;
type Share = { pct: string | null; revenue: string | null; reason?: string } | null;
type Year = { year: string; source: string; capital: string | null; capital_prior: string | null; capital_change: Change; lease_pay: Terms;
  lease_recv: Terms; lease_gap: Terms; related_sales: string | null; related_purchases: string | null; related_sales_share: Share;
  contingent: { text: string; amount: string | null }[] };
type View = { symbol: string; version: number; years: Year[] };

const FIELDS: [string, string][] = [["capital", "Cam kết vốn (đầu tư, xây dựng, mua sắm)"], ["capital_prior", "Cam kết vốn đầu năm (cùng thuyết minh)"],
  ["lease_pay_lt1", "Thuê phải trả: dưới 1 năm"], ["lease_pay_1to5", "Thuê phải trả: 1–5 năm"], ["lease_pay_gt5", "Thuê phải trả: trên 5 năm"],
  ["lease_pay_total", "Thuê phải trả: tổng"], ["lease_recv_lt1", "Thuê sẽ thu: dưới 1 năm"], ["lease_recv_1to5", "Thuê sẽ thu: 1–5 năm"],
  ["lease_recv_gt5", "Thuê sẽ thu: trên 5 năm"], ["lease_recv_total", "Thuê sẽ thu: tổng"], ["related_sales", "Doanh thu bán cho bên liên quan"],
  ["related_purchases", "Mua từ bên liên quan"]];
const TERMS: [keyof Terms, string][] = [["lt1", "Dưới 1 năm"], ["1to5", "1–5 năm"], ["gt5", "Trên 5 năm"], ["total", "Tổng"]];

const num = (v: string, digits = 0) => Number(v).toLocaleString("vi-VN", { maximumFractionDigits: digits });
const ty = (v: string | null) => (v === null ? "—" : `${num(v)} tỷ`);
export const signedTy = (v: string | null) => (v === null ? "—" : `${Number(v) > 0 ? "+" : Number(v) < 0 ? "−" : ""}${num(String(Math.abs(Number(v))))} tỷ`);
export function changeText(c: Change): string {
  if (!c) return "—";
  const p = Number(c.pct) * 100;
  return `${p > 0 ? "+" : p < 0 ? "−" : ""}${num(String(Math.abs(p)), 1)}% so với ${c.against}: ${ty(c.before)}`;
}
export function shareText(s: Share): string {
  if (!s) return "—";
  return s.pct === null ? (s.reason ?? "—") : `${num(String(Number(s.pct) * 100), 1)}% doanh thu thuần (${ty(s.revenue)})`;
}

type Draft = { year: string; source: string; fields: Record<string, string>; contingent: { text: string; amount: string }[] };
const EMPTY: Draft = { year: "", source: "", fields: {}, contingent: [] };

type Schedule = "lease_pay" | "lease_recv";
type Proposed = { kind: Schedule; pages: number[]; lines: string[]; values: Partial<Record<keyof Terms, string>> };
type ProposalDoc = { id: string; tieu_de: string; ngay: string | null; source: string | null; proposed: Proposed[];
  left_out: { kind: Schedule; pages: number[]; reason: string }[]; unclear: number };
const SCHEDULE: Record<Schedule, string> = { lease_pay: "Tiền thuê phải trả", lease_recv: "Tiền thuê sẽ thu" };

/** The form fields a proposed schedule fills: its own terms only. */
export function proposalFields(kind: Schedule, values: Proposed["values"]): Record<string, string> {
  return Object.fromEntries(Object.entries(values).filter(([, v]) => v != null).map(([t, v]) => [`${kind}_${t}`, v as string]));
}
export function proposalSource(title: string, pages: number[]): string {
  const where = pages.length > 1 ? `trang ${pages[0]}–${pages[pages.length - 1]}` : `trang ${pages[0]}`;
  return `${title}, ${where} (đọc giúp từ văn bản đã lưu, đã đối chiếu tổng)`;
}

/** Sổ cam kết và nợ tiềm tàng: the owner copies each year's indirect notes; the app adds up and compares only what was typed. */
export function CommitmentBook({ symbol }: { symbol: string }) {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [draft, setDraft] = useState<Draft>(EMPTY);
  const [busy, setBusy] = useState(false);
  const [proposals, setProposals] = useState<ProposalDoc[] | null>(null);
  useEffect(() => { api<View>(`commitment-book/${symbol}`).then(setView, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, [symbol]);
  if (!view) return error ? <section className="surface" aria-label="Sổ cam kết và nợ tiềm tàng"><h2>Sổ cam kết và nợ tiềm tàng</h2><p className="muted">{error}</p></section> : null;

  function edit(y: Year) {
    const fields: Record<string, string> = {};
    if (y.capital) fields.capital = y.capital;
    if (y.capital_prior) fields.capital_prior = y.capital_prior;
    for (const s of ["lease_pay", "lease_recv"] as const) for (const [t] of TERMS) { const v = y[s][t]; if (v !== null) fields[`${s}_${t}`] = v; }
    if (y.related_sales) fields.related_sales = y.related_sales;
    if (y.related_purchases) fields.related_purchases = y.related_purchases;
    setDraft({ year: y.year, source: y.source, fields, contingent: y.contingent.map((c) => ({ text: c.text, amount: c.amount ?? "" })) });
    setError(null);
  }
  async function send(path: string, body: object, method: "PUT" | "POST") {
    setBusy(true); setError(null);
    try {
      setView(await api<View>(path, { method, body: { ...body, expected_version: view!.version, request_id: requestId() } }));
      return true;
    } catch (e) { setError(e instanceof ApiError ? e.failure.message : "Không lưu được."); return false; } finally { setBusy(false); }
  }
  async function propose() {
    setBusy(true); setError(null);
    try { setProposals((await api<{ documents: ProposalDoc[] }>(`commitment-book/${symbol}/proposals`)).documents); }
    catch (e) { setError(e instanceof ApiError ? e.failure.message : "Không đọc được văn bản đã lưu."); } finally { setBusy(false); }
  }
  function fill(d: ProposalDoc, p: Proposed) {
    setDraft({ ...draft, source: draft.source || proposalSource(d.tieu_de, p.pages), fields: { ...draft.fields, ...proposalFields(p.kind, p.values) } });
  }
  async function save() {
    if (!/^20\d{2}$/.test(draft.year.trim())) { setError("Năm theo dạng 2021."); return; }
    const fields = Object.fromEntries(Object.entries(draft.fields).filter(([, v]) => v.trim()));
    const contingent = draft.contingent.filter((c) => c.text.trim()).map((c) => ({ text: c.text, amount: c.amount.trim() || null }));
    if (await send(`commitment-book/${symbol}/${draft.year.trim()}`, { source: draft.source, fields, contingent }, "PUT")) setDraft(EMPTY);
  }

  return (
    <section className="surface" aria-label="Sổ cam kết và nợ tiềm tàng">
      <h2>Sổ cam kết và nợ tiềm tàng</h2>
      <p className="caption">Chép từ thuyết minh gián tiếp (cam kết, thuê hoạt động, nợ tiềm tàng, bên liên quan), tỷ đồng. Ứng dụng chỉ cộng và so các số bạn nhập:
        ba kỳ hạn phải ra đúng tổng, chênh lệch tiền thuê sẽ thu trừ phải trả, cam kết vốn so với đầu năm, doanh thu từ bên liên quan trên doanh thu thuần
        (VNDirect). Tiền thuê chưa chiết khấu. Lưu trên máy, không gửi đi đâu.</p>
      {view.years.map((y) => (
        <div key={y.year} data-testid="cb-year">
          <h3>Năm {y.year} <span className="caption">· {y.source}</span> <button type="button" className="btn text" onClick={() => edit(y)}>Sửa</button>
            {" "}<button type="button" className="btn text" disabled={busy} onClick={() => send(`commitment-book/${symbol}/${y.year}/delete`, {}, "POST")}>Xoá</button></h3>
          <ul className="quality-list">
            <li><strong>Cam kết vốn</strong> {ty(y.capital)} <span className="caption">— {changeText(y.capital_change)}</span></li>
            {y.related_sales !== null && <li><strong>Bán cho bên liên quan</strong> {ty(y.related_sales)} <span className="caption">— {shareText(y.related_sales_share)}</span></li>}
            {y.related_purchases !== null && <li><strong>Mua từ bên liên quan</strong> {ty(y.related_purchases)}</li>}
            {y.contingent.map((c, i) => <li key={i}><strong>Nợ tiềm tàng</strong> {c.text}{c.amount !== null ? ` — ${ty(c.amount)}` : " — không nêu số"}</li>)}
          </ul>
          <div className="tablewrap"><table className="fv-table fan-wide">
            <thead><tr><th>Thuê hoạt động</th>{TERMS.map(([k, l]) => <th key={k}>{l}</th>)}</tr></thead>
            <tbody>
              <tr><td>Sẽ thu (cho thuê)</td>{TERMS.map(([k]) => <td key={k}>{ty(y.lease_recv[k])}</td>)}</tr>
              <tr><td>Phải trả (đi thuê)</td>{TERMS.map(([k]) => <td key={k}>{ty(y.lease_pay[k])}</td>)}</tr>
              <tr><td>Chênh lệch</td>{TERMS.map(([k]) => <td key={k}>{signedTy(y.lease_gap[k])}</td>)}</tr>
            </tbody>
          </table></div>
        </div>
      ))}
      <div className="row"><button type="button" className="btn" disabled={busy} onClick={propose}>Đề xuất tiền thuê từ văn bản đã đọc</button></div>
      {proposals && (proposals.length === 0
        ? <p className="caption">Không thấy bảng tiền thuê theo kỳ hạn nào trong báo cáo tài chính đã đọc của {symbol}.</p>
        : <ul className="quality-list" data-testid="cb-proposals">{proposals.map((d) => <li key={d.id}>
          <strong>{d.tieu_de}</strong>
          {d.proposed.map((p, i) => <div key={i}>{SCHEDULE[p.kind]}: {TERMS.filter(([k]) => p.values[k] != null).map(([k, l]) => `${l.toLowerCase()} ${ty(p.values[k]!)}`).join(", ")}
            {" "}<button type="button" className="btn text" onClick={() => fill(d, p)}>Điền vào form</button></div>)}
          {d.left_out.map((p, i) => <div key={`l${i}`} className="caption">{SCHEDULE[p.kind]} ({p.pages.length > 1 ? `trang ${p.pages[0]}–${p.pages[p.pages.length - 1]}` : `trang ${p.pages[0]}`}): không đề xuất, {p.reason}.</div>)}
          {d.unclear > 0 && <div className="caption">{d.unclear} bảng khác có chữ &quot;thuê&quot; nhưng không rõ bên trả hay bên thu: không đề xuất.</div>}
        </li>)}</ul>)}
      {proposals && proposals.length > 0 && <p className="caption">Số đọc từ cột kỳ của báo cáo, chỉ khi các kỳ hạn cộng ra đúng tổng in trong bảng. Đọc lại bản gốc, chọn năm rồi mới lưu.</p>}
      <details open={view.years.length === 0 || Object.keys(draft.fields).length > 0}>
        <summary>{draft.year ? `Sửa năm ${draft.year}` : "Nhập một năm"}</summary>
        <div className="pp-form">
          <label className="field">Năm<input value={draft.year} onChange={(e) => setDraft({ ...draft, year: e.target.value })} placeholder="2021" /></label>
          <label className="field">Nguồn<input value={draft.source} onChange={(e) => setDraft({ ...draft, source: e.target.value })} placeholder="BCTC hợp nhất 2021, thuyết minh 39" /></label>
          {FIELDS.map(([k, l]) => <label key={k} className="field">{l}<input inputMode="decimal" value={draft.fields[k] ?? ""}
            onChange={(e) => setDraft({ ...draft, fields: { ...draft.fields, [k]: e.target.value } })} /></label>)}
        </div>
        {draft.contingent.map((c, i) => (
          <div className="pp-form" key={i}>
            <label className="field">Nợ tiềm tàng {i + 1}<input value={c.text} onChange={(e) => setDraft({ ...draft, contingent: draft.contingent.map((x, k) => (k === i ? { ...x, text: e.target.value } : x)) })} /></label>
            <label className="field">Số tiền (nếu có)<input inputMode="decimal" value={c.amount} onChange={(e) => setDraft({ ...draft, contingent: draft.contingent.map((x, k) => (k === i ? { ...x, amount: e.target.value } : x)) })} /></label>
          </div>
        ))}
        <div className="row"><button type="button" className="btn" onClick={() => setDraft({ ...draft, contingent: [...draft.contingent, { text: "", amount: "" }] })}>Thêm dòng nợ tiềm tàng</button>
          {" "}<button type="button" className="btn primary" disabled={busy} onClick={save}>Lưu năm</button>
          {" "}{draft.year && <button type="button" className="btn" onClick={() => setDraft(EMPTY)}>Huỷ</button>}</div>
      </details>
      {error && <p className="negative">{error}</p>}
    </section>
  );
}
