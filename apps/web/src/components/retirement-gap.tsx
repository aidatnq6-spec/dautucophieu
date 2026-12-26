"use client";
import { useEffect, useRef, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatVnd, groupDigitsInput, parseMoneyInput } from "../lib/format";

type Plan = { year: number; pension: string; pension_in: "today" | "then"; spending: string | null; lasts: number | null };
export type RetirementResult = { months: number; spending: string; pension: string; gap: string; gap_then: string; real_rate: string; forever: string | null; for_years: string | null; need: string | null; need_then: string | null;
  have: string | null; short: string | null; extra: string | null; spare: string | null; status: "covered" | "short" | "enough" | "no_capital" | "not_above_inflation" };
type Assumed = { value: string | null; date: string | null };
type View = { version: number; plan: Plan | null; default_spending: string | null; rate: Assumed; inflation: Assumed; contribution: string; missing: ("spending" | "rate" | "inflation")[]; result: RetirementResult | null };

const pct = (v: string) => `${v.replace(".", ",")}%`;
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const MISSING = { spending: "chi tiêu mỗi tháng (nhập ở đây hoặc ở Sức khỏe tài chính)", rate: "lãi tiền gửi 12 tháng (nhập tỷ suất ở Mục tiêu dòng tiền thụ động)", inflation: "CPI (nhập lạm phát ở Mục tiêu dòng tiền thụ động)" };

export type Form = { year: string; pension: string; pensionIn: "today" | "then"; spending: string; lasts: string };
export function readForm(f: Form): { ok: Plan } | { error: string } {
  const year = Number(f.year), lasts = f.lasts.trim() ? Number(f.lasts) : null;
  if (!/^\d{4}$/.test(f.year.trim()) || year < 2000 || year > 2120) return { error: "Năm nghỉ hưu: nhập năm, ví dụ 2045." };
  const pension = f.pension.trim() ? parseMoneyInput(f.pension) : "0", spending = f.spending.trim() ? parseMoneyInput(f.spending) : null;
  if (pension === null || pension.includes(".")) return { error: "Lương hưu dự kiến: nhập số đồng, hoặc để trống nếu không có." };
  if (f.spending.trim() && (spending === null || spending.includes(".") || spending === "0")) return { error: "Chi tiêu khi nghỉ: nhập số đồng lớn hơn 0, hoặc để trống." };
  if (lasts !== null && (!Number.isInteger(lasts) || lasts < 1 || lasts > 60)) return { error: "Số năm cần chi trả: từ 1 đến 60, hoặc để trống." };
  return { ok: { year, pension, pension_in: f.pensionIn, spending, lasts } };
}

export function gapText(r: RetirementResult): string {
  return r.status === "covered" ? `Lương hưu đủ cho chi tiêu, dư ${formatVnd(r.spare)} mỗi tháng theo giá hôm nay.`
    : `Mỗi tháng thiếu ${formatVnd(r.gap)} theo giá hôm nay: chi tiêu ${formatVnd(r.spending)}, lương hưu ${formatVnd(r.pension)}.`;
}

export function pathText(r: RetirementResult, contribution: string): string | null {
  const monthly = Number(contribution) > 0 ? `góp đều ${formatVnd(contribution)} mỗi tháng` : "không góp thêm";
  switch (r.status) {
    case "covered": return null;
    case "not_above_inflation": return "Tỷ suất giả định không vượt lạm phát nên không có mức vốn nào giữ nguyên được mãi; hãy nhập số năm cần chi trả.";
    case "no_capital": return "Nhập Tháp tài sản để biết bạn đang đi tới đâu.";
    case "enough": return `Vốn hiện có và ${monthly} đi tới khoảng ${formatVnd(r.have)} khi nghỉ: đủ mức cần.`;
    case "short": return `Vốn hiện có và ${monthly} đi tới khoảng ${formatVnd(r.have)} khi nghỉ: còn thiếu ${formatVnd(r.short)}${r.extra ? `, tương đương góp thêm ${formatVnd(r.extra)} mỗi tháng từ nay` : ""}.`;
  }
}

/** Khoảng thiếu khi nghỉ hưu (26/12/2026): what a pension will not cover, at today's prices, and the capital that would. */
export function RetirementGap({ refresh }: { refresh?: string }) {
  const [view, setView] = useState<View | null>(null);
  const [form, setForm] = useState<Form>({ year: "", pension: "", pensionIn: "today", spending: "", lasts: "" });
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const typed = useRef(false);  // a reload refreshes the figures; what is being typed stays
  useEffect(() => {
    let live = true;
    api<View>("passive-income/retirement").then((v) => {
      if (!live) return;
      setView(v); setMessage(null);
      if (v.plan && !typed.current) setForm({ year: String(v.plan.year), pension: formatVnd(v.plan.pension, { unit: false }), pensionIn: v.plan.pension_in,
        spending: v.plan.spending ? formatVnd(v.plan.spending, { unit: false }) : "", lasts: v.plan.lasts ? String(v.plan.lasts) : "" });
    }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [refresh]);
  const edit = (change: Partial<Form>) => { typed.current = true; setForm((f) => ({ ...f, ...change })); };
  async function save() {
    if (!view) return;
    const read = readForm(form);
    if ("error" in read) { setMessage(read.error); return; }
    setBusy(true);
    try {
      setView(await api<View>("passive-income/retirement", { method: "PUT", body: { ...read.ok, expected_version: view.version, request_id: requestId() } }));
      typed.current = false; setMessage(null);
    } catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); } finally { setBusy(false); }
  }
  const r = view?.result, path = r ? pathText(r, view!.contribution) : null;
  const from = (a: Assumed, stored: string) => (a.date ? `${stored} ngày ${dmy(a.date)}` : "bạn nhập ở Mục tiêu dòng tiền thụ động");
  return (
    <section aria-label="Khoảng thiếu khi nghỉ hưu">
      <h3>Khoảng thiếu khi nghỉ hưu</h3>
      <p className="caption">Khi nghỉ, lương hưu lo được bao nhiêu phần chi tiêu, phần còn thiếu mỗi tháng là bao nhiêu theo sức mua hôm nay, và cần bao nhiêu vốn để bù.</p>
      <form className="eb-form" onSubmit={(e) => { e.preventDefault(); void save(); }}>
        <label className="field">Năm nghỉ hưu<input inputMode="numeric" maxLength={4} value={form.year} disabled={!view} placeholder="ví dụ 2045" onChange={(e) => edit({ year: e.target.value.replace(/\D/g, "") })} /></label>
        <label className="field">Lương hưu dự kiến mỗi tháng (đ)<input inputMode="numeric" value={form.pension} disabled={!view} placeholder="để trống = không có" onChange={(e) => edit({ pension: groupDigitsInput(e.target.value) })} /></label>
        <label className="field">Lương hưu tính theo<select value={form.pensionIn} disabled={!view} onChange={(e) => edit({ pensionIn: e.target.value as Form["pensionIn"] })}>
          <option value="today">giá hôm nay</option><option value="then">số tiền của năm nghỉ</option></select></label>
        <label className="field">Chi tiêu khi nghỉ mỗi tháng, giá hôm nay (đ)<input inputMode="numeric" value={form.spending} disabled={!view}
          placeholder={view?.default_spending ? `để trống = ${formatVnd(view.default_spending)}` : "ví dụ 20.000.000"} onChange={(e) => edit({ spending: groupDigitsInput(e.target.value) })} /></label>
        <label className="field">Số năm cần chi trả<input inputMode="numeric" maxLength={2} value={form.lasts} disabled={!view} placeholder="để trống = giữ nguyên vốn" onChange={(e) => edit({ lasts: e.target.value.replace(/\D/g, "") })} /></label>
        <button type="submit" className="btn" disabled={!view || busy}>Tính khoảng thiếu</button>
      </form>
      {message && <p className="errors" role="alert">{message}</p>}
      {view?.plan && view.missing.length > 0 && <p className="notice">Chưa tính được vì thiếu {view.missing.map((m) => MISSING[m]).join("; ")}.</p>}
      {r && <>
        <p data-testid="rg-gap"><strong>{gapText(r)}</strong></p>
        {r.status !== "covered" && <dl className="eb-result">
          <div><dt>Vốn cần để giữ nguyên mãi</dt><dd data-testid="rg-forever">{r.forever ? formatVnd(r.forever) : "không có mốc"}</dd></div>
          {r.for_years && <div className="eb-main"><dt>Vốn cần cho {view!.plan!.lasts} năm, dùng hết</dt><dd data-testid="rg-years">{formatVnd(r.for_years)}</dd></div>}
          {r.months > 0 && <div><dt>Tính bằng tiền của năm {view!.plan!.year}</dt><dd className="caption">thiếu {formatVnd(r.gap_then)} mỗi tháng{r.need_then ? `, cần ${formatVnd(r.need_then)}` : ""}</dd></div>}
        </dl>}
        {path && <p data-testid="rg-path">{path}</p>}
        <p className="caption">Tỷ suất {pct(view!.rate.value!)}/năm ({from(view!.rate, "lãi tiền gửi 12 tháng")}), lạm phát {pct(view!.inflation.value!)}/năm ({from(view!.inflation, "CPI")}), nên lợi suất thực {pct(r.real_rate)}/năm, giữ
          nguyên cho cả trước và sau khi nghỉ. Nghỉ từ đầu năm {view!.plan!.year}; lương hưu và mức góp được coi là tăng theo lạm phát. Phép tính trên giả định của bạn, không phải dự báo hay khuyến nghị.</p>
      </>}
    </section>
  );
}
