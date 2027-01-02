"use client";
import { useMemo, useState } from "react";
import Link from "next/link";
import { HeldFilter, type HeldMode, heldMatch } from "./held-filter";

type Value = string | string[] | null | undefined;
export type MatrixInput = { symbol: string; sector?: string | null; values: Record<string, Value>; missing: Record<string, string> };
type Criterion = { label: string; values: Record<string, string> };
type Group = { id: string; label: string; brief?: string; columns: { key: string; short: string }[]; counted?: false };  // counted false: shown only

export const GROUPS: Group[] = [
  // Bội số lệch ngành (owner, 16/12/2026): P/E, P/B beyond the HOSE group's Tukey fences, counted with the verdict
  { id: "value", label: "Định giá", brief: "Giá", columns: [{ key: "verdict", short: "So với giá hợp lý" }, { key: "pe_sector", short: "P/E so với ngành" },
    { key: "pb_sector", short: "P/B so với ngành" }, { key: "implied_growth", short: "Tăng trưởng ngầm định" }] },  // DCF ngược (16/12/2026)
  { id: "fundamental", label: "Cơ bản", brief: "Cơ bản", columns: [{ key: "quality", short: "Chất lượng" }, { key: "chain", short: "Chuỗi giá trị" }] },
  { id: "flow", label: "Dòng tiền & xu hướng", brief: "Dòng tiền", columns: [{ key: "foreign20", short: "Ngoại 20 phiên" }, { key: "macd_w", short: "MACD tuần" }, { key: "macd_d", short: "MACD ngày" }, { key: "rsi_d", short: "RSI ngày" }] },
  // CGBA buổi 4 (owner, 15/12/2026): Ma trận BCG and Cấu trúc vốn of Định giá, Vốn ngắn hạn tài trợ dài hạn of Chất lượng báo cáo; to see, not counted
  { id: "strategy", label: "Chiến lược & vốn", counted: false, columns: [{ key: "bcg", short: "Ô BCG" }, { key: "capital", short: "Cấu trúc vốn" }, { key: "short_funds", short: "Vốn ngắn hạn tài trợ dài hạn" },
    { key: "roic_wacc", short: "ROIC so với WACC" }] },  // ROIC dưới WACC (CGBA bài 3.2, owner 16/12/2026)
];
const COUNTED = GROUPS.filter((g) => g.counted !== false);

const SIGN: Record<string, Record<string, number>> = {
  capital: { over_risk: -1, over_dividend: -1 }, short_funds: { yes: -1 }, roic_wacc: { destroy: -1 }, pe_sector: { high: -1 }, pb_sector: { high: -1 }, implied_growth: { high: -1 }, verdict: { cheap: 1, expensive: -1 }, quality: { strong: 1, weak: -1 }, chain: { tailwind: 1, headwind: -1 }, foreign20: { buy: 1, sell: -1 }, macd_w: { up: 1, down: -1 }, macd_d: { up: 1, down: -1 },
};

/** +1 good, -1 bad, 0 neither, null no data. RSI is shown but has no direction: overbought can mean strength as well as risk. */
export function tone(key: string, value: Value): number | null {
  if (value === null || value === undefined) return null;
  const values = Array.isArray(value) ? value : [value];
  return Math.sign(values.reduce((a, v) => a + (SIGN[key]?.[v] ?? 0), 0));
}

/** The side with more signals in the group; null when none of its signals has data. */
export function groupState(group: Group, values: Record<string, Value>): number | null {
  const tones = group.columns.map((c) => tone(c.key, values[c.key])).filter((t): t is number => t !== null);
  return tones.length ? Math.sign(tones.reduce((a, b) => a + b, 0)) : null;
}

export function matrixRows<T extends MatrixInput>(rows: T[], { minGroups, sector, held = "all" }: { minGroups: number; sector: string; held?: HeldMode }) {
  return rows.filter((r) => (!sector || r.sector === sector) && heldMatch(r.values.held === "yes", held))
    .map((r) => { const states = COUNTED.map((g) => groupState(g, r.values)); return { ...r, states, good: states.filter((s) => s === 1).length, bad: states.filter((s) => s === -1).length }; })
    .filter((r) => r.good >= minGroups)
    .sort((a, b) => b.good - a.good || a.bad - b.bad || a.symbol.localeCompare(b.symbol));
}

const show = (key: string, value: Value, criteria: Record<string, Criterion>) => (value === null || value === undefined ? "·"
  : (Array.isArray(value) ? value : [value]).map((v) => criteria[key]?.values[v] ?? v).join(", "));
const cls = (t: number | null) => (t === 1 ? "positive" : t === -1 ? "negative" : "");

/** The counted groups of a ticker in one line, for a phone: "Giá +", "Cơ bản −", "Dòng tiền 0", "·" when a group has no figure at all. */
export const briefStates = (states: (number | null)[]) => COUNTED.map((g, i) => ({ id: g.id, state: states[i],
  text: `${g.brief} ${states[i] === null ? "·" : states[i]! > 0 ? "+" : states[i]! < 0 ? "−" : "0"}` }));

type Row = ReturnType<typeof matrixRows<MatrixInput>>[number];
/** One ticker: on a phone one line until it is tapped, on a wider screen the whole row (the styles of `cr-table`, shared with Chuỗi giá trị). */
function MatrixRow({ r, criteria }: { r: Row; criteria: Record<string, Criterion> }) {
  const [open, setOpen] = useState(false);
  return (
    <tr className={open ? "cr-open" : undefined}>
      <td data-label="Mã"><Link href={`/research/${r.symbol}`}>{r.symbol}</Link>{r.sector && <span className="caption cr-note"> {r.sector}</span>}
        <span className="sm-brief">{briefStates(r.states).map((b) => <span key={b.id} className={cls(b.state)}>{b.text}</span>)}</span>
        <button type="button" className="cr-more" aria-expanded={open} aria-label={`Đủ tín hiệu của ${r.symbol}`} onClick={() => setOpen(!open)} /></td>
      {GROUPS.flatMap((g) => g.columns.map((c) => <td key={c.key} data-label={c.short} className={`${cls(tone(c.key, r.values[c.key]))}${g.counted === false ? " sm-wrap" : ""}`} title={r.missing[c.key]}>{show(c.key, r.values[c.key], criteria)}</td>))}
      <td data-label="Nhóm tích cực" className="num positive">{r.good}</td><td data-label="Nhóm tiêu cực" className="num negative">{r.bad}</td>
    </tr>
  );
}

/** Ma trận tín hiệu: every watched ticker against each group of signals, to see where several groups agree. It counts groups and adds up no score. */
export function SignalMatrix({ rows, criteria }: { rows: MatrixInput[]; criteria: Record<string, Criterion> }) {
  const [minGroups, setMinGroups] = useState(0);
  const [sector, setSector] = useState("");
  const [held, setHeld] = useState<HeldMode>("all");
  const sectors = useMemo(() => [...new Set(rows.map((r) => r.sector).filter((s): s is string => !!s))].sort((a, b) => a.localeCompare(b, "vi")), [rows]);
  const shown = useMemo(() => matrixRows(rows, { minGroups, sector, held }), [rows, minGroups, sector, held]);
  return (
    <section aria-label="Ma trận tín hiệu" className="sm">
      <h3>Ma trận tín hiệu</h3>
      <div className="sm-filters">
        <div role="radiogroup" aria-label="Số nhóm cùng tích cực">
          {[[0, "Mọi mã"], [2, "Từ 2 nhóm tích cực"], [3, "Cả 3 nhóm"]].map(([n, label]) => <label key={n}><input type="radio" name="sm-min" checked={minGroups === n} onChange={() => setMinGroups(n as number)} /> {label}</label>)}
        </div>
        <label className="field">Ngành<select value={sector} onChange={(e) => setSector(e.target.value)}><option value="">Tất cả ngành</option>{sectors.map((s) => <option key={s} value={s}>{s}</option>)}</select></label>
        <HeldFilter mode={held} onChange={setHeld} />
        <span className="caption" role="status">{shown.length}/{rows.length} mã</span>
      </div>
      <p className="caption sm-brief-key">Mỗi mã một dòng, chạm để xem đủ tín hiệu. Dấu của từng nhóm: + tích cực, − tiêu cực, 0 ngang nhau, · chưa có số liệu.</p>
      <div className="tablewrap"><table className="sm-table cr-table" aria-label="Ma trận tín hiệu các mã theo dõi">
        <thead>
          <tr><th rowSpan={2}>Mã</th>{GROUPS.map((g) => <th key={g.id} colSpan={g.columns.length} className="sm-group">{g.label}</th>)}<th rowSpan={2} className="num">Nhóm tích cực</th><th rowSpan={2} className="num">Nhóm tiêu cực</th></tr>
          <tr>{GROUPS.flatMap((g) => g.columns.map((c) => <th key={c.key}>{c.short}</th>))}</tr>
        </thead>
        <tbody>{shown.map((r) => <MatrixRow key={r.symbol} r={r} criteria={criteria} />)}</tbody>
      </table></div>
      {shown.length === 0 && <p className="muted">Không có mã nào khớp.</p>}
      <p className="caption">Một nhóm tích cực khi số tín hiệu tốt nhiều hơn tín hiệu xấu trong nhóm. Dấu · là chưa có số liệu (rê chuột để xem lý do) và không tính. RSI và nhóm Chiến lược & vốn chỉ để xem, không tính vào nhóm. Không cộng thành điểm và không gợi ý mua bán: bảng chỉ cho biết các nhóm tín hiệu có cùng chiều hay không. Chưa có cột giá mục tiêu của công ty chứng khoán vì phần mềm chưa có nguồn số này.</p>
    </section>
  );
}
