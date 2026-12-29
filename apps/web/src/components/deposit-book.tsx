"use client";
import { useEffect, useState, type ReactNode } from "react";
import { Check, Pencil, Plus, Trash2, X } from "lucide-react";
import { ApiError, api, requestId } from "../lib/api";
import { formatRatio, formatVnd, groupDigitsInput, parseMoneyInput } from "../lib/format";
import { FundCheck } from "./funds-view";
import { type Purpose, type PurposesView, PurposeSelect } from "./money-purposes";
import { GoldPriceNotes, shopOf, type GoldPriceMoves } from "./gold-price-note";

type Account = { id: string; name: string; amount: string; liquid: boolean };
type Deposit = { id: string; bank: string; matures: string; principal: string; rate: string | null; interest: string | null;
  payout: "end" | "upfront"; locked: boolean };
type Holding = { id: string; name: string; amount: string };
type Bond = Holding & { rate: string | null; fund: string | null; units: string | null };
type BondValue = { id: string; cost: string; value: string; source: "nav" | "no_nav" | "amount"; fund?: string; nav?: string; nav_date?: string;
  stale?: boolean; change?: string };
type Gold = Holding & { kind: string | null; chi: string | null };
type GoldValue = { id: string; cost: string; value: string; source: "price" | "no_price" | "amount"; kind?: string; buy_per_chi?: string; break_even?: string;
  as_of?: string; stale?: boolean; change?: string };
type Holdings = { bonds: Bond[]; gold: Gold[]; crypto: Holding[] };
type Month = { month: string; count: number; principal: string; interest: string; missing_interest: number };
type Liquidity = { now: string; ledger_cash: string; ledger_cash_counted: boolean; accounts_liquid: string; reserve: string; status: "enough" | "short"; short: string | null;
  maturing_90d: string; not_now: { accounts: string; locked: string; unlocked: string; overdue: string } };
export type LadderRow = { bucket: "now" | "within_3m" | "3_12m" | "over_12m" | "overdue" | "not_liquid"; amount: string; count: number; locked: string;
  share: string | null };
type Ladder = { rows: LadderRow[]; total: string; cash_equivalent: string; within_3m_until: string; within_12m_until: string };
type View = { version: number; ladder: Ladder; book: { accounts: Account[]; deposits: Deposit[]; count_ledger_cash: boolean; reserve: string | null } & Holdings;
  calendar: { months: Month[]; due_soon: string[]; overdue: string[] }; liquidity: Liquidity; profile_reserve: string;
  bond_values: BondValue[]; nav_source: string | null; gold_values: GoldValue[]; gold_kinds: string[]; gold_source: string | null;
  gold_as_of: string | null; gold_moves?: GoldPriceMoves };

const dmy = (iso: string) => iso.split("-").reverse().join("/");

/** The ladder's row names, with the day each boundary falls on. */
export function ladderLabel(bucket: LadderRow["bucket"], l: { within_3m_until: string; within_12m_until: string }): string {
  return { now: "Rút ngay", within_3m: `Đến hạn trong 3 tháng (đến ${dmy(l.within_3m_until)})`,
    "3_12m": `Đến hạn sau 3 đến 12 tháng (đến ${dmy(l.within_12m_until)})`, over_12m: "Đến hạn sau hơn 12 tháng",
    overdue: "Đã qua ngày đáo hạn, chưa cập nhật", not_liquid: "Tài khoản chưa rút được" }[bucket];
}

/** Rows as typed: money grouped with dots, rate with a comma, blanks kept blank. */
export type AccountDraft = Account;
export type DepositDraft = Omit<Deposit, "rate" | "interest"> & { rate: string; interest: string };
export type HoldingDraft = Holding;
export type BondDraft = Holding & { rate: string; fund: string; units: string };
export type GoldDraft = Holding & { kind: string; chi: string };
type HoldingDrafts = { bonds: BondDraft[]; gold: GoldDraft[]; crypto: HoldingDraft[] };
const NO_HOLDINGS: HoldingDrafts = { bonds: [], gold: [], crypto: [] };

const money = (v: string) => formatVnd(v, { unit: false });
const toAccountDraft = (a: Account): AccountDraft => ({ ...a, amount: money(a.amount) });
const toDepositDraft = (d: Deposit): DepositDraft => ({ ...d, principal: money(d.principal), interest: d.interest === null ? "" : money(d.interest),
  rate: d.rate === null ? "" : d.rate.replace(".", ",") });
/** "1837.42" → "1.837,42": the đồng grouping with a decimal comma, as the fund apps show units and NAV. */
const decimalText = (v: string) => { const [i, f] = v.split("."); return money(i) + (f ? `,${f}` : ""); };
const whole = (raw: string) => { const v = parseMoneyInput(raw); return v !== null && !v.includes(".") ? v : null; };
const toHoldingDrafts = (b: Holdings): HoldingDrafts => ({
  bonds: b.bonds.map((x) => ({ ...x, amount: money(x.amount), rate: x.rate === null ? "" : x.rate.replace(".", ","), fund: x.fund ?? "",
    units: x.units === null ? "" : decimalText(x.units) })),
  gold: b.gold.map((x) => ({ ...x, amount: money(x.amount), kind: x.kind ?? "", chi: x.chi === null ? "" : decimalText(x.chi) })), crypto: b.crypto.map((x) => ({ ...x, amount: money(x.amount) })) });
const LIST_NAME = { bonds: "Trái phiếu", gold: "Vàng", crypto: "Tiền số" } as const;

/** The book the API takes, or the first row that cannot be saved, named by its place in the table. Blank rate or interest = unknown (null). */
export function bookPayload(accounts: AccountDraft[], deposits: DepositDraft[], holdings: HoldingDrafts = NO_HOLDINGS):
  { ok: { accounts: Account[]; deposits: Deposit[] } & Holdings } | { error: string } {
  const outAccounts: Account[] = [];
  for (const [i, a] of accounts.entries()) {
    if (!a.name.trim()) return { error: `Tài khoản ${i + 1}: nhập tên.` };
    const amount = whole(a.amount);
    if (amount === null) return { error: `Tài khoản ${i + 1}: nhập số tiền (đồng).` };
    outAccounts.push({ id: a.id, name: a.name.trim(), amount, liquid: a.liquid });
  }
  const outDeposits: Deposit[] = [];
  for (const [i, d] of deposits.entries()) {
    const n = `Sổ ${i + 1}`;
    if (!d.bank.trim()) return { error: `${n}: nhập tên ngân hàng.` };
    if (!d.matures) return { error: `${n}: chọn ngày đáo hạn.` };
    const principal = whole(d.principal);
    if (principal === null || principal === "0") return { error: `${n}: nhập tiền gốc (đồng, lớn hơn 0).` };
    const rate = d.rate.trim() ? parseMoneyInput(d.rate) : null;
    if (d.rate.trim() && (rate === null || Number(rate) > 30)) return { error: `${n}: lãi suất từ 0 đến 30%/năm, hoặc để trống.` };
    const interest = d.interest.trim() ? whole(d.interest) : null;
    if (d.interest.trim() && interest === null) return { error: `${n}: lãi dự kiến là số đồng, hoặc để trống.` };
    outDeposits.push({ id: d.id, bank: d.bank.trim(), matures: d.matures, principal, rate, interest, payout: d.payout, locked: d.locked });
  }
  const out: Holdings = { bonds: [], gold: [], crypto: [] };
  for (const list of ["bonds", "gold", "crypto"] as const) {
    for (const [i, h] of holdings[list].entries()) {
      const n = `${LIST_NAME[list]} ${i + 1}`;
      if (!h.name.trim()) return { error: `${n}: nhập tên.` };
      const amount = whole(h.amount);
      if (amount === null) return { error: `${n}: nhập số tiền (đồng).` };
      if (list === "crypto") { out.crypto.push({ id: h.id, name: h.name.trim(), amount }); continue; }
      if (list === "gold") {
        const g = h as GoldDraft;
        if (!g.kind !== !g.chi.trim()) return { error: `${n}: chọn cả loại giá và số chỉ, hoặc để trống cả hai.` };
        const chi = g.kind ? parseMoneyInput(g.chi) : null;
        if (g.kind && (chi === null || Number(chi) <= 0 || (chi.split(".")[1] ?? "").length > 2)) {
          return { error: `${n}: số chỉ lớn hơn 0, tối đa 2 chữ số thập phân.` };
        }
        out.gold.push({ id: h.id, name: h.name.trim(), amount, kind: g.kind || null, chi });
        continue;
      }
      const raw = (h as BondDraft).rate.trim();
      const rate = raw ? parseMoneyInput(raw) : null;
      if (raw && (rate === null || Number(rate) > 30)) return { error: `${n}: lợi suất từ 0 đến 30%/năm, hoặc để trống.` };
      const b = h as BondDraft;
      const fund = b.fund.trim().toUpperCase();
      if (!fund !== !b.units.trim()) return { error: `${n}: nhập cả mã quỹ và số đơn vị, hoặc để trống cả hai.` };
      if (fund && !/^[A-Z0-9][A-Z0-9-]{1,15}$/.test(fund)) return { error: `${n}: mã quỹ như trên Fmarket, ví dụ VFF hoặc VCBF-FIF.` };
      const units = fund ? parseMoneyInput(b.units) : null;
      if (fund && (units === null || Number(units) <= 0 || (units.split(".")[1] ?? "").length > 2)) {
        return { error: `${n}: số đơn vị lớn hơn 0, tối đa 2 chữ số thập phân.` };
      }
      out.bonds.push({ id: h.id, name: h.name.trim(), amount, rate, fund: fund || null, units });
    }
  }
  return { ok: { accounts: outAccounts, deposits: outDeposits, ...out } };
}

/** Quỹ dự phòng as typed: whole đồng, or blank = the confirmed profile's figure (null). */
export function reservePayload(raw: string): { ok: string | null } | { error: string } {
  if (!raw.trim()) return { ok: null };
  const v = whole(raw.trim());
  return v === null ? { error: "Quỹ dự phòng: nhập số đồng, hoặc để trống để theo hồ sơ." } : { ok: v };
}

/** The rows with this one saved: an edited row keeps its place, a new one goes last. */
export function upsertRow<T extends { id: string }>(rows: T[], row: T): T[] {
  return rows.some((r) => r.id === row.id) ? rows.map((r) => (r.id === row.id ? row : r)) : [...rows, row];
}

export function removeRow<T extends { id: string }>(rows: T[], id: string): T[] {
  return rows.filter((r) => r.id !== id);
}

type Drafts = { accounts: AccountDraft[]; deposits: DepositDraft[] } & HoldingDrafts;
type ListKey = keyof Drafts;
type AnyDraft = AccountDraft | DepositDraft | HoldingDraft | BondDraft;
type Editing = { list: ListKey; draft: AnyDraft; isNew: boolean } | null;
type Field = { key: string; label: string; aria: string; kind: "text" | "money" | "rate" | "units" | "choice" | "date" | "check" | "payout"; max?: number; dash?: boolean; hint?: string;
  optional?: boolean; yes?: string; no?: string };

const NAME_FIELD = (max: number): Field => ({ key: "name", label: "Tên", aria: "Tên", kind: "text", max });
const AMOUNT: Field = { key: "amount", label: "Số tiền (đ)", aria: "Số tiền", kind: "money" };
const FIELDS: Record<ListKey, Field[]> = {
  accounts: [NAME_FIELD(60), AMOUNT, { key: "liquid", label: "Rút ngay", aria: "Rút ngay", kind: "check", yes: "rút ngay", no: "chưa rút được" }],
  deposits: [{ key: "bank", label: "Ngân hàng", aria: "Ngân hàng", kind: "text", max: 40 },
    { key: "matures", label: "Đáo hạn", aria: "Ngày đáo hạn", kind: "date" },
    { key: "principal", label: "Gốc (đ)", aria: "Tiền gốc", kind: "money" },
    { key: "rate", label: "Lãi suất %/năm", aria: "Lãi suất", kind: "rate", optional: true },
    { key: "interest", label: "Lãi dự kiến (đ)", aria: "Lãi dự kiến", kind: "money", optional: true },
    { key: "payout", label: "Trả lãi", aria: "Cách trả lãi", kind: "payout" },
    { key: "locked", label: "Phong tỏa", aria: "Phong tỏa đến hạn", kind: "check", yes: "phong tỏa", no: "không" }],
  bonds: [NAME_FIELD(80), { key: "amount", label: "Vốn đã mua (đ)", aria: "Vốn đã mua", kind: "money" },
    { key: "fund", label: "Mã quỹ", aria: "Mã quỹ", kind: "text", max: 16, dash: true, hint: "nếu là chứng chỉ quỹ" }, { key: "units", label: "Số đơn vị", aria: "Số đơn vị", kind: "units", dash: true, hint: "nếu là chứng chỉ quỹ" },
    { key: "rate", label: "Lợi suất %/năm", aria: "Lợi suất", kind: "rate", optional: true }],
  gold: [NAME_FIELD(80), { key: "amount", label: "Vốn đã mua (đ)", aria: "Vốn đã mua", kind: "money" },
    { key: "kind", label: "Loại giá", aria: "Loại giá", kind: "choice", dash: true },
    { key: "chi", label: "Số chỉ", aria: "Số chỉ", kind: "units", dash: true, hint: "nếu tính theo giá" }],
  crypto: [NAME_FIELD(80), AMOUNT],
};
const TABLE_NAME: Record<ListKey, string> = { accounts: "Tài khoản tiền mặt", deposits: "Sổ tiền gửi", ...LIST_NAME };
const ROW_NAME: Record<ListKey, string> = { accounts: "tài khoản", deposits: "sổ", bonds: "trái phiếu", gold: "vàng", crypto: "tiền số" };
const ADD_LABEL: Record<ListKey, string> = { accounts: "Thêm tài khoản", deposits: "Thêm sổ", bonds: "Thêm dòng trái phiếu", gold: "Thêm dòng vàng",
  crypto: "Thêm dòng tiền số" };
const MAX_ROWS: Record<ListKey, number> = { accounts: 30, deposits: 100, bonds: 30, gold: 30, crypto: 30 };
const EMPTY: Record<ListKey, () => AnyDraft> = {
  accounts: () => ({ id: requestId(), name: "", amount: "", liquid: true }),
  deposits: () => ({ id: requestId(), bank: "", matures: "", principal: "", rate: "", interest: "", payout: "end", locked: true }),
  bonds: () => ({ id: requestId(), name: "", amount: "", rate: "", fund: "", units: "" }),
  gold: () => ({ id: requestId(), name: "", amount: "", kind: "", chi: "" }),
  crypto: () => ({ id: requestId(), name: "", amount: "" }),
};
const toDrafts = (b: View["book"]): Drafts => ({ accounts: b.accounts.map(toAccountDraft), deposits: b.deposits.map(toDepositDraft), ...toHoldingDrafts(b) });
const field = (row: AnyDraft, key: string) => (row as unknown as Record<string, string | boolean>)[key];

/** A saved value as read: a blank rate or interest is "chưa nhập", never 0. */
function shown(f: Field, v: string | boolean) {
  if (f.kind === "check") return v ? f.yes : <span className="muted">{f.no}</span>;
  if (f.kind === "payout") return v === "upfront" ? "Đầu kỳ (đã nhận)" : "Cuối kỳ";
  const text = String(v);
  if (!text) return <span className="muted">{f.dash ? "—" : "chưa nhập"}</span>;
  if (f.kind === "money") return `${text} đ`;
  if (f.kind === "rate") return `${text}%`;
  if (f.kind === "date") return `${text.slice(8)}/${text.slice(5, 7)}/${text.slice(0, 4)}`;
  return text;
}

function FieldInput({ f, value, label, options, onChange }: { f: Field; value: string | boolean; label: string; options?: string[];
  onChange: (v: string | boolean) => void }) {
  const aria = `${f.aria} ${label}`;
  if (f.kind === "choice") {
    const list = options ?? [];
    return <select aria-label={aria} value={String(value)} onChange={(e) => onChange(e.target.value)}>
      <option value="">— không theo giá —</option>
      {value && !list.includes(String(value)) && <option value={String(value)}>{String(value)} (không còn trong bảng giá)</option>}
      {list.map((o) => <option key={o} value={o}>{o}</option>)}</select>;
  }
  if (f.kind === "check") return <input type="checkbox" aria-label={aria} checked={Boolean(value)} onChange={(e) => onChange(e.target.checked)} />;
  if (f.kind === "payout") return <select aria-label={aria} value={String(value)} onChange={(e) => onChange(e.target.value)}>
    <option value="end">Cuối kỳ</option><option value="upfront">Đầu kỳ (đã nhận)</option></select>;
  if (f.kind === "date") return <input type="date" aria-label={aria} value={String(value)} onChange={(e) => onChange(e.target.value)} />;
  if (f.kind === "money") return <input aria-label={aria} inputMode="numeric" placeholder={f.optional ? "chưa nhập" : undefined} value={String(value)}
    onChange={(e) => onChange(groupDigitsInput(e.target.value))} />;
  if (f.kind === "units") return <input aria-label={aria} inputMode="decimal" placeholder={f.hint} value={String(value)}
    onChange={(e) => onChange(e.target.value)} />;
  if (f.kind === "rate") return <input aria-label={aria} inputMode="decimal" placeholder="chưa nhập" value={String(value)} onChange={(e) => onChange(e.target.value)} />;
  return <input aria-label={aria} maxLength={f.max} placeholder={f.hint} value={String(value)}
    onChange={(e) => onChange(f.dash ? e.target.value.toUpperCase() : e.target.value)} />;
}

/** One list of Sổ tài sản: each saved row read-only with Sửa and Xóa; the row being edited (or added) as inputs with Lưu and Hủy. */
function RowTable({ list, rows, editing, locked, status, extra, choices, purpose, onEdit, onDraft, onSave, onCancel, onDelete }: {
  list: ListKey; rows: AnyDraft[]; editing: Editing; locked: boolean; status: (id: string) => ReactNode; choices?: string[];
  purpose?: (id: string, label: string, editing: boolean) => ReactNode;
  extra?: { label: string; cell: (id: string) => ReactNode };
  onEdit: (row: AnyDraft) => void; onDraft: (row: AnyDraft) => void; onSave: () => void; onCancel: () => void; onDelete: (row: AnyDraft, n: number) => void }) {
  const fields = FIELDS[list];
  const mine = editing?.list === list ? editing : null;
  const all = mine?.isNew ? [...rows, mine.draft] : rows;
  if (!all.length) return <p className="caption">Chưa có dòng nào.</p>;
  return (
    <table className="fv-table db-table" aria-label={TABLE_NAME[list]}>
      <thead><tr>{fields.map((f) => <th key={f.key}>{f.label}</th>)}{extra && <th>{extra.label}</th>}{purpose && <th>Mục đích</th>}<th /></tr></thead>
      <tbody>{all.map((r, i) => {
        const draft = mine && mine.draft.id === r.id ? mine.draft : null;
        const label = `${ROW_NAME[list]} ${i + 1}`;
        return (
          <tr key={r.id} className={draft ? "db-editing" : undefined}>
            {fields.map((f) => <td key={f.key} data-label={f.aria}>
              {draft ? <FieldInput f={f} label={label} options={choices} value={field(draft, f.key)} onChange={(v) => onDraft({ ...draft, [f.key]: v } as AnyDraft)} />
                : <>{shown(f, field(r, f.key))}{f.kind === "date" && status(r.id)}</>}</td>)}
            {extra && <td data-label={extra.label}>{draft ? null : extra.cell(r.id)}</td>}
            {purpose && <td data-label="Mục đích">{purpose(r.id, label, draft !== null)}</td>}
            <td className="db-actions">{draft ? <>
              <button type="button" className="btn primary" disabled={locked} onClick={onSave}><Check size={14} aria-hidden="true" />Lưu</button>
              <button type="button" className="btn" disabled={locked} onClick={onCancel}><X size={14} aria-hidden="true" />Hủy</button>
            </> : <>
              <button type="button" className="btn" aria-label={`Sửa ${label}`} disabled={locked || editing !== null} onClick={() => onEdit(r)}>
                <Pencil size={14} aria-hidden="true" />Sửa</button>
              <button type="button" className="btn" aria-label={`Xóa ${label}`} disabled={locked || editing !== null} onClick={() => onDelete(r, i + 1)}>
                <Trash2 size={14} aria-hidden="true" />Xóa</button>
            </>}</td>
          </tr>
        );
      })}</tbody>
    </table>
  );
}

/** The change from what it cost, in đồng and %, as a plain subtraction of the two figures shown. */
function ChangeFromCost({ value, cost, change }: { value: string; cost: string; change: string }) {
  const c = Number(change);
  const pct = Number(cost) > 0 ? ` (${c >= 0 ? "+" : "−"}${(Math.abs(c) / Number(cost) * 100).toFixed(1).replace(".", ",")}%)` : "";
  return <><strong>{formatVnd(value)}</strong>{" "}
    <span className={c >= 0 ? "positive" : "negative"}>{c >= 0 ? "+" : "−"}{formatVnd(String(Math.abs(c)))}{pct}</span></>;
}

/** The buying price per chỉ that gives the money back, and how far today's is from it. */
export function breakEvenText(buy: string, even: string): string {
  const gap = Number(buy) / Number(even) - 1;
  const word = Number(buy) >= Number(even) ? `đã đạt, đang cao hơn ${formatRatio(gap.toFixed(3))}` : `cần tăng thêm ${formatRatio((Number(even) / Number(buy) - 1).toFixed(3))}`;
  return `Hòa vốn khi giá mua vào từ ${formatVnd(even)}/chỉ: ${word}`;
}

/** A gold row's value: chi × the buying price per chỉ with the time the table gave it, or why it is still at cost. Never a guessed price. */
function GoldValueCell({ v }: { v: GoldValue | undefined }) {
  if (!v) return null;
  const source = shopOf(v.kind ?? "");
  if (v.source === "no_price") return <span className="muted">{v.kind} không còn trong bảng giá {source}, đang tính bằng vốn đã mua</span>;
  if (v.source === "amount") return <span className="muted">bằng vốn đã mua</span>;
  const at = v.as_of!;
  return <>
    <ChangeFromCost value={v.value} cost={v.cost} change={v.change!} />
    <div className="caption">giá {source} mua vào {formatVnd(v.buy_per_chi!)}/chỉ lúc {at.slice(11, 16)} {at.slice(8, 10)}/{at.slice(5, 7)}/{at.slice(0, 4)}
      {v.stale && <span className="pill warn">giá đã cũ</span>}</div>
    {v.break_even && Number(v.cost) > 0 && <div className="caption">{breakEvenText(v.buy_per_chi!, v.break_even)}</div>}
  </>;
}

/** A bond row's value: units × NAV with the NAV's date and the change from cost, or why it is still at cost. Never a guessed NAV. */
function BondValueCell({ v, source }: { v: BondValue | undefined; source: string | null }) {
  if (!v) return null;
  if (v.source === "no_nav") return <span className="muted">chưa có NAV cho {v.fund}, đang tính bằng vốn đã mua</span>;
  if (v.source === "amount") return <span className="muted">bằng vốn đã mua</span>;
  const date = v.nav_date!;
  return <>
    <ChangeFromCost value={v.value} cost={v.cost} change={v.change!} />
    <div className="caption">NAV {v.fund} {decimalText(v.nav!)} đ kỳ {date.slice(8)}/{date.slice(5, 7)}/{date.slice(0, 4)}{source ? ` (${source})` : ""}
      {v.stale && <span className="pill warn">NAV đã cũ</span>}</div>
  </>;
}

const monthLabel = (m: string) => `${m.slice(5)}/${m.slice(0, 4)}`;

/** Sổ tài sản: cash accounts, term deposits, bonds, gold and crypto; the months deposits come back, and cash now against the reserve.
 * A sổ not yet due is never cash now; one past its date is overdue, not guessed as rolled over or closed. Each Lưu or Xóa saves the
 * whole book at once, so Tháp tài sản recomputes. */
export function DepositBook({ onSaved, refresh }: { onSaved?: () => void; refresh?: number }) {
  // Mục đích từng khoản tiền, chosen while editing a row; kept in its own record, so Tháp tài sản does not change.
  const [purposes, setPurposes] = useState<PurposesView | null>(null);
  const [purposeDraft, setPurposeDraft] = useState("");
  const [newPurpose, setNewPurpose] = useState<Purpose | null>(null);
  useEffect(() => { api<PurposesView>("money-purposes").then(setPurposes, () => setPurposes(null)); }, [refresh]);
  const [view, setView] = useState<View | null>(null);
  const [editing, setEditing] = useState<Editing>(null);
  const [reserveDraft, setReserveDraft] = useState<string | null>(null);  // null = not editing the reserve
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => { api<View>("deposit-book").then(setView, (e) => setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, [refresh]);
  const saved = view ? toDrafts(view.book) : null;

  async function put(drafts: Drafts, countLedger: boolean, reserve: string | null): Promise<boolean> {
    if (!view) return false;
    const r = bookPayload(drafts.accounts, drafts.deposits, drafts);
    if ("error" in r) { setMessage(r.error); return false; }
    setBusy(true);
    try {
      setView(await api<View>("deposit-book", { method: "PUT", body: { ...r.ok, count_ledger_cash: countLedger, reserve, expected_version: view.version,
        request_id: requestId() } }));
      setMessage(null);
      onSaved?.();
      return true;
    } catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); return false; }
    finally { setBusy(false); }
  }
  async function saveRow() {
    if (!view || !saved || !editing) return;
    const next = { ...saved, [editing.list]: upsertRow(saved[editing.list] as AnyDraft[], editing.draft) } as Drafts;
    const id = editing.draft.id;
    if (!(await put(next, view.book.count_ledger_cash, view.book.reserve))) return;
    setEditing(null);
    if (purposes && (purposeDraft !== (purposes.data.tags[id] ?? "") || newPurpose)) {
      const rest = Object.fromEntries(Object.entries(purposes.data.tags).filter(([k]) => k !== id));
      try {
        setPurposes(await api<PurposesView>("money-purposes", { method: "PUT", body: { purposes: newPurpose ? [...purposes.data.purposes, newPurpose] : purposes.data.purposes,
          tags: purposeDraft ? { ...rest, [id]: purposeDraft } : rest, expected_version: purposes.version, request_id: requestId() } }));
        onSaved?.();
      } catch (e) { setMessage(e instanceof ApiError ? `Đã lưu dòng nhưng chưa lưu mục đích: ${e.failure.message}` : "Đã lưu dòng nhưng chưa lưu mục đích."); }
    }
    setNewPurpose(null);
  }
  const purposeList = [...(purposes?.data.purposes ?? []), ...(newPurpose ? [newPurpose] : [])];
  const purposeCell = (id: string, label: string, isEditing: boolean) => isEditing
    ? <PurposeSelect label={`Mục đích ${label}`} value={purposeDraft} purposes={purposeList} disabled={!purposes} onPick={(pid, created) => { setPurposeDraft(pid); if (created) setNewPurpose(created); }} />
    : purposes?.data.tags[id] ? (purposeList.find((p) => p.id === purposes.data.tags[id])?.name ?? <span className="muted">—</span>) : <span className="muted">—</span>;
  async function deleteRow(list: ListKey, row: AnyDraft, n: number) {
    if (!view || !saved || !window.confirm(`Xóa ${ROW_NAME[list]} ${n}? Sổ tài sản lưu ngay và Tháp tài sản tính lại.`)) return;
    await put({ ...saved, [list]: removeRow(saved[list] as AnyDraft[], row.id) } as Drafts, view.book.count_ledger_cash, view.book.reserve);
  }
  async function saveReserve(raw: string | null) {
    if (!view || !saved) return;
    const r = raw === null ? { ok: null } : reservePayload(raw);
    if ("error" in r) { setMessage(r.error); return; }
    if (await put(saved, view.book.count_ledger_cash, r.ok)) setReserveDraft(null);
  }
  const cancel = () => { setEditing(null); setReserveDraft(null); setMessage(null); };
  const locked = !view || busy;
  const status = (id: string) => view?.calendar.overdue.includes(id) ? <span className="pill bad">quá hạn, cần cập nhật</span>
    : view?.calendar.due_soon.includes(id) ? <span className="pill warn">sắp đến hạn</span> : null;
  const alert = message && <p className="errors" role="alert">{message}</p>;
  const table = (list: ListKey, extra?: { label: string; cell: (id: string) => ReactNode }, choices?: string[]) => saved && <>
    <RowTable list={list} rows={saved[list] as AnyDraft[]} editing={editing} locked={locked} status={status} extra={extra} choices={choices}
      purpose={purposes ? purposeCell : undefined}
      onEdit={(row) => { setReserveDraft(null); setMessage(null); setPurposeDraft(purposes?.data.tags[row.id] ?? ""); setNewPurpose(null); setEditing({ list, draft: row, isNew: false }); }}
      onDraft={(draft) => setEditing({ list, draft, isNew: editing?.isNew ?? false })}
      onSave={() => void saveRow()} onCancel={cancel} onDelete={(row, n) => void deleteRow(list, row, n)} />
    {editing?.list === "bonds" && list === "bonds" && (editing.draft as BondDraft).fund?.trim() && <FundCheck code={(editing.draft as BondDraft).fund} />}
    {editing?.list === list && alert}
    <button type="button" className="btn" disabled={locked || editing !== null || saved[list].length >= MAX_ROWS[list]}
      onClick={() => { setReserveDraft(null); setMessage(null); setPurposeDraft(""); setNewPurpose(null); setEditing({ list, draft: EMPTY[list](), isNew: true }); }}>
      <Plus size={14} aria-hidden="true" />{ADD_LABEL[list]}</button>
  </>;
  const l = view?.liquidity;
  const reserve = view?.book.reserve ?? null;
  return (
    <section className="surface db" aria-label="Sổ tài sản">
      <h2>Sổ tài sản</h2>
      <p className="caption wrap">Ghi chi tiết tài khoản tiền mặt ngoài tài khoản chứng khoán, sổ tiết kiệm, trái phiếu và chứng chỉ quỹ, vàng, tiền số.
        Tháp tài sản lấy mọi lớp từ đây: mỗi lớp là tổng danh sách của nó, danh sách trống là 0. Bấm Sửa để đổi một dòng rồi Lưu, Thêm để mở dòng
        mới; Xóa hỏi lại rồi xóa. Mỗi lần lưu hay xóa, Tháp tài sản tính lại. Ô lãi hay lợi suất để trống là chưa nhập, không phải 0. Sổ chưa đến
        hạn không bao giờ được tính là tiền rút ngay.</p>

      <h3 id="quy-du-phong">Quỹ dự phòng</h3>
      {reserveDraft === null ? <div className="db-reserve">
        <span>Quỹ dự phòng và khoản chi 12 tháng: <strong data-testid="book-reserve">{view ? formatVnd(reserve ?? view.profile_reserve) : ""}</strong>
          {view && reserve === null && <span className="caption"> (theo hồ sơ)</span>}</span>
        <span className="db-actions">
          <button type="button" className="btn" aria-label="Sửa quỹ dự phòng" disabled={locked || editing !== null}
            onClick={() => { setMessage(null); setReserveDraft(reserve === null ? "" : money(reserve)); }}><Pencil size={14} aria-hidden="true" />Sửa</button>
          {reserve !== null && <button type="button" className="btn" aria-label="Xóa quỹ dự phòng" disabled={locked || editing !== null}
            onClick={() => { if (window.confirm("Xóa số quỹ dự phòng đã nhập? Tháp tài sản sẽ dùng số theo hồ sơ.")) void saveReserve(null); }}>
            <Trash2 size={14} aria-hidden="true" />Xóa</button>}
        </span>
      </div> : <div className="db-reserve">
        <label className="field">Quỹ dự phòng và khoản chi 12 tháng (đ)<input inputMode="numeric" value={reserveDraft}
          onChange={(e) => setReserveDraft(groupDigitsInput(e.target.value))}
          placeholder={view ? `để trống = theo hồ sơ (${formatVnd(view.profile_reserve)})` : "để trống = theo hồ sơ"} /></label>
        <span className="db-actions">
          <button type="button" className="btn primary" disabled={locked} onClick={() => void saveReserve(reserveDraft)}><Check size={14} aria-hidden="true" />Lưu</button>
          <button type="button" className="btn" disabled={locked} onClick={cancel}><X size={14} aria-hidden="true" />Hủy</button>
        </span>
      </div>}
      {reserveDraft !== null && alert}
      <p className="caption wrap">Lớp dưới cùng của Tháp tài sản, và mốc để so thanh khoản bên dưới. Chưa nhập hoặc đã xóa thì lấy quỹ dự phòng và
        khoản chi trong 12 tháng ở hồ sơ đã xác nhận.</p>

      <h3>Tài khoản tiền mặt</h3>
      {table("accounts")}
      <label className="db-check"><input type="checkbox" checked={view?.book.count_ledger_cash ?? true} disabled={locked || editing !== null}
        onChange={(e) => { if (view && saved) void put(saved, e.target.checked, view.book.reserve); }} />
        Cộng thêm tiền mặt trong tài khoản chứng khoán tính từ sổ giao dịch</label>
      <p className="caption wrap">Bỏ chọn khi các tài khoản ở trên đã là toàn bộ tiền mặt của bạn (ví dụ tiền trong tài khoản chứng khoán chính là iPower):
        lớp Tiền mặt và ô Thanh khoản chỉ lấy các tài khoản này, không đếm hai lần. Lưu ngay khi đổi.</p>

      <h3>Sổ tiền gửi</h3>
      {table("deposits")}

      <h3>Trái phiếu và chứng chỉ quỹ</h3>
      <p className="caption wrap">Chứng chỉ quỹ: nhập mã quỹ và số đơn vị đang có (như trên app), giá trị hiện tại = số đơn vị × NAV/đơn vị mới nhất
        {view?.nav_source ? ` theo ${view.nav_source}` : ""}, cập nhật mỗi lượt chạy theo lịch; Tháp tài sản và Dòng tiền thụ động dùng giá trị này. Vốn đã mua
        là số tiền đã bỏ ra. Lợi suất là mức bạn kỳ vọng mỗi năm, dùng cho Dòng tiền thụ động; để trống thì dùng lãi suất trái phiếu ở mục đó.
        Hiệu suất năm trước không phải lợi suất bảo đảm.</p>
      {table("bonds", { label: "Giá trị hiện tại", cell: (id) => <BondValueCell v={view?.bond_values.find((x) => x.id === id)} source={view?.nav_source ?? null} /> })}
      <h3>Vàng</h3>
      <p className="caption wrap">Chọn loại giá và nhập số chỉ đang có: giá trị hiện tại = số chỉ × giá mua vào/chỉ
        của Phú Quý hoặc Ngọc Thịnh (số tiền thực nhận nếu bán lại), cập nhật mỗi lượt chạy theo lịch; Tháp tài sản dùng giá trị
        này. Chọn đúng nơi bạn bán lại: cùng là nhẫn tròn 9999 nhưng hai nơi mua vào khác nhau nhiều. Vàng hãng khác (ví dụ nhẫn PNJ) chỉ là giá tham chiếu theo loại gần nhất bạn chọn. Vốn đã mua là số tiền đã bỏ ra.
        {view && !view.gold_kinds.length && " Chưa có bảng giá: lượt chạy theo lịch sẽ tải."}</p>
      {table("gold", { label: "Giá trị hiện tại", cell: (id) => <GoldValueCell v={view?.gold_values.find((x) => x.id === id)} /> },
        view?.gold_kinds)}
      {editing?.list === "gold" && <GoldPriceNotes moves={view?.gold_moves} kinds={[(editing.draft as GoldDraft).kind || null]} />}
      <h3>Tiền số</h3>
      {table("crypto")}
      {!editing && reserveDraft === null && alert}

      {view && view.calendar.months.length > 0 && <>
        <h3>Lịch đáo hạn</h3>
        <table className="fv-table" aria-label="Lịch đáo hạn theo tháng">
          <thead><tr><th>Tháng</th><th className="num">Số sổ</th><th className="num">Gốc về</th><th className="num">Lãi nhận khi đáo hạn</th></tr></thead>
          <tbody>{view.calendar.months.map((m) => (
            <tr key={m.month} data-testid={`maturity-${m.month}`}>
              <td data-label="Tháng">{monthLabel(m.month)}</td><td data-label="Số sổ" className="num">{m.count}</td>
              <td data-label="Gốc về" className="num">{formatVnd(m.principal)}</td>
              <td data-label="Lãi" className="num">{formatVnd(m.interest)}
                {m.missing_interest > 0 && <span className="caption"> · {m.missing_interest} sổ chưa nhập lãi</span>}</td>
            </tr>))}</tbody>
        </table>
        <p className="caption wrap">Lãi chỉ cộng cho sổ trả cuối kỳ có nhập lãi; sổ trả đầu kỳ đã nhận lãi khi mở sổ.</p>
      </>}
      {view && view.calendar.overdue.length > 0 && <p className="notice">{view.calendar.overdue.length} sổ đã qua ngày đáo hạn. Phần mềm không biết ngân hàng
        đã tái tục hay bạn đã tất toán: hãy sửa ngày đáo hạn mới hoặc xóa sổ. Gốc của sổ quá hạn vẫn ở lớp tiền gửi, không tính là rút ngay.</p>}

      {view?.ladder && Number(view.ladder.total) > 0 && <>
        <h3>Tiền theo kỳ hạn còn lại</h3>
        <table className="fv-table" aria-label="Tiền theo kỳ hạn còn lại">
          <thead><tr><th>Nhóm</th><th className="num">Số tiền</th><th className="num">Tỷ trọng</th><th className="num">Số sổ</th><th className="num">Trong đó phong tỏa</th></tr></thead>
          <tbody>{view.ladder.rows.filter((r) => Number(r.amount) > 0 || r.bucket === "now").map((r) => (
            <tr key={r.bucket} data-testid={`ladder-${r.bucket}`}>
              <td data-label="Nhóm">{ladderLabel(r.bucket, view.ladder)}</td>
              <td className="num" data-label="Số tiền">{formatVnd(r.amount)}</td>
              <td className="num" data-label="Tỷ trọng">{r.share === null ? "—" : `${(Number(r.share) * 100).toLocaleString("vi-VN", { maximumFractionDigits: 1 })}%`}</td>
              <td className="num" data-label="Số sổ">{r.bucket === "now" || r.bucket === "not_liquid" ? "—" : r.count}</td>
              <td className="num" data-label="Trong đó phong tỏa">{r.bucket === "now" || r.bucket === "not_liquid" ? "—" : formatVnd(r.locked)}</td>
            </tr>))}</tbody>
        </table>
        <p className="caption wrap">Chia như báo cáo tài chính của doanh nghiệp: tương đương tiền là phần rút ngay cộng sổ đến hạn trong 3 tháng
          ({formatVnd(view.ladder.cash_equivalent)}); 3–12 tháng ứng với đầu tư tài chính ngắn hạn; trên 12 tháng là dài hạn. Sổ không ghi ngày gửi nên phần mềm
          xếp theo thời gian còn lại đến ngày đáo hạn, không theo kỳ hạn gốc. Trái phiếu, chứng chỉ quỹ, vàng và tiền số không có ngày đáo hạn trong sổ nên
          không xếp ở đây.</p>
      </>}

      {l && <>
        <h3>Thanh khoản so với quỹ dự phòng</h3>
        <dl className="eb-result" aria-label="Thanh khoản">
          <div><dt>Tiền mặt trong tài khoản chứng khoán <span className="caption">(sổ giao dịch)</span></dt>
            <dd>{l.ledger_cash_counted ? formatVnd(l.ledger_cash) : <span className="muted">không cộng ({formatVnd(l.ledger_cash)} theo sổ giao dịch)</span>}</dd></div>
          <div><dt>Tài khoản tiền mặt rút ngay</dt><dd>{formatVnd(l.accounts_liquid)}</dd></div>
          <div className="eb-main"><dt>Rút ngay được</dt><dd data-testid="liquid-now">{formatVnd(l.now)}</dd></div>
          <div><dt>Quỹ dự phòng và khoản chi 12 tháng <span className="caption">({view?.book.reserve === null ? "theo hồ sơ" : "nhập ở trên"})</span></dt><dd>{formatVnd(l.reserve)}</dd></div>
          <div><dt>So với quỹ dự phòng</dt><dd data-testid="liquid-status">{l.status === "short"
            ? <span className="negative">Thiếu {formatVnd(l.short)}</span> : <span className="positive">Đủ</span>}</dd></div>
          <div><dt>Gốc sẽ đáo hạn trong 90 ngày <span className="caption">(tham khảo)</span></dt><dd>{formatVnd(l.maturing_90d)}</dd></div>
        </dl>
        <p className="caption wrap">Chưa rút ngay, không tính ở trên: sổ phong tỏa chưa đến hạn {formatVnd(l.not_now.locked)}; sổ không phong tỏa chưa đến
          hạn {formatVnd(l.not_now.unlocked)} (rút trước hạn được, thường mất lãi); sổ quá hạn chưa cập nhật {formatVnd(l.not_now.overdue)}; tài khoản
          chưa rút được {formatVnd(l.not_now.accounts)}. Đây là phép đếm trên số bạn nhập, không phải lời khuyên rút sổ hay chuyển tiền.</p>
      </>}
    </section>
  );
}
