"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatVnd, parseMoneyInput } from "../lib/format";

type Reason = "asset" | "accumulation" | "spend" | "debt";
export type LoopMonth = { month: string; income: string; due: string | null; put_in: string; gap: string | null; status: "met" | "short" | "unknown" | "no_income" | null; untagged: string };
export type LoopYear = { year: number; taken: string; left: string; untagged: string; by: Record<Reason, string> };
type Withdrawal = { id: string; on: string; amount: string; reason: Reason | null };
type View = { version: number; share: string | null; reason: string | null; months: LoopMonth[]; missing: string[]; years: LoopYear[]; withdrawals: Withdrawal[] };

const REASONS: [Reason, string][] = [["asset", "Chuyển sang tài sản khác (tiền gửi, vàng, nhà đất…)"], ["accumulation", "Mua ở Kế hoạch tích sản"], ["spend", "Chi tiêu"], ["debt", "Trả nợ"]];
const LACKING: Record<string, string> = { no_cashflow: "chưa nhập Thu chi hằng tháng", no_ledger: "sổ giao dịch chưa có giao dịch nào",
  no_months: "chưa có tháng nào đã xong có Thu chi kể từ khi có sổ giao dịch" };
const my = (month: string) => `${month.slice(5, 7)}/${month.slice(0, 4)}`;
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const RECENT = 12;

export function readShare(raw: string): { ok: string | null } | { error: string } {
  if (!raw.trim()) return { ok: null };
  const v = parseMoneyInput(raw);
  return v === null || Number(v) <= 0 || Number(v) > 100 ? { error: "Tỷ lệ trích: nhập số trên 0 đến 100, hoặc để trống." } : { ok: v };
}

export function monthText(m: LoopMonth): string {
  if (m.status === "no_income") return "tháng không có thu nhập";
  if (m.status === null) return "chưa đặt tỷ lệ";
  if (m.status === "unknown") return `chưa kết luận: ${formatVnd(m.untagged)} rút ra chưa chọn mục đích`;
  if (m.status === "short") return `thiếu ${formatVnd(m.gap!.replace("-", ""))}`;
  return m.gap === "0" ? "đủ" : `đủ, dư ${formatVnd(m.gap)}`;
}

/** Months met out of the months judged; null when none can be judged. */
export function shareSummary(months: LoopMonth[]): string | null {
  const count = (s: LoopMonth["status"]) => months.filter((m) => m.status === s).length;
  const met = count("met"), judged = met + count("short"), open = count("unknown");
  if (judged + open === 0) return null;
  return `${met}/${judged} tháng đủ tỷ lệ${open ? `; ${open} tháng chưa kết luận` : ""}.`;
}

export function leftText(y: LoopYear): string {
  const parts = [["chi tiêu", y.by.spend], ["trả nợ", y.by.debt]].filter(([, v]) => v !== "0").map(([name, v]) => `${name} ${formatVnd(v)}`);
  const left = parts.length ? `trong đó ${formatVnd(y.left)} rời vòng đầu tư (${parts.join(", ")})` : y.untagged === "0" ? "không khoản nào rời vòng đầu tư" : "chưa thấy khoản nào rời vòng đầu tư";
  return `Năm ${y.year}: rút ${formatVnd(y.taken)}, ${left}${y.untagged === "0" ? "" : `; ${formatVnd(y.untagged)} chưa chọn mục đích`}.`;
}

const toForm = (v: View) => ({ share: v.share?.replace(".", ",") ?? "", reasons: Object.fromEntries(v.withdrawals.map((w) => [w.id, w.reason ?? ""])) as Record<string, Reason | ""> });

function Months({ rows, label }: { rows: LoopMonth[]; label: string }) {
  return (
    <table className="fv-table" aria-label={label}>
      <thead><tr><th>Tháng</th><th className="num">Thu nhập</th><th className="num">Phải trích</th><th className="num">Đã đưa vào</th><th>Kết quả</th></tr></thead>
      <tbody>{rows.map((m) => <tr key={m.month}><td data-label="Tháng">{my(m.month)}</td><td data-label="Thu nhập" className="num">{formatVnd(m.income)}</td>
        <td data-label="Phải trích" className="num">{formatVnd(m.due)}</td><td data-label="Đã đưa vào" className="num">{formatVnd(m.put_in)}</td><td data-label="Kết quả">{monthText(m)}</td></tr>)}</tbody>
    </table>
  );
}

/** Vòng lặp khép kín (26/12/2026): the share of each month's income really invested, and what each withdrawal was for. */
export function ClosedLoop() {
  const [view, setView] = useState<View | null>(null);
  const [form, setForm] = useState<ReturnType<typeof toForm> | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let live = true;
    api<View>("closed-loop").then((v) => { if (live) { setView(v); setForm(toForm(v)); } }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  async function save() {
    if (!view || !form) return;
    setSaved(false);
    const share = readShare(form.share);
    if ("error" in share) { setMessage(share.error); return; }
    setBusy(true);
    try {
      const reasons = Object.fromEntries(Object.entries(form.reasons).filter(([, r]) => r));
      const next = await api<View>("closed-loop", { method: "PUT", body: { share: share.ok, reasons, expected_version: view.version, request_id: requestId() } });
      setView(next); setForm(toForm(next)); setMessage(null); setSaved(true);
    } catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); } finally { setBusy(false); }
  }
  const edit = (next: Partial<NonNullable<typeof form>>) => { setSaved(false); setForm({ ...form!, ...next }); };
  const summary = view ? shareSummary(view.months) : null;
  return (
    <section className="surface" aria-label="Vòng lặp khép kín">
      <h2>Vòng lặp khép kín</h2>
      <p className="caption">Mỗi tháng đưa một phần thu nhập đã định vào đầu tư trước khi chi tiêu, và tiền đã vào đầu tư (gồm tiền bán, cổ tức) không quay về chi tiêu. Theo tài liệu Wealth
        Intelligence buổi 3.</p>
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && form && <>
        {summary && <p data-testid="cl-summary"><strong>{summary}</strong></p>}
        {view.reason ? <p className="notice">Chưa so được theo tháng: {LACKING[view.reason] ?? view.reason}.</p> : <>
          {view.share === null && <p className="notice">Đặt tỷ lệ trích để biết tháng nào đủ, tháng nào thiếu.</p>}
          <Months rows={view.months.slice(0, RECENT)} label="Tiền đưa vào đầu tư theo tháng" />
          {view.months.length > RECENT && <details><summary>Xem {view.months.length - RECENT} tháng trước đó</summary><Months rows={view.months.slice(RECENT)} label="Tiền đưa vào đầu tư các tháng trước" /></details>}
          {view.missing.length > 0 && <p className="notice">Chưa có Thu chi nên chưa so: {view.missing.map(my).join(", ")}.</p>}
        </>}
        {view.years.length > 0 && <ul className="bm-list" aria-label="Tiền rút theo năm">{view.years.map((y) => <li key={y.year}>{leftText(y)}</li>)}</ul>}
        <form onSubmit={(e) => { e.preventDefault(); void save(); }}>
          <div className="eb-form"><label className="field">Tỷ lệ trích cho đầu tư (% thu nhập)<input inputMode="decimal" value={form.share} placeholder="ví dụ 30" onChange={(e) => edit({ share: e.target.value })} /></label></div>
          {view.withdrawals.length > 0 ? <table className="fv-table" aria-label="Mục đích từng lần rút">
            <thead><tr><th>Ngày rút</th><th className="num">Số tiền</th><th>Để làm gì</th></tr></thead>
            <tbody>{view.withdrawals.map((w) => <tr key={w.id}><td data-label="Ngày rút">{dmy(w.on)}</td><td data-label="Số tiền" className="num">{formatVnd(w.amount)}</td>
              <td data-label="Để làm gì"><select style={{ maxWidth: "100%" }} aria-label={`Mục đích lần rút ngày ${dmy(w.on)}, ${formatVnd(w.amount)}`} value={form.reasons[w.id] ?? ""}
                onChange={(e) => edit({ reasons: { ...form.reasons, [w.id]: e.target.value as Reason | "" } })}>
                <option value="">Chưa chọn</option>{REASONS.map(([id, label]) => <option key={id} value={id}>{label}</option>)}</select></td></tr>)}</tbody>
          </table> : <p className="caption">Sổ giao dịch chưa có lần rút tiền nào.</p>}
          <div className="actions"><button type="submit" className="btn primary" disabled={busy}>Lưu tỷ lệ và mục đích</button>{saved && <span role="status" className="caption">Đã lưu.</span>}</div>
        </form>
        <p className="caption">Đã đưa vào là tiền nộp vào tài khoản chứng khoán cộng các lần mua ở Kế hoạch tích sản, trừ tiền rút. Tiền chuyển sang tài sản khác không bị trừ vì vẫn là đầu tư; tiền
          rút để mua ở Kế hoạch tích sản thì trừ, vì lần mua đã được cộng. Khoản chưa chọn mục đích tạm trừ. Tiền gửi ngân hàng nộp thẳng từ lương không thấy được vì Sổ tài sản không ghi ngày
          nộp. So sánh, không phải khuyến nghị.</p>
      </>}
      {message && <p className="errors" role="alert">{message}</p>}
    </section>
  );
}
