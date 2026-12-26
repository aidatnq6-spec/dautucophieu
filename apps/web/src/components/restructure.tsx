"use client";
import { type FormEvent, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatVnd, parseMoneyInput, percent } from "../lib/format";

type Column = { cash: string; count: number; beta: string | null; missing: string[]; twins: number; pairs: number; volatility: string | null; index_correlation: string | null; fall: string | null; grew: string | null };
type Cost = { sold: string; bought: string; tax: string; fee: string | null };
export type Plan = { total: string; now: Column; plan: Column; cash_only: Column; orders: { symbol: string; before: string; after: string; money: string }[]; cost: Cost; cash_cost: Cost; short: string[]; cash_negative: boolean;
  span: { from: string; to: string; sessions: number; index_fall: string; index_grew: string } | null };
type Line = { symbol: string; percent: string; held: boolean };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const two = (v: string) => formatDecimal(v, 2);
const signed = (v: string) => `${Number(v) > 0 ? "+" : ""}${percent(v)}`;
const costText = (c: Cost) => `${formatVnd(String(Number(c.tax) + Number(c.fee ?? 0)))}${c.fee === null ? " (chưa gồm phí)" : ""}`;

/** Percents to the API's targets with the cash left; the lines must not pass the whole account. */
export function readTargets(lines: Line[]): { targets: Record<string, string>; cash: number } | { error: string } {
  const targets: Record<string, string> = {};
  let sum = 0;
  for (const l of lines) {
    const symbol = l.symbol.trim().toUpperCase();
    if (!symbol && !l.percent.trim()) continue;
    if (!/^[A-Z0-9]{3,10}$/.test(symbol)) return { error: "Có dòng chưa ghi đúng mã." };
    if (symbol in targets) return { error: `${symbol} bị nhập hai lần.` };
    const v = l.percent.trim() ? parseMoneyInput(l.percent) : "0";
    if (v === null || Number(v) < 0) return { error: `${symbol}: tỷ trọng là số từ 0 đến 100.` };
    targets[symbol] = v;
    sum += Number(v);
  }
  return sum > 100 + 1e-9 ? { error: `Các mã cộng lại ${formatDecimal(sum.toFixed(1), 1)}%, vượt 100%.` } : { targets, cash: 100 - sum };
}

/** What swapping stocks did beyond raising or lowering cash, read from beta and swing. */
export function worthText(p: Plan): string | null {
  const { now, plan, cash_only: plain } = p;
  if (!now.volatility || !plan.volatility || !plain.volatility) return null;
  const all = Number(now.volatility) - Number(plan.volatility), cash = Number(now.volatility) - Number(plain.volatility), points = (v: number) => percent(String(Math.abs(v))).replace("%", " điểm phần trăm");
  if (Math.abs(cash) < 0.0005) return `Tiền mặt gần như giữ nguyên, nên phần dao động ${all >= 0 ? "giảm" : "tăng"} ${points(all)} là do đổi mã.`;
  const extra = all - cash;
  return `Dao động ${all >= 0 ? "giảm" : "tăng"} ${points(all)}. Chỉ đổi mức tiền mặt đã ${cash >= 0 ? "giảm" : "tăng"} ${points(cash)}; việc đổi mã ${Math.abs(extra) < 0.0005 ? "gần như không thêm gì" : `làm ${extra > 0 ? "giảm" : "tăng"} thêm ${points(extra)}`}.`;
}

export function planRows(p: Plan): [string, string, string, string][] {
  const row = (name: string, f: (c: Column) => string): [string, string, string, string] => [name, f(p.now), f(p.plan), f(p.cash_only)];
  const priced = (v: string | null, show: (v: string) => string) => (v === null ? "chưa đủ giá" : show(v));
  return [row("Tiền mặt", (c) => percent(c.cash)), row("Số mã", (c) => String(c.count)), row("Beta cả tài khoản", (c) => (c.beta === null ? `thiếu beta ${c.missing.join(", ")}` : two(c.beta))),
    row("Dao động một năm", (c) => priced(c.volatility, percent)), row("Tương quan với VN-Index", (c) => (c.count === 0 ? "—" : priced(c.index_correlation, two))), row("Số cặp đi sát nhau", (c) => `${c.twins}/${c.pairs}`),
    row("Giảm sâu nhất trong khung", (c) => priced(c.fall, percent)), row("Lời, lỗ trong khung", (c) => priced(c.grew, signed)),
    ["Thuế và phí để đổi", "—", costText(p.cost), costText(p.cash_cost)]];
}

/** Thử tái cơ cấu (My Portfolio buổi 6): every weight at once, beside only changing the cash. */
export function Restructure() {
  const [lines, setLines] = useState<Line[] | null>(null);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function ask(targets: Record<string, string>): Promise<Plan | null> {
    setBusy(true); setError(null);
    try { return await api<Plan>("portfolio-links/plan", { method: "POST", body: { targets } }); } catch (e) { setError(e instanceof ApiError ? e.failure.message : "Chưa thử được."); return null; } finally { setBusy(false); }
  }
  async function open() {
    const now = await ask({});
    // rounded down, so today's weights never add up to more than the account
    if (now) setLines(now.orders.map((o) => ({ symbol: o.symbol, percent: formatDecimal(String(Math.floor(Number(o.before) * 1000) / 10), 1), held: true })));
  }
  async function submit(e: FormEvent) {
    e.preventDefault();
    const read = readTargets(lines!);
    setPlan(null);
    if ("error" in read) return setError(read.error);
    setPlan(await ask(read.targets));
  }
  const edit = (i: number, c: Partial<Line>) => { setLines(lines!.map((l, k) => (k === i ? { ...l, ...c } : l))); setPlan(null); setError(null); };
  const read = lines && readTargets(lines), worth = plan && worthText(plan);
  return (
    <>
      <h3>Thử tái cơ cấu nhiều mã cùng lúc</h3>
      <p className="caption">Trong ví dụ của bài, beta giảm từ 1,37 xuống 0,95. Tính lại thì chỉ rút 28% ra tiền mặt đã đưa beta về 0,99, còn đổi mã làm phần lời giảm thêm. Vì vậy bảng luôn có cột &quot;chỉ đổi tiền mặt&quot;.</p>
      {!lines && <button type="button" className="btn" disabled={busy} onClick={() => void open()}>Mở bảng tỷ trọng</button>}
      {lines && <form aria-label="Tỷ trọng mới" onSubmit={(e) => void submit(e)}>
        <table className="fv-table ap-in" aria-label="Tỷ trọng mới từng mã"><thead><tr><th>Mã</th><th>Tỷ trọng mới trên cả tài khoản (%)</th><th></th></tr></thead>
          <tbody>{lines.map((l, i) => <tr key={i}><td data-label="Mã">{l.held ? l.symbol : <input aria-label={`Mã thêm ${i + 1}`} maxLength={10} value={l.symbol} onChange={(e) => edit(i, { symbol: e.target.value })} />}</td>
            <td data-label="Tỷ trọng mới (%)"><input inputMode="decimal" aria-label={l.held ? `Tỷ trọng mới ${l.symbol}` : `Tỷ trọng mã thêm ${i + 1}`} value={l.percent} onChange={(e) => edit(i, { percent: e.target.value })} /></td>
            <td>{!l.held && <button type="button" className="btn" aria-label={`Bỏ dòng ${i + 1}`} onClick={() => { setLines(lines.filter((_, k) => k !== i)); setPlan(null); }}>Bỏ</button>}</td></tr>)}</tbody></table>
        <p data-testid="rs-cash">{read && "cash" in read ? `Còn lại là tiền mặt: ${formatDecimal(read.cash.toFixed(1), 1)}%.` : read?.error}</p>
        <div className="actions"><button type="submit" className="btn primary" disabled={busy}>So sánh</button>{lines.length < 30 && <button type="button" className="btn" onClick={() => setLines([...lines, { symbol: "", percent: "", held: false }])}>Thêm mã</button>}</div>
      </form>}
      {error && <p className="errors" role="alert">{error}</p>}
      {plan && <>
        {worth && <p data-testid="rs-worth"><strong>{worth}</strong></p>}
        <table className="fv-table" aria-label="So sánh ba cách"><thead><tr><th>Chỉ số</th><th className="num">Hiện nay</th><th className="num">Phương án của bạn</th><th className="num">Chỉ đổi tiền mặt</th></tr></thead>
          <tbody>{planRows(plan).map(([k, a, b, c]) => <tr key={k}><td data-label="Chỉ số">{k}</td><td data-label="Hiện nay" className="num">{a}</td><td data-label="Phương án của bạn" className="num"><strong>{b}</strong></td><td data-label="Chỉ đổi tiền mặt" className="num">{c}</td></tr>)}</tbody></table>
        <details><summary>Số tiền từng mã</summary><ul>{plan.orders.filter((o) => o.money !== "0").map((o) => <li key={o.symbol}>{o.symbol}: {percent(o.before)} → {percent(o.after)}, {Number(o.money) > 0 ? "mua" : "bán"} {formatVnd(o.money.replace("-", ""))}</li>)}</ul></details>
        {plan.short.length > 0 && <p className="notice">Chưa đủ 120 phiên có giá: {plan.short.join(", ")}, nên chưa tính được dao động và mức giảm.</p>}
        {plan.cash_negative && <p className="notice">Tiền mặt trong sổ đang âm nên được coi là 0; ghi đủ tiền nộp thì số mới đúng.</p>}
        {plan.cost.fee === null && <p className="notice">Chưa có biểu phí của bạn nên chưa tính phí mua bán.</p>}
        <p className="caption">{plan.span && `Khung ${dmy(plan.span.from)} đến ${dmy(plan.span.to)} (${plan.span.sessions} phiên mọi mã đều có giá); VN-Index giảm sâu nhất ${percent(plan.span.index_fall)}, cả khung ${signed(plan.span.index_grew)}. `}Giả định
          giữ tỷ trọng cố định mỗi ngày, tiền mặt không sinh lãi, giá đã điều chỉnh. Mã mới được chọn khi đã biết giá quá khứ, nên cột lời lỗ chỉ để tham khảo. Không ghi vào sổ, không đặt lệnh, không phải khuyến nghị.</p>
      </>}
    </>
  );
}
