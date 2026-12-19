"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

/** Đường SML (CGBA buổi 6, 19/12/2026): each watched ticker's 250-session return against Rf + β × (Rm − Rf); ratios as decimal strings. */
export type Kind = "phong_thu" | "tan_cong" | "bang_thi_truong";
export type SmlRow = { symbol: string; beta: string | null; loai: Kind | null; loi_suat: string | null; ky_vong: string | null; alpha: string | null;
  tren_duong: boolean | null; ly_do: string | null };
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

const W = 640, H = 340, L = 52, R = 16, T = 16, B = 40;

function Chart({ b }: { b: Sml }) {
  const pts = b.rows.filter((r) => r.beta !== null && r.loi_suat !== null).map((r) => ({ r, x: Number(r.beta), y: Number(r.loi_suat) }));
  const rf = Number(b.rf!.value), rm = Number(b.rm);
  const xMax = Math.max(2, ...pts.map((p) => p.x)) * 1.05;
  const lineEnd = rf + xMax * (rm - rf);
  const ys = [rf, lineEnd, rm, ...pts.map((p) => p.y)];
  const pad = (Math.max(...ys) - Math.min(...ys)) * 0.08 || 0.05;
  const yMin = Math.min(...ys) - pad, yMax = Math.max(...ys) + pad;
  const x = (v: number) => L + (v / xMax) * (W - L - R);
  const y = (v: number) => T + ((yMax - v) / (yMax - yMin)) * (H - T - B);
  const step = (yMax - yMin) / 5;
  const ticks = Array.from({ length: 6 }, (_, i) => yMin + i * step);
  return (
    <div className="gp-plot">
      <svg width="100%" viewBox={`0 0 ${W} ${H}`} role="img" className="gp-chart" style={{ maxWidth: W, height: "auto" }}
        aria-label={`Đường SML từ Rf ${formatRatio(b.rf!.value, 2)} qua VN-Index (β 1, ${signed(b.rm!)}), ${pts.length} mã`}>
        {ticks.map((v) => <g key={v}><line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke="var(--line)" />
          <text x={L - 6} y={y(v) + 4} textAnchor="end" className="gp-tick">{`${Math.round(v * 100)}%`}</text></g>)}
        {[0, 0.5, 1, 1.5, 2, 2.5, 3].filter((v) => v <= xMax).map((v) => <text key={v} x={x(v)} y={H - 22} textAnchor="middle" className="gp-tick">{String(v).replace(".", ",")}</text>)}
        <text x={(L + W - R) / 2} y={H - 6} textAnchor="middle" className="gp-tick">Beta 250 phiên</text>
        <line x1={x(1)} x2={x(1)} y1={T} y2={H - B} stroke="var(--line)" strokeDasharray="2 4" />
        <line x1={x(0)} x2={x(xMax)} y1={y(rf)} y2={y(lineEnd)} stroke="var(--brand)" strokeWidth={2} />
        <circle cx={x(1)} cy={y(rm)} r={5} fill="none" stroke="var(--brand)" strokeWidth={2} />
        {pts.map(({ r, x: bx, y: by }) => <g key={r.symbol}><circle cx={x(bx)} cy={y(by)} r={4} fill={r.tren_duong ? "var(--good)" : "var(--bad)"}>
          <title>{`${r.symbol}: β ${formatDecimal(r.beta, 2)}, lợi suất ${signed(r.loi_suat!)}, kỳ vọng ${signed(r.ky_vong!)}, alpha ${signed(r.alpha!)}`}</title></circle>
          <text x={x(bx) + 6} y={y(by) + 4} className="gp-tick">{r.symbol}</text></g>)}
      </svg>
    </div>
  );
}

/** Định giá: the security market line of the watched tickers (public prices only). */
export function SmlView() {
  const [board, setBoard] = useState<Sml | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Sml>("fairvalue/sml").then(setBoard, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  if (error) return <p className="errors" role="alert">{error}</p>;
  if (!board) return null;
  return (
    <section className="surface" aria-label="Đường SML">
      <h2>Đường thị trường chứng khoán (SML)</h2>
      <p data-testid="sml-summary">{smlSummary(board)}</p>
      {!board.ly_do && board.rf && board.rm && <Chart b={board} />}
      <p className="caption">Đường xanh dương: lợi suất kỳ vọng theo CAPM; vòng tròn rỗng là VN-Index (β = 1). Chấm xanh lá nằm trên đường, chấm đỏ nằm dưới. Rê chuột lên chấm để xem số. {board.luu_y}</p>
      {board.rows.length > 0 && <details className="mc-table"><summary>Xem bảng theo mã</summary>
        <div className="tablewrap"><table className="fv-table" aria-label="SML theo mã">
          <thead><tr><th scope="col">Mã</th><th scope="col" className="num">β 250 phiên</th><th scope="col">Loại</th><th scope="col" className="num">Lợi suất</th>
            <th scope="col" className="num">Kỳ vọng CAPM</th><th scope="col" className="num">Alpha</th></tr></thead>
          <tbody>{smlRows(board).map((r) => <tr key={r.symbol}><th scope="row">{r.symbol}</th>
            <td className="num">{formatDecimal(r.beta, 2)}</td><td>{kindText(r.loai)}</td>
            {r.alpha === null ? <td colSpan={3} className="muted">{r.ly_do ?? "Thiếu số"}</td> : <>
              <td className="num">{signed(r.loi_suat!)}</td><td className="num">{signed(r.ky_vong!)}</td><td className="num">{signed(r.alpha)}</td></>}</tr>)}</tbody>
        </table></div></details>}
    </section>
  );
}
