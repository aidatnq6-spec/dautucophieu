"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ModelPortfolios } from "./model-portfolios";
import { PageTabs, TabPart } from "./page-tabs";
import { Sideways } from "./sideways";
import { ApiError, api, requestId } from "../lib/api";
import { formatRatio, formatVnd, groupDigitsInput, parseMoneyInput } from "../lib/format";
import { PROCESS_TABS } from "../lib/process-tabs";
import { FloorReturn, type OwnSpan } from "./floor-return";
import { STYLES, StrategyStyles } from "./strategy-styles";

type Choice = "margin" | "turnover" | "leverage" | "both";
type Debt = { average: string; interest: string };
export type Year = { year: number; reason: null; from: string; to: string; partial: boolean; gain: string; net: string; bought: string; sold: string; traded: string; average: string; own: string | null;
  margin: string | null; turnover: string; leverage: string | null; portfolio_return: string; own_return: string | null; fast: boolean; strategy: Choice | null; debt: Debt | null;
  debt_problem: "too_large" | null; trade_days: number };
type NoYear = { year: number; reason: "no_sessions" | "no_value" };
type Strategy = { choice: Choice; time: "daily" | "weekly" | "monthly"; max_loss: string; note: string;
  style: number | null; goal: string | null; method: string; skills: string; plan: string; capital: "own" | "loan" | null };
type Check = { id: string; status: "ok" | "mismatch" | "unknown"; text: string };
type Step = { id: string; name: string; href: string; what: string | null; last: string | null; months: number | null; due: string | null; status: "ok" | "overdue" | "never" };
type View = { versions: { debt: number; strategy: number; steps: number }; years: (Year | NoYear)[]; strategy: Strategy | null; checks: Check[]; steps: Step[]; against_floor: OwnSpan[] };
type Save = (part: "debt" | "strategy" | "steps", body: object) => Promise<string | null>;

const CHOICES: [Choice, string][] = [["margin", "Nắm giữ dài hạn, không vay"], ["turnover", "Mua bán năng động, không vay"], ["leverage", "Nắm giữ, có vay ký quỹ"], ["both", "Mua bán năng động và vay ký quỹ"]];
const NAME = Object.fromEntries(CHOICES) as Record<Choice, string>;
const NO_YEAR = { no_sessions: "chưa có phiên nào đủ giá để tính", no_value: "danh mục bình quân bằng 0" };
const CHECK = { ok: ["Khớp", "good"], mismatch: ["Lệch", "bad"], unknown: ["Chưa rõ", ""] } as const;
const STEP = { ok: ["Đã làm", "good"], overdue: ["Quá hạn", "bad"], never: ["Chưa làm", "warn"] } as const;
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const pct = (v: string) => formatRatio(v, 1);

export function sourceText(y: Year): string {
  if (y.debt_problem) return "Dư nợ bạn khai lớn hơn hoặc bằng danh mục bình quân nên không tính được vốn tự có; hãy xem lại số đã khai.";
  const open = y.debt ? "" : " Chưa khai vay ký quỹ nên chưa tính được đòn bẩy và lợi tức trên vốn tự có.";
  if (y.margin === null) return `Không có lệnh mua bán nào: lợi tức ${y.own_return ? `${pct(y.own_return)} trên vốn tự có` : `${pct(y.portfolio_return)} trên danh mục bình quân`} đến từ cổ phiếu đang giữ và cổ tức.${open}`;
  const head = `Biên lãi ${pct(y.margin)} × vòng quay ${pct(y.turnover)}`;
  return y.leverage && y.own_return ? `${head} × đòn bẩy ${pct(y.leverage)} = ${pct(y.own_return)} trên vốn tự có.` : `${head} = ${pct(y.portfolio_return)} trên danh mục bình quân.${open}`;
}

export function strategyText(y: Year): string {
  const name = y.strategy ? NAME[y.strategy] : `${y.fast ? "Mua bán năng động" : "Nắm giữ"}; ${y.debt_problem ? "số vay cần xem lại" : "chưa khai vay ký quỹ"}`;
  return y.partial && !y.fast ? `${name} (đến nay)` : name;
}

export function readDebt(average: string, interest: string): { ok: Debt } | { error: string } {
  const a = parseMoneyInput(average), i = parseMoneyInput(interest);
  if (a === null || Number(a) <= 0) return { error: "Dư nợ bình quân: nhập số đồng trên 0, hoặc bấm \"Tôi không vay\"." };
  return i === null ? { error: "Lãi vay đã trả: nhập số đồng, không phải trả thì ghi 0." } : { ok: { average: a, interest: i } };
}

export function stepText(s: Step): string {
  if (!s.last) return "chưa thấy lần nào";
  return `${dmy(s.last)} (${s.what})${s.due ? `, hạn làm lại ${dmy(s.due)}` : ""}`;
}

/** One saver per block, so a message stays beside what it is about. */
function useSaver(save: Save, part: "debt" | "strategy" | "steps") {
  const [message, setMessage] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  async function run(body: object): Promise<boolean> {
    setBusy(true); setSaved(false); setMessage(null);
    const error = await save(part, body);
    setBusy(false); setMessage(error); setSaved(error === null);
    return error === null;
  }
  const note = <>{message && <p className="errors" role="alert">{message}</p>}{saved && <p role="status" className="caption">Đã lưu.</p>}</>;
  return { run, busy, note, refuse: (text: string) => { setSaved(false); setMessage(text); } };
}

function Steps({ steps, save }: { steps: Step[]; save: Save }) {
  const saver = useSaver(save, "steps");
  const months = (change: Record<string, number> = {}) => Object.fromEntries(steps.filter((s) => s.months !== null).map((s) => [s.id, change[s.id] ?? s.months]));
  const open = steps.filter((s) => s.status !== "ok").length;
  return (
    <section className="surface" aria-label="Bảng 8 bước">
      <h2>Bảng 8 bước</h2>
      <p data-testid="ps-summary"><strong>{open ? `${open}/8 bước chưa làm hoặc quá hạn.` : "Cả 8 bước đều đã làm và còn trong hạn."}</strong></p>
      <table className="fv-table" aria-label="Tám bước quản lý danh mục">
        <thead><tr><th>Bước</th><th>Lần gần nhất</th><th>Làm lại sau</th><th>Tình trạng</th><th></th></tr></thead>
        <tbody>{steps.map((s, i) => <tr key={s.id}><td data-label="Bước">{i + 1}. <Link href={s.href}>{s.name}</Link></td><td data-label="Lần gần nhất">{stepText(s)}</td>
          <td data-label="Làm lại sau">{s.months === null ? "không có hạn" : <select aria-label={`Làm lại bước ${s.name} sau`} value={s.months} disabled={saver.busy}
            onChange={(e) => void saver.run({ months: months({ [s.id]: Number(e.target.value) }), mark: null })}>
            {[...new Set([1, 3, 6, 12, s.months])].sort((a, b) => a - b).map((m) => <option key={m} value={m}>{m} tháng</option>)}</select>}</td>
          <td data-label="Tình trạng"><span className={`pill ${STEP[s.status][1]}`}>{STEP[s.status][0]}</span></td>
          <td><button type="button" className="btn" disabled={saver.busy} aria-label={`Đã làm hôm nay: ${s.name}`} onClick={() => void saver.run({ months: months(), mark: s.id })}>Đã làm hôm nay</button></td></tr>)}</tbody>
      </table>
      {saver.note}
      <p className="caption">Theo quy trình 8 bước của My Portfolio buổi 1. Ngày lấy từ những gì bạn đã lưu trong ứng dụng, hoặc từ nút &quot;Đã làm hôm nay&quot;; chỉ mở trang thì không tính. Mặc định 6 tháng, theo nhịp
        của Rà soát 6 tháng. Bước quá hạn được nhắc một lần qua Telegram (khi bật gửi theo lịch); bước chưa làm lần nào thì không nhắc.</p>
    </section>
  );
}

function StrategyBlock({ view, save }: { view: View; save: Save }) {
  const s = view.strategy;
  const [form, setForm] = useState({ choice: s?.choice ?? "", time: s?.time ?? "", max_loss: s?.max_loss.replace(".", ",") ?? "", note: s?.note ?? "",
    style: s?.style ? String(s.style) : "", goal: s?.goal?.replace(".", ",") ?? "", method: s?.method ?? "", skills: s?.skills ?? "", plan: s?.plan ?? "", capital: s?.capital ?? "" });
  const saver = useSaver(save, "strategy");
  const edit = (change: Partial<typeof form>) => setForm((f) => ({ ...f, ...change }));
  function submit() {
    const loss = parseMoneyInput(form.max_loss);
    if (!form.choice || !form.time) return saver.refuse("Chọn chiến lược và thời gian dành cho thị trường.");
    if (loss === null || Number(loss) < 1 || Number(loss) > 100) return saver.refuse("Mức giảm chịu được: nhập số từ 1 đến 100.");
    const goal = form.goal.trim() ? parseMoneyInput(form.goal) : null;
    if (form.goal.trim() && (goal === null || Number(goal) <= 0 || Number(goal) > 100)) return saver.refuse("Lời mục tiêu: nhập số trên 0 đến 100, hoặc để trống.");
    void saver.run({ ...form, max_loss: loss, goal, style: form.style ? Number(form.style) : null, capital: form.capital || null });
  }
  return (
    <section className="surface" aria-label="Chiến lược đã chọn và việc đã làm">
      <h2>Chiến lược đã chọn và việc đã làm</h2>
      {!s && <p className="notice">Ghi chiến lược của bạn để đối chiếu với số thật trong sổ giao dịch.</p>}
      {view.checks.length > 0 && <ul className="co-list" aria-label="Đối chiếu">{view.checks.map((c) => <li key={c.id}><div className="row"><span className={`pill ${CHECK[c.status][1]}`}>{CHECK[c.status][0]}</span>
        <span>{c.text}</span></div></li>)}</ul>}
      <form style={{ marginTop: 16 }} onSubmit={(e) => { e.preventDefault(); submit(); }}>
        <div className="formgrid">
          <label className="field">Chiến lược<select aria-label="Chiến lược" value={form.choice} onChange={(e) => edit({ choice: e.target.value as Choice })}><option value="">Chưa chọn</option>
            {CHOICES.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label>
          <label className="field">Thời gian dành cho thị trường<select aria-label="Thời gian dành cho thị trường" value={form.time} onChange={(e) => edit({ time: e.target.value as Strategy["time"] })}><option value="">Chưa chọn</option>
            <option value="daily">Hằng ngày</option><option value="weekly">Hằng tuần</option><option value="monthly">Hằng tháng</option></select></label>
          <label className="field">Mức giảm chịu được (% từ đỉnh)<input inputMode="decimal" value={form.max_loss} placeholder="ví dụ 20" onChange={(e) => edit({ max_loss: e.target.value })} /></label>
          <label className="field">Ghi chú<input value={form.note} maxLength={1000} placeholder="vì sao chọn cách này" onChange={(e) => edit({ note: e.target.value })} /></label>
        </div>
        <details open={Boolean(s?.style || s?.goal || s?.method || s?.skills || s?.plan || s?.capital)}><summary>Bốn phần của một chiến lược (theo buổi 3)</summary>
          <div className="formgrid">
            <label className="field">Chiến lược của bài<select aria-label="Chiến lược của bài" value={form.style} onChange={(e) => edit({ style: e.target.value })}><option value="">Chưa chọn</option>
              {[1, 2, 3, 4, 5].map((id) => <option key={id} value={id}>{id}. {STYLES[id][0]}</option>)}</select></label>
            <label className="field">1. Mục tiêu: lời mỗi năm (%)<input inputMode="decimal" value={form.goal} placeholder="ví dụ 15" onChange={(e) => edit({ goal: e.target.value })} /></label>
            <label className="field">Nguồn vốn<select aria-label="Nguồn vốn" value={form.capital} onChange={(e) => edit({ capital: e.target.value as "" | "own" | "loan" })}><option value="">Chưa chọn</option>
              <option value="own">Tiền tích lũy, không chịu lãi</option><option value="loan">Có phần đi vay</option></select></label>
          </div>
          {([["method", "2. Cách làm", "chọn mã từ dưới lên hay từ trên xuống, giải ngân mấy lần, khi nào cân bằng lại"], ["skills", "3. Năng lực", "đang có gì, còn phải học gì"],
            ["plan", "4. Kế hoạch hành động", "đặt lệnh, theo dõi, làm gì khi kịch bản vĩ mô đổi"]] as const).map(([key, label, hint]) => <label key={key} className="field">{label}
            <textarea rows={2} maxLength={2000} value={form[key]} placeholder={hint} onChange={(e) => edit({ [key]: e.target.value })} /></label>)}
        </details>
        <div className="actions"><button type="submit" className="btn primary" disabled={saver.busy}>Lưu chiến lược</button></div>
        {saver.note}
      </form>
      <p className="caption">Đối chiếu với hai năm gần nhất. Mốc 200% một năm là của bài học. Đối chiếu, không phải khuyến nghị.</p>
    </section>
  );
}

function DebtForm({ y, save }: { y: Year; save: Save }) {
  const [average, setAverage] = useState(y.debt && y.debt.average !== "0" ? groupDigitsInput(y.debt.average) : "");
  const [interest, setInterest] = useState(y.debt && y.debt.average !== "0" ? groupDigitsInput(y.debt.interest) : "");
  const saver = useSaver(save, "debt");
  const send = (debt: Debt | null) => void saver.run({ year: y.year, debt });
  return (
    <details><summary>Vay ký quỹ năm {y.year}: {y.debt === null ? "chưa khai" : y.debt.average === "0" ? "không vay" : `dư nợ bình quân ${formatVnd(y.debt.average)}`}</summary>
      <form onSubmit={(e) => { e.preventDefault(); const r = readDebt(average, interest); if ("error" in r) saver.refuse(r.error); else send(r.ok); }}>
        <div className="formgrid">
          <label className="field">Dư nợ bình quân trong năm (đồng)<input inputMode="numeric" value={average} onChange={(e) => setAverage(groupDigitsInput(e.target.value))} /></label>
          <label className="field">Lãi vay đã trả (đồng)<input inputMode="numeric" value={interest} onChange={(e) => setInterest(groupDigitsInput(e.target.value))} /></label>
        </div>
        <div className="actions"><button type="submit" className="btn" disabled={saver.busy}>Lưu số vay {y.year}</button>
          <button type="button" className="btn" disabled={saver.busy} onClick={() => { setAverage(""); setInterest(""); send({ average: "0", interest: "0" }); }}>Tôi không vay năm {y.year}</button>
          {y.debt !== null && <button type="button" className="btn" disabled={saver.busy} onClick={() => { setAverage(""); setInterest(""); send(null); }}>Bỏ khai</button>}</div>
        {saver.note}
      </form>
    </details>
  );
}

/** Green for a gain, red for a loss (owner, 31/12/2026). */
export const gainTone = (v: string) => (Number(v) > 0 ? "positive" : Number(v) < 0 ? "negative" : "");

function Sources({ years, save }: { years: View["years"]; save: Save }) {
  return (
    <section className="surface" aria-label="Lợi nhuận của bạn đến từ đâu">
      <h2>Lợi nhuận của bạn đến từ đâu</h2>
      <p className="caption">Mỗi năm tách thành ba phần nhân với nhau: lãi trên mỗi đồng giao dịch, số lần quay vòng danh mục, và vốn vay.</p>
      {years.length === 0 && <p className="notice">Sổ giao dịch chưa có giao dịch nào.</p>}
      {years.map((y) => y.reason !== null ? <p key={y.year} className="notice">Năm {y.year}: {NO_YEAR[y.reason]}.</p> : <article key={y.year} aria-label={`Năm ${y.year}`}>
        <h3>Năm {y.year}{y.partial ? ` (${dmy(y.from)} đến ${dmy(y.to)})` : ""}: {strategyText(y)}</h3>
        <p data-testid={`ps-source-${y.year}`}>{sourceText(y)}</p>
        <table className="fv-table" aria-label={`Số của năm ${y.year}`}>
          <thead><tr><th className="num">Lãi{y.net !== y.gain ? " sau lãi vay" : ""}</th><th className="num">Mua</th><th className="num">Bán</th><th className="num">Danh mục bình quân</th><th className="num">Vốn tự có</th></tr></thead>
          <tbody><tr><td data-label={y.net !== y.gain ? "Lãi sau lãi vay" : "Lãi"} className={`num ${gainTone(y.net)}`}>{formatVnd(y.net)}</td><td data-label="Mua" className="num">{formatVnd(y.bought)}</td><td data-label="Bán" className="num">{formatVnd(y.sold)}</td>
            <td data-label="Danh mục bình quân" className="num">{formatVnd(y.average)}</td><td data-label="Vốn tự có" className="num">{y.own ? formatVnd(y.own) : "chưa tính được"}</td></tr></tbody>
        </table>
        <DebtForm key={JSON.stringify(y.debt)} y={y} save={save} />
      </article>)}
      <p className="caption">Lãi là giá trị cuối trừ giá trị đầu trừ tiền nộp ròng, gồm cả cổ phiếu chưa bán, cùng giá đã điều chỉnh với Hiệu quả danh mục nên cổ tức của mã giữ qua năm có thể rơi sang năm bên cạnh. Số
        này khác lợi suất ở Hiệu quả danh mục vì chia cho vốn bình quân. Vòng quay là trung bình của mua và bán chia danh mục bình quân (gồm tiền mặt). Năm chưa đủ 12 tháng không quy đổi ra cả năm. Tiền
        vay đã dùng để mua phải có trong sổ như tiền nộp thì số mới đúng. Theo My Portfolio buổi 1.</p>
    </section>
  );
}

/** Quy trình danh mục (26/12/2026): the eight steps, the chosen strategy against the ledger, and where each year's return came from. */
export function PortfolioProcess() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("process").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const save: Save = async (part, body) => {
    try {
      setView(await api<View>(`process/${part}`, { method: "PUT", body: { ...body, expected_version: view!.versions[part], request_id: requestId() } }));
      return null;
    } catch (e) { return e instanceof ApiError ? e.failure.message : "Lỗi lưu."; }
  };
  if (message) return <p className="errors" role="alert">{message}</p>;
  if (!view) return <p className="muted fx-loading" role="status">Đang tải…</p>;
  return (
    <PageTabs set={PROCESS_TABS} name="process-tab" label="Các phần của Quy trình danh mục" keep>
      <TabPart block="steps"><Steps steps={view.steps} save={save} /></TabPart>
      <TabPart block="strategy"><StrategyBlock view={view} save={save} /></TabPart>
      <TabPart block="styles"><StrategyStyles key={view.versions.strategy} /></TabPart>
      <TabPart block="models"><ModelPortfolios /></TabPart>
      <TabPart block="sideways"><Sideways /></TabPart>
      <TabPart block="sources"><Sources years={view.years} save={save} /></TabPart>
      <TabPart block="floor"><FloorReturn against={view.against_floor} /></TabPart>
    </PageTabs>
  );
}
