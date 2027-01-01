"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

/** Đường SML (CGBA buổi 6, 19/12/2026): each watched ticker's 250-session return against Rf + β × (Rm − Rf); ratios as decimal strings. */
export type Kind = "phong_thu" | "tan_cong" | "bang_thi_truong";
export type SmlRow = { symbol: string; beta: string | null; loai: Kind | null; loi_suat: string | null; ky_vong: string | null; alpha: string | null;
  tren_duong: boolean | null; ly_do: string | null; held?: boolean; nganh?: string | null };
export type Sml = { phien: number; rf: { value: string; date: string | null } | null; rm: string | null; tu_ngay: string | null; den_ngay: string | null;
  rows: SmlRow[]; ly_do: string | null; luu_y: string };

const day = (iso: string | null) => (iso ? iso.split("-").reverse().join("/") : "");
const signed = (v: string, digits = 2) => (v.startsWith("-") ? `−${formatRatio(v.slice(1), digits)}` : formatRatio(v, digits));

export function kindText(k: Kind | null): string {
  return k === "phong_thu" ? "Phòng thủ" : k === "tan_cong" ? "Tấn công" : k === "bang_thi_truong" ? "Như thị trường" : "—";
}

/** The line's inputs and the counts above and below it, or the reason it cannot be drawn. */
export function smlSummary(b: Sml): string {
  if (b.ly_do || !b.rm || !b.rf) return `Chưa vẽ được: ${b.ly_do ?? "thiếu số"}.`;
  const count = (f: (r: SmlRow) => boolean) => b.rows.filter(f).length;
  const missing = count((r) => r.tren_duong === null);
  return `VN-Index ${b.phien} phiên (${day(b.tu_ngay)} → ${day(b.den_ngay)}): ${signed(b.rm)}; Rf ${formatRatio(b.rf.value, 2)} (TPCP 10 năm, ${day(b.rf.date)}). `
    + `${count((r) => r.tren_duong === true)} mã nằm trên đường SML (alpha dương), ${count((r) => r.tren_duong === false)} mã dưới`
    + `${missing ? `, ${missing} mã chưa tính được` : ""}; ${count((r) => r.loai === "phong_thu")} mã phòng thủ (β < 1), `
    + `${count((r) => r.loai === "tan_cong")} mã tấn công (β > 1).`;
}

/** Rows by alpha, highest first; those without an alpha last, by symbol. */
export function smlRows(b: Sml): SmlRow[] {
  return [...b.rows].sort((x, y) => (x.alpha === null ? (y.alpha === null ? x.symbol.localeCompare(y.symbol) : 1)
    : y.alpha === null ? -1 : Number(y.alpha) - Number(x.alpha)));
}

/** Lọc (19/12/2026): held tickers only, and one kind (β < 1 phòng thủ, β > 1 tấn công). */
export type SmlFilter = { held: boolean; kind: "all" | "phong_thu" | "tan_cong"; sector: string };
const NO_SECTOR = "(chưa có ngành)";
const sectorOf = (r: SmlRow) => r.nganh ?? NO_SECTOR;
export function filterSml(rows: SmlRow[], f: SmlFilter): SmlRow[] {
  return rows.filter((r) => (!f.held || r.held) && (f.kind === "all" || r.loai === f.kind) && (f.sector === "all" || sectorOf(r) === f.sector));
}

/** Lọc theo ngành (19/12/2026): each ICB level-2 sector with its count, largest first; tickers without one last. */
export function sectorOptions(rows: SmlRow[]): { name: string; count: number }[] {
  const counts = new Map<string, number>();
  for (const r of rows) counts.set(sectorOf(r), (counts.get(sectorOf(r)) ?? 0) + 1);
  return [...counts].map(([name, count]) => ({ name, count }))
    .sort((a, b) => (a.name === NO_SECTOR ? 1 : b.name === NO_SECTOR ? -1 : b.count - a.count || a.name.localeCompare(b.name, "vi")));
}

const STEPS = [0.01, 0.05, 0.1, 0.2, 0.5, 1, 2];
/** Axis bounds on whole steps around [min, max], at most 8 intervals. */
export function niceTicks(min: number, max: number): { lo: number; hi: number; ticks: number[] } {
  const step = STEPS.find((st) => Math.ceil(max / st - 1e-9) - Math.floor(min / st + 1e-9) <= 8) ?? STEPS[STEPS.length - 1];
  const a = Math.floor(min / step + 1e-9), b = Math.ceil(max / step - 1e-9);
  const ticks = Array.from({ length: b - a + 1 }, (_, i) => Math.round((a + i) * step * 1e6) / 1e6 || 0);
  return { lo: ticks[0], hi: ticks[ticks.length - 1], ticks };
}

/** Tìm mã (19/12/2026): the tickers typed, upper case, split on commas, semicolons or spaces, each once. */
export function parseTickers(text: string): string[] {
  return [...new Set(text.toUpperCase().split(/[\s,;]+/).filter(Boolean))];
}

/** Which searched tickers the chart shows and why the others are not on it; null without a search. */
export function findStatus(found: string[], rows: SmlRow[]): string | null {
  if (found.length === 0) return null;
  const by = new Map(rows.map((r) => [r.symbol, r]));
  const on = found.filter((s) => { const r = by.get(s); return r && r.beta !== null && r.loi_suat !== null; });
  const off = found.filter((s) => !on.includes(s)).map((s) => `${s} (${by.get(s)?.ly_do ?? (by.has(s) ? "thiếu số" : "không có trong danh sách theo dõi")})`);
  return [on.length ? `Đang làm nổi bật: ${on.join(", ")}.` : "", off.length ? `Không có trên hình: ${off.join(", ")}.` : ""].filter(Boolean).join(" ");
}

/** Labels right of each point, highest priority first; a label that would overlap one already placed is left to the hover box.
 * A searched ticker (pinned) is always labelled, before every other. */
export function placeLabels(pts: { id: string; x: number; y: number; priority: number }[], marks: { x: number; y: number }[] = [],
  pinned: Set<string> = new Set()): Set<string> {
  const boxes: [number, number, number, number][] = [];
  const dots = [...pts, ...marks].map((d): [number, number, number, number] => [d.x - 6, d.y - 6, d.x + 6, d.y + 6]);
  const hit = (a: number[], o: number[]) => a[0] < o[2] && o[0] < a[2] && a[1] < o[3] && o[1] < a[3];
  const shown = new Set<string>();
  const order = (p: { id: string; priority: number }) => (pinned.has(p.id) ? Infinity : p.priority);
  for (const p of [...pts].sort((a, b) => order(b) - order(a))) {
    const box: [number, number, number, number] = [p.x + 7, p.y - 7, p.x + 11 + p.id.length * 7, p.y + 7];
    if (!pinned.has(p.id) && (boxes.some((o) => hit(box, o)) || dots.some((o) => hit(box, o)))) continue;
    boxes.push(box);
    shown.add(p.id);
  }
  return shown;
}

const W = 1000, H = 460, L = 76, R = 70, T = 16, B = 44;

export function SmlChart({ b, rows, pinned = new Set() }: { b: Sml; rows: SmlRow[]; pinned?: Set<string> }) {
  const [hover, setHover] = useState<string | null>(null);
  const all = b.rows.filter((r) => r.beta !== null && r.loi_suat !== null);
  const pts = rows.filter((r) => r.beta !== null && r.loi_suat !== null).map((r) => ({ r, bx: Number(r.beta), by: Number(r.loi_suat) }));
  const rf = Number(b.rf!.value), rm = Number(b.rm);
  // Axes span every ticker, so a filter never moves the line or the scale.
  const xMax = Math.ceil(Math.max(2, ...all.map((r) => Number(r.beta))) * 2) / 2;
  const lineEnd = rf + xMax * (rm - rf);
  const ys = [rf, lineEnd, rm, ...all.map((r) => Number(r.loi_suat))];
  const { lo, hi, ticks } = niceTicks(Math.min(...ys), Math.max(...ys));
  const x = (v: number) => L + (v / xMax) * (W - L - R);
  const y = (v: number) => T + ((hi - v) / (hi - lo)) * (H - T - B);
  const labels = placeLabels(pts.map(({ r, bx, by }) => ({ id: r.symbol, x: x(bx), y: y(by), priority: Math.abs(Number(r.alpha)) })), [{ x: x(1), y: y(rm) }], pinned);
  const dim = (s: string) => (hover ? hover !== s : pinned.size > 0 && !pinned.has(s));
  const on = pts.find((p) => p.r.symbol === hover);
  const tip = on && { left: x(on.bx) > W - 260, top: Math.min(Math.max(y(on.by) - 40, T), H - B - 84) };
  return (
    <div className="gp-plot">
      <svg width="100%" viewBox={`0 0 ${W} ${H}`} role="img" className="gp-chart" style={{ height: "auto" }} onPointerLeave={() => setHover(null)}
        aria-label={`Đường SML từ Rf ${formatRatio(b.rf!.value, 2)} qua VN-Index (β 1, ${signed(b.rm!)}), ${pts.length} mã`}>
        {ticks.map((v) => <g key={v}><line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke={v === 0 ? "var(--muted)" : "var(--line)"} />
          <text x={L - 8} y={y(v) + 4} textAnchor="end" className="gp-tick">{`${Math.round(v * 100)}%`}</text></g>)}
        {Array.from({ length: xMax * 2 + 1 }, (_, i) => i / 2).map((v) => <text key={v} x={x(v)} y={H - 26} textAnchor="middle" className="gp-tick">{String(v).replace(".", ",")}</text>)}
        <text transform={`translate(14,${(T + H - B) / 2}) rotate(-90)`} textAnchor="middle" className="gp-tick" data-testid="sml-y-title">Lợi suất 250 phiên (giá đã điều chỉnh)</text>
        <text x={(L + W - R) / 2} y={H - 6} textAnchor="middle" className="gp-tick">Beta 250 phiên (β &lt; 1 phòng thủ · β &gt; 1 tấn công)</text>
        <line x1={x(1)} x2={x(1)} y1={T} y2={H - B} stroke="var(--muted)" strokeDasharray="3 4" />
        <line x1={x(0)} x2={x(xMax)} y1={y(rf)} y2={y(lineEnd)} stroke="var(--brand)" strokeWidth={2.5} />
        <text x={x(xMax) + 4} y={y(lineEnd) + 4} className="gp-end" fill="var(--brand)">SML</text>
        <circle cx={x(1)} cy={y(rm)} r={6} fill="none" stroke="var(--brand)" strokeWidth={2} />
        {pts.map(({ r, bx, by }) => <g key={r.symbol} onPointerEnter={() => setHover(r.symbol)} onClick={() => setHover(r.symbol)} style={{ cursor: "pointer" }}>
          <circle cx={x(bx)} cy={y(by)} r={hover === r.symbol ? 7 : 5} fill={r.tren_duong ? "var(--good)" : "var(--bad)"} fillOpacity={dim(r.symbol) ? (hover ? 0.35 : 0.25) : 0.85}
            stroke={r.held ? "var(--ink)" : "none"} strokeWidth={1.5}>
            <title>{r.symbol}</title></circle>
          <circle cx={x(bx)} cy={y(by)} r={10} fill="transparent" />
          {(labels.has(r.symbol) || hover === r.symbol) && <text x={x(bx) + 8} y={y(by) + 4} className="gp-tick"
            style={hover === r.symbol || pinned.has(r.symbol) ? { fontWeight: 700, fill: "var(--ink)" } : undefined}>{r.symbol}</text>}</g>)}
        {on && tip && <g data-testid="sml-tip" transform={`translate(${tip.left ? x(on.bx) - 252 : x(on.bx) + 14},${tip.top})`} pointerEvents="none">
          <rect width={238} height={84} rx={6} fill="var(--paper)" stroke="var(--line)" />
          <text x={10} y={20} className="gp-end" fill="var(--ink)">{on.r.symbol} · {kindText(on.r.loai)}{on.r.held ? " · đang nắm" : ""}</text>
          <text x={10} y={38} className="gp-tick">β {formatDecimal(on.r.beta, 2)} · lợi suất {signed(on.r.loi_suat!)}</text>
          <text x={10} y={56} className="gp-tick">Kỳ vọng CAPM {signed(on.r.ky_vong!)}</text>
          <text x={10} y={74} className="gp-tick" style={{ fill: on.r.tren_duong ? "var(--good)" : "var(--bad)" }}>Alpha {signed(on.r.alpha!)}</text></g>}
      </svg>
    </div>
  );
}

/** Định giá: the security market line of the watched tickers (public prices only). */
export function SmlView() {
  const [board, setBoard] = useState<Sml | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<SmlFilter>({ held: false, kind: "all", sector: "all" });
  const [find, setFind] = useState("");
  useEffect(() => { api<Sml>("fairvalue/sml").then(setBoard, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  if (error) return <p className="errors" role="alert">{error}</p>;
  if (!board) return null;
  const found = parseTickers(find);
  const pinned = new Set(found);
  const kept = filterSml(board.rows, filter);
  const rows = [...kept, ...board.rows.filter((r) => pinned.has(r.symbol) && !kept.includes(r))];  // a searched ticker shows whatever the filter
  const filtered = filter.held || filter.kind !== "all" || filter.sector !== "all" || found.length > 0;
  const status = findStatus(found, board.rows);
  return (
    <section className="surface" aria-label="Đường SML">
      <h2>Đường thị trường chứng khoán (SML)</h2>
      <p data-testid="sml-summary">{smlSummary(board)}</p>
      {board.rows.length > 0 && <div className="fv-search">
        <label className="choice">Tìm mã <input type="search" value={find} onChange={(e) => setFind(e.target.value)} placeholder="VD: HDB, TPB, VPB"
          aria-label="Tìm mã trên đường SML" size={18} /></label>
        <label className="choice">Ngành <select value={filter.sector} onChange={(e) => setFilter({ ...filter, sector: e.target.value })} aria-label="Lọc theo ngành">
          <option value="all">Tất cả ngành</option>
          {sectorOptions(board.rows).map((o) => <option key={o.name} value={o.name}>{o.name} ({o.count})</option>)}</select></label>
        <label className="choice"><input type="checkbox" checked={filter.held} onChange={(e) => setFilter({ ...filter, held: e.target.checked })} />Chỉ mã đang nắm</label>
        <div className="actions" role="radiogroup" aria-label="Loại">
          {([["all", "Tất cả"], ["phong_thu", "Phòng thủ (β < 1)"], ["tan_cong", "Tấn công (β > 1)"]] as const).map(([id, label]) => (
            <label key={id} className="choice"><input type="radio" name="sml-kind" checked={filter.kind === id} onChange={() => setFilter({ ...filter, kind: id })} />{label}</label>))}
        </div>
        <p className="caption" role="status" data-testid="sml-count">Đang hiện {rows.length}/{board.rows.length} mã
          {filtered && <> · <button type="button" className="link-btn" onClick={() => { setFilter({ held: false, kind: "all", sector: "all" }); setFind(""); }}>Bỏ lọc</button></>}</p>
        {status && <p className="caption" data-testid="sml-find">{status}</p>}
      </div>}
      {!board.ly_do && board.rf && board.rm && <SmlChart b={board} rows={rows} pinned={pinned} />}
      <p className="caption">Đường xanh dương: lợi suất kỳ vọng theo CAPM; vòng tròn rỗng là VN-Index (β = 1). Chấm xanh lá nằm trên đường, chấm đỏ nằm dưới;
        chấm có viền là mã đang nắm. Rê chuột hoặc chạm vào chấm để xem số; nhãn chồng nhau được ẩn, ưu tiên mã xa đường nhất; mã gõ vào ô Tìm mã luôn có nhãn đậm, các chấm khác mờ đi. {board.luu_y}</p>
      {rows.length > 0 && <details className="mc-table"><summary>Xem bảng theo mã</summary>
        <div className="tablewrap"><table className="fv-table" aria-label="SML theo mã">
          <thead><tr><th scope="col">Mã</th><th scope="col" className="num">β 250 phiên</th><th scope="col">Loại</th><th scope="col" className="num">Lợi suất</th>
            <th scope="col" className="num">Kỳ vọng CAPM</th><th scope="col" className="num">Alpha</th></tr></thead>
          <tbody>{smlRows({ ...board, rows }).map((r) => <tr key={r.symbol}><th scope="row">{r.symbol}{r.held ? " · đang nắm" : ""}</th>
            <td className="num">{formatDecimal(r.beta, 2)}</td><td>{kindText(r.loai)}</td>
            {r.alpha === null ? <td colSpan={3} className="muted">{r.ly_do ?? "Thiếu số"}</td> : <>
              <td className="num">{signed(r.loi_suat!)}</td><td className="num">{signed(r.ky_vong!)}</td><td className="num">{signed(r.alpha)}</td></>}</tr>)}</tbody>
        </table></div></details>}
    </section>
  );
}
