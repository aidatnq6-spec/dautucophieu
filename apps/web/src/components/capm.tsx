"use client";
import { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Damodaran = { erp: string; erp_cds: string | null; rating: string | null; published: string | null };
type Capm = { version: number; rf: { value: string; date: string } | null; beta: { value: string; date: string | null } | null; erp: string | null;
  erp_source: "owner" | "damodaran" | null; owner_erp: string | null; damodaran: Damodaran | null;
  required_return: string; ke: string | null; reason: string | null; wacc?: Wacc | null; roic_wacc?: Spread | null; dcf?: Dcf | null; dcf_fcfe?: Fcfe | null;
  beta_khung?: BetaProfile; thanh_khoan?: Liquidity; kd_tong_hop?: SyntheticKd; cau_truc_toi_uu?: Ocs };
/** Cấu trúc vốn tối ưu (CGBA buổi 6 phần 2, 19/12/2026): Damodaran's WACC curve over debt ratios 0–90%; ratios as decimal strings. */
export type OcsLevel = { ty_le_no: string; beta: string; ke: string; he_so: string | null; hang: string | null; kd: string | null; thue: string; wacc: string };
export type Ocs = { quy: string | null; ebit_4_quy: string | null; no_vay: string | null; von_hoa: string | null; ngay_bang: string | null;
  moc_kd: { cach: "kd_thuc_te" | "spread_quoc_gia"; phan_bu: string; hang_thuc_te: string | null } | null; phang: boolean | null;
  bien?: boolean | null; giai_thich_bien?: string | null;
  beta_khong_no?: string; ty_le_no_hien_tai?: string; wacc_hien_tai?: string; hang_hien_tai?: string | null; ty_le_no_toi_uu?: string;
  wacc_toi_thieu?: string; chenh_wacc?: string; nhanh?: "trai" | "phai" | "gan_toi_uu"; duong: OcsLevel[];
  do_nhay: { gia: string; ty_le_no_hien_tai: string; ty_le_no_toi_uu: string; wacc_toi_thieu: string; nhanh: string }[]; ly_do: string | null; luu_y: string };

/** The optimum at the 90% edge (owner, 19/12/2026): the model's limit, not room to borrow; null otherwise. */
export function ocsEdgeNote(o: Ocs | null | undefined): string | null {
  return o?.bien && o.giai_thich_bien ? `${o.giai_thich_bien}.` : null;
}

const SIDE = { trai: "nhánh trái: mô hình cho rằng còn dư địa vay", phai: "nhánh phải: mô hình cho rằng nợ đang nhiều hơn mức tối ưu", gan_toi_uu: "gần mức tối ưu" };

/** Today's debt ratio against the lowest WACC, the reason when there is no curve, or null without a view. */
export function ocsLine(o: Ocs | null | undefined): string | null {
  if (!o) return null;
  if (o.ly_do || !o.nhanh) return `Cấu trúc vốn tối ưu: chưa tính được (${o.ly_do ?? "thiếu số"}).`;
  const gap = `WACC cao hơn mức thấp nhất ${formatDecimal(String(Number(o.chenh_wacc) * 100), 2)} điểm`;
  const side = o.nhanh === "gan_toi_uu" ? `${SIDE.gan_toi_uu} (${gap})` : `${SIDE[o.nhanh]} (${gap})`;
  return `Cấu trúc vốn tối ưu: nợ vay ${formatRatio(o.ty_le_no_hien_tai, 1)} giá trị (nợ + vốn hóa), WACC mô hình ${formatRatio(o.wacc_hien_tai, 2)}; `
    + `thấp nhất ${formatRatio(o.wacc_toi_thieu, 2)} ở mức nợ ${formatRatio(o.ty_le_no_toi_uu, 0)} → ${side}.`
    + (o.phang ? " Đường gần phẳng: chênh lệch nhỏ, không đủ kết luận." : "");
}

/** Today's and the optimal debt ratio at price −20%, today and +20%, or null without them. */
export function ocsSensitivity(o: Ocs | null | undefined): string | null {
  if (!o?.do_nhay.length) return null;
  const name = (g: string) => (g === "0.00" ? "giá hôm nay" : `giá ${g.startsWith("-") ? "−" : "+"}${formatRatio(g.replace("-", ""), 0)}`);
  return `Khi ${o.do_nhay.map((x, i) => `${name(x.gia)}: ${i === 0 ? "nợ hiện tại " : ""}${formatRatio(x.ty_le_no_hien_tai, 1)}, tối ưu ${formatRatio(x.ty_le_no_toi_uu, 0)}`).join("; ")}.`;
}

/** The WACC curve: debt ratio across, WACC up, today's ratio and the optimum marked; levels far above the bottom are clipped. */
export function OcsChart({ o }: { o: Ocs }) {
  if (!o.duong.length || !o.wacc_toi_thieu) return null;
  const W = 640, H = 220, L = 52, R = 16, T = 14, B = 36;
  const low = Number(o.wacc_toi_thieu);
  const top = Math.max(low + 0.02, ...o.duong.map((r) => Number(r.wacc)).filter((v) => v <= low + 0.04));
  const x = (w: number) => L + (w / 0.9) * (W - L - R);
  const y = (v: number) => T + ((top - Math.min(v, top)) / (top - (low - 0.002))) * (H - T - B);
  const path = o.duong.map((r, i) => `${i ? "L" : "M"}${x(Number(r.ty_le_no))},${y(Number(r.wacc))}`).join(" ");
  const now = Number(o.ty_le_no_hien_tai);
  return <svg width="100%" viewBox={`0 0 ${W} ${H}`} role="img" className="gp-chart" style={{ maxWidth: W, height: "auto" }} data-testid="ocs-chart"
    aria-label={`Đường WACC theo tỷ lệ nợ: thấp nhất ${formatRatio(o.wacc_toi_thieu, 2)} ở ${formatRatio(o.ty_le_no_toi_uu, 0)}, hiện tại ${formatRatio(o.ty_le_no_hien_tai, 1)}`}>
    {[low, (low + top) / 2, top].map((v) => <g key={v}><line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke="var(--line)" />
      <text x={L - 6} y={y(v) + 4} textAnchor="end" className="gp-tick">{formatRatio(String(v), 1)}</text></g>)}
    {o.duong.map((r) => <text key={r.ty_le_no} x={x(Number(r.ty_le_no))} y={H - 18} textAnchor="middle" className="gp-tick">{formatRatio(r.ty_le_no, 0)}</text>)}
    <text x={(L + W - R) / 2} y={H - 3} textAnchor="middle" className="gp-tick">Nợ vay ÷ (nợ vay + vốn hóa)</text>
    <path d={path} fill="none" stroke="var(--brand)" strokeWidth={2} />
    {o.duong.map((r) => <circle key={r.ty_le_no} cx={x(Number(r.ty_le_no))} cy={y(Number(r.wacc))} r={Number(r.wacc) > top ? 4 : 3}
      fill={r.ty_le_no === o.ty_le_no_toi_uu ? "var(--good)" : Number(r.wacc) > top ? "none" : "var(--brand)"} stroke="var(--brand)">
      <title>{`Nợ ${formatRatio(r.ty_le_no, 0)}: WACC ${formatRatio(r.wacc, 2)}, Ke ${formatRatio(r.ke, 2)}${r.kd ? `, Kd ${formatRatio(r.kd, 2)} (${r.hang})` : ""}`}</title></circle>)}
    {now <= 0.9 && <><line x1={x(now)} x2={x(now)} y1={T} y2={H - B} stroke="var(--ink)" strokeDasharray="3 4" />
      <text x={x(now) + 4} y={T + 10} className="gp-tick">hiện tại</text></>}
  </svg>;
}
/** Kd tổng hợp (CGBA buổi 6 phần 2, 19/12/2026): Rf + country default spread + the coverage rating's spread (Damodaran); ratios as decimal strings. */
export type SyntheticKd = { quy: string | null; ebit_4_quy: string | null; lai_vay_4_quy: string | null; he_so: string | null; hang: string | null;
  spread_doanh_nghiep: string | null; spread_quoc_gia: string | null; rf: string | null; kd: string | null; kd_thuc_te: string | null;
  chenh_lech: string | null; ngay_bang: string | null; ly_do: string | null; luu_y: string };

/** The synthetic Kd with its parts and the actual Kd against it, the reason when it cannot be rated, or null without a view. */
export function syntheticKdLine(k: SyntheticKd | null | undefined): string | null {
  if (!k) return null;
  if (!k.kd) return `Kd tổng hợp: chưa tính được (${k.ly_do ?? "thiếu số"}).`;
  const head = `Kd tổng hợp ${formatRatio(k.kd, 2)} = Rf ${formatRatio(k.rf, 2)} + spread quốc gia ${formatRatio(k.spread_quoc_gia, 2)} `
    + `+ spread hạng ${k.hang} ${formatRatio(k.spread_doanh_nghiep, 2)} (EBIT 4 quý${k.quy ? ` đến ${quarterEnd(k.quy)}` : ""} gấp `
    + `${formatDecimal(k.he_so, 2)} lần lãi vay; bảng Damodaran ${k.ngay_bang ?? ""})`;
  if (!k.kd_thuc_te || !k.chenh_lech) return `${head}.`;
  const gap = Number(k.chenh_lech);
  return `${head}; Kd thực tế ${formatRatio(k.kd_thuc_te, 2)}, ${gap < 0 ? "thấp" : "cao"} hơn ${formatDecimal(String(Math.abs(gap) * 100), 2)} điểm.`;
}
/** Điều kiện thanh khoản của beta (CGBA buổi 6, 19/12/2026): average matched volume over 20 sessions against the floor. */
export type Liquidity = { khop_binh_quan: number | null; so_phien: number; nguong: number; kem_tin_cay: boolean | null; ly_do: string | null;
  dlom?: string; ke_dlom?: string | null };

/** The warning when thin trading makes the beta unreliable, else null (Ke keeps the ticker's beta, owner 19/12/2026). */
export function liquidityNote(l: Liquidity | null | undefined): string | null {
  if (!l?.kem_tin_cay || l.khop_binh_quan === null) return null;
  return `Beta kém tin cậy: khớp bình quân ${l.so_phien} phiên ${formatDecimal(String(l.khop_binh_quan), 0)} cp, dưới ${formatDecimal(String(l.nguong), 0)} cp/phiên `
    + "nên giá ít phản ánh biến động thị trường; Ke vẫn dùng beta của mã."
    + (l.ke_dlom && l.dlom ? ` Tham khảo: Ke cộng chiết khấu thiếu thanh khoản (DLOM) ${formatDecimal(String(Number(l.dlom) * 100), 0)} điểm % là ${formatRatio(l.ke_dlom, 2)}.` : "");
}
/** Beta theo nhiều khung (CGBA buổi 6, 19/12/2026): Cov/Var of daily returns per window; ratios as decimal strings. */
export type BetaWindow = { phien: number; beta: string | null; r2: string | null; rieng: string | null; so_phien: number; ly_do: string | null; t?: string | null };
export type BetaProfile = { khung: BetaWindow[]; vn30: BetaWindow; den_ngay: string | null; luu_y: string; beta_am?: string[]; canh_bao?: string | null;
  gan_0?: string[]; ghi_chu?: string | null };

/** Beta âm (CGBA buổi 6 phần 2, 19/12/2026): the windows with a negative beta and the call to check the data, else null. */
export function betaNegativeNote(p: BetaProfile | null | undefined): string | null {
  return p?.canh_bao ? `${p.canh_bao}.` : null;
}

/** A negative beta inside the noise (|t| < 2, owner 19/12/2026): read as near zero, a plain note rather than a warning. */
export function betaNearZeroNote(p: BetaProfile | null | undefined): string | null {
  return p?.ghi_chu ? `${p.ghi_chu}.` : null;
}

const betaCell = (w: BetaWindow) => (w.beta ? formatDecimal(w.beta, 2) : `chưa tính được (${w.ly_do ?? "thiếu số"})`);

/** The beta of each window and against VN30, or null without a view. */
export function betaWindowsLine(p: BetaProfile | null | undefined): string | null {
  if (!p) return null;
  const on = p.den_ngay ? ` (đến ${p.den_ngay.split("-").reverse().join("/")})` : "";
  const vn30 = p.vn30.beta ? `so với VN30 (${p.vn30.phien} phiên) ${betaCell(p.vn30)}` : `so với VN30 ${betaCell(p.vn30)}`;
  return `Beta theo khung${on}: ${[...p.khung.map((w) => `${w.phien} phiên ${betaCell(w)}`), vn30].join(" · ")}.`;
}

/** Phòng thủ hay tấn công (CGBA buổi 6, owner 19/12/2026: β < 1 phòng thủ, β > 1 tấn công) on the 250-session beta, else null. */
export function betaKindNote(p: BetaProfile | null | undefined): string | null {
  const w = p?.khung.find((k) => k.phien === 250);
  if (!w?.beta) return null;
  const b = Number(w.beta), shown = formatDecimal(w.beta, 2);
  return b < 1 ? `β 250 phiên ${shown} < 1: cổ phiếu phòng thủ, thường biến động ít hơn thị trường.`
    : b > 1 ? `β 250 phiên ${shown} > 1: cổ phiếu tấn công, thường biến động mạnh hơn thị trường.` : `β 250 phiên ${shown}: biến động như thị trường.`;
}

/** R² of the 250-session window: the market's share of the daily moves and the company's own, or null without a view. */
export function betaR2Line(p: BetaProfile | null | undefined): string | null {
  const w = p?.khung.find((k) => k.phien === 250);
  if (!w) return null;
  if (!w.r2 || !w.rieng) return `R² 250 phiên: chưa tính được (${w.ly_do ?? "thiếu số"}).`;
  return `R² 250 phiên ${formatRatio(w.r2, 1)}: thị trường giải thích ${formatRatio(w.r2, 1)} biến động ngày của mã; `
    + `${formatRatio(w.rieng, 1)} là rủi ro riêng của công ty (đa dạng hóa giảm được).`;
}
/** DCF ngược (CGBA bài 4.1.2, 16/12/2026): the growth today's price implies, and DCF equity over market cap at WACC ± 1 and growth ± 1 point. */
export type Dcf = { nam: string[]; fcff_binh_quan: string | null; ev_thi_truong: string | null; no_rong: string | null; tang_truong_ngam_dinh: string | null;
  tang_truong_goc: string | null; do_nhay: { wacc: string; tang_truong: string; lan_von_hoa: string | null }[]; reason: string | null; luu_y: string;
  nam_lo?: string[]; nam_cong_quy?: string[] };

const billions = (v: string) => { const [i] = v.replace("-", "").split("."); const sign = v.startsWith("-") ? "−" : "";
  return `${sign}${formatDecimal(i.length > 9 ? `${i.slice(0, -9)}.${i.slice(-9)}` : `0.${i.padStart(9, "0")}`, 0)} tỷ`; };

/** The implied-growth sentence, the reason when DCF does not apply, or null without a view. */
export function dcfLine(d: Dcf | null | undefined): string | null {
  if (!d) return null;
  if (d.reason || !d.tang_truong_ngam_dinh) return `DCF ngược: chưa tính được (${d.reason ?? "thiếu số"}).`;
  return `DCF ngược: giá hôm nay ngầm định FCFF tăng đều ${formatRatio(d.tang_truong_ngam_dinh, 2)}/năm mãi mãi (FCFF bình quân `
    + `${d.nam[0]}–${d.nam[d.nam.length - 1]}: ${billions(d.fcff_binh_quan!)}`
    + `${d.nam_lo?.length ? `, năm lỗ ${d.nam_lo.join(", ")} tính thuế suất 0%` : ""}`
    + `${d.nam_cong_quy?.length ? `, năm ${d.nam_cong_quy.join(", ")} cộng 4 quý vì báo cáo năm thiếu dòng` : ""}; EV theo giá: ${billions(d.ev_thi_truong!)}).`;
}

/** The sensitivity grid: WACC down the side, growth across, DCF equity value in times today's market cap. */
export function dcfGrid(d: Dcf | null | undefined): { growths: string[]; rows: { wacc: string; cells: string[] }[] } | null {
  if (!d || d.do_nhay.length === 0) return null;
  const growths = [...new Set(d.do_nhay.map((c) => c.tang_truong))];
  const waccs = [...new Set(d.do_nhay.map((c) => c.wacc))];
  return { growths: growths.map((g) => formatRatio(g, 1)), rows: waccs.map((w) => ({ wacc: formatRatio(w, 1),
    cells: growths.map((g) => { const c = d.do_nhay.find((x) => x.wacc === w && x.tang_truong === g); return c?.lan_von_hoa ? formatDecimal(c.lan_von_hoa, 2) : "—"; }) })) };
}
/** DCF ngược theo FCFE (CGBA buổi 6 phần 2, 19/12/2026): CFO − capex + vay ròng, three-year average, discounted at Ke. */
export type Fcfe = { nam: string[]; nam_cong_quy: string[]; theo_nam: { nam: string; cfo: string; capex: string; vay_rong: string; fcfe: string }[];
  fcfe_binh_quan: string | null; ke: string | null; von_chu_thi_truong: string | null; tang_truong_ngam_dinh: string | null; tang_truong_goc: string | null;
  do_nhay: { ke: string; tang_truong: string; lan_von_hoa: string | null }[]; reason: string | null; luu_y: string };

/** The implied-growth sentence at Ke (or the reason), then each year's FCFE and its parts; null without a view. */
export function fcfeLine(f: Fcfe | null | undefined): string | null {
  if (!f) return null;
  const years = f.theo_nam.length ? " FCFE từng năm: " + f.theo_nam.map((y) => `${y.nam} ${billions(y.fcfe)} (CFO ${billions(y.cfo)}, `
    + `capex ${billions(y.capex)}, vay ròng ${billions(y.vay_rong)})`).join("; ") + "." : "";
  if (f.reason || !f.tang_truong_ngam_dinh) return `DCF ngược theo FCFE: chưa tính được (${f.reason ?? "thiếu số"}).${years}`;
  return `DCF ngược theo FCFE: giá hôm nay ngầm định FCFE tăng đều ${formatRatio(f.tang_truong_ngam_dinh, 2)}/năm mãi mãi với Ke ${formatRatio(f.ke, 2)} `
    + `(FCFE bình quân ${f.nam[0]}–${f.nam[f.nam.length - 1]}: ${billions(f.fcfe_binh_quan!)}`
    + `${f.nam_cong_quy.length ? `, năm ${f.nam_cong_quy.join(", ")} cộng 4 quý vì báo cáo năm thiếu dòng` : ""}; vốn chủ theo giá: ${billions(f.von_chu_thi_truong!)}).${years}`;
}

/** The FCFE grid: Ke down the side, growth across, equity value in times today's market cap. */
export function fcfeGrid(f: Fcfe | null | undefined): { growths: string[]; rows: { ke: string; cells: string[] }[] } | null {
  if (!f || f.do_nhay.length === 0) return null;
  const growths = [...new Set(f.do_nhay.map((c) => c.tang_truong))];
  const kes = [...new Set(f.do_nhay.map((c) => c.ke))];
  return { growths: growths.map((g) => formatRatio(g, 1)), rows: kes.map((k) => ({ ke: formatRatio(k, 1),
    cells: growths.map((g) => { const c = f.do_nhay.find((x) => x.ke === k && x.tang_truong === g); return c?.lan_von_hoa ? formatDecimal(c.lan_von_hoa, 2) : "—"; }) })) };
}
/** ROIC dưới WACC (CGBA bài 3.2, 16/12/2026): VNDirect's four-quarter ROIC against the WACC of the same quarter. */
export type Spread = { quy: string | null; roic: string | null; wacc: string | null; chenh_lech: string | null; huy_gia_tri: boolean | null;
  cau: string | null; ly_do: string | null; luu_y: string };

/** ROIC against WACC with the gap, the reason when they cannot be compared, or null without a view. */
export function spreadLine(s: Spread | null | undefined): string | null {
  if (!s) return null;
  if (s.huy_gia_tri === null) return `ROIC so với WACC: chưa so được (${s.ly_do ?? "thiếu số"}).`;
  return `ROIC 4 quý ${formatRatio(s.roic, 2)} so với WACC ${formatRatio(s.wacc, 2)}: chênh ${formatRatio(s.chenh_lech, 2)}.`;
}
/** Chi phí vốn bình quân (CGBA bài 3.2, 16/12/2026): book weights of the latest quarter, Kd floored at Rf, T = 20%; ratios as decimal strings. */
export type Wacc = { quy: string | null; no_vay: string | null; von_chu: string | null; lai_vay_4_quy: string | null; kd_thuc_te: string | null;
  kd: string | null; kd_la_rf: boolean; thue: string; ty_le_no: string | null; ty_le_von_chu: string | null; ke: string | null;
  beta_khong_no: string | null; wacc: string | null; reason: string | null; luu_y: string; vay_moi?: boolean;
  von_hoa?: string | null; ty_le_no_so_sach?: string | null; wacc_so_sach?: string | null;
  lai_suat_nen?: string | null; ngay_lai_suat_nen?: string | null; spread_ngam_dinh?: string | null; ty_le_vay_ngan_han?: string | null;
  kd_chi_phi?: string | null; kd_tien_tra?: string | null; kd_theo_tien_tra?: boolean };

const quarterEnd = (q: string) => { const [y, n] = q.split("-Q"); return `${["31/03", "30/06", "30/09", "31/12"][Number(n) - 1]}/${y}`; };

/** WACC as one sentence with its weights and costs, the reason when it is missing, or null without a view. */
export function waccLine(w: Wacc | null | undefined): string | null {
  if (!w) return null;
  // E at market value since 18/12/2026 (CGBA buổi 5): the book-value WACC rides beside it
  const book = w.wacc_so_sach ? `theo vốn chủ sổ sách: ${formatRatio(w.wacc_so_sach, 2)}` : null;
  if (!w.wacc) return `Chi phí vốn bình quân (WACC): chưa tính được (${w.reason ?? "thiếu số"})${book ? `; ${book}` : ""}.`;
  const equity = w.von_hoa ? "vốn chủ theo giá thị trường" : "vốn chủ";
  const debt = w.kd ? `nợ vay ${formatRatio(w.ty_le_no, 1)} × Kd ${formatRatio(w.kd, 2)} × (1 − ${formatRatio(w.thue, 0)}) + ${equity} ${formatRatio(w.ty_le_von_chu, 1)} × ` : "";
  return `Chi phí vốn bình quân (WACC)${w.quy ? ` quý ${quarterEnd(w.quy)}` : ""}: ${formatRatio(w.wacc, 2)} = ${debt}Ke ${w.kd ? formatRatio(w.ke, 2) : "(không có nợ vay)"}`
    + (w.beta_khong_no ? ` · β không đòn bẩy ${formatDecimal(w.beta_khong_no, 2)}` : "") + (book && w.von_hoa ? ` · ${book}` : "");
}

/** The note when the bond yield stood in for a lower actual cost of debt, else null. */
export function waccFloorNote(w: Wacc | null | undefined): string | null {
  if (w?.vay_moi && w.kd) return `Vay mới trong năm, chưa có lãi vay đủ 4 quý nên Kd lấy Rf ${formatRatio(w.kd, 2)}.`;
  if (!w?.kd_la_rf || !w.kd_thuc_te || !w.kd) return null;
  return `Kd thực tế ${formatRatio(w.kd_thuc_te, 2)} thấp hơn Rf (thường do vốn hóa lãi vay hoặc vay rất ít) nên lấy Rf ${formatRatio(w.kd, 2)}.`;
}

/** Kd theo tiền lãi đã trả (18/12/2026): the note when interest paid in cash, above the expense, set the actual cost of debt, else null. */
export function kdPaidNote(w: Wacc | null | undefined): string | null {
  if (!w?.kd_theo_tien_tra || !w.kd_tien_tra || !w.kd_chi_phi) return null;
  return `Kd lấy theo tiền lãi đã trả ${formatRatio(w.kd_tien_tra, 2)}, cao hơn chi phí lãi vay ${formatRatio(w.kd_chi_phi, 2)}: phần chênh thường là lãi vay vốn hóa vào tài sản.`;
}

/** Lãi suất nền (CGBA buổi 5, 18/12/2026): the 12-month VND deposit rate and how far the actual cost of debt sits from it, else null. */
export function kdBaseNote(w: Wacc | null | undefined): string | null {
  if (!w?.lai_suat_nen) return null;
  const on = w.ngay_lai_suat_nen ? `, ${w.ngay_lai_suat_nen.split("-").reverse().join("/")}` : "";
  const head = `Lãi suất nền (tiền gửi VND 12 tháng${on}) ${formatRatio(w.lai_suat_nen, 2)}`;
  if (!w.spread_ngam_dinh || !w.kd_thuc_te) return `${head}.`;
  const gap = Number(w.spread_ngam_dinh);
  const points = formatDecimal(String(Math.abs(gap) * 100), 2);
  const short = w.ty_le_vay_ngan_han ? `, nợ vay ${formatRatio(w.ty_le_vay_ngan_han, 0)} ngắn hạn` : "";
  return gap < 0
    ? `${head}; Kd thực tế ${formatRatio(w.kd_thuc_te, 2)} thấp hơn nền ${points} điểm${short} (như Hòa Phát trong bài: vay ngắn hạn, vốn hóa lãi vay, vay ngoại tệ lãi thấp, hoán đổi lãi suất, hay vay rất ít; đọc thuyết minh vay).`
    : `${head}; Kd thực tế ${formatRatio(w.kd_thuc_te, 2)} cao hơn nền ${points} điểm${short} (spread của doanh nghiệp).`;
}

const day = (iso: string | null) => (iso ? iso.split("-").reverse().join("/") : "");
const pct = (v: string) => `${v.replace(".", ",")}%`;

/** Ke = Rf + β × ERP as a sentence with each input and its date, against the owner's required return. */
function Formula({ c, market }: { c: Capm; market: boolean }) {
  if (!c.ke) return <p className="muted">Chưa tính được: {c.reason}.</p>;
  return <p><strong>Chi phí vốn chủ theo CAPM: {formatRatio(c.ke, 2)}</strong>
    <span className="caption"> = Rf {pct(c.rf!.value)} (TPCP 10 năm, {day(c.rf!.date)}) + β {market ? "1 (thị trường)" : `${formatDecimal(c.beta!.value, 2)} (VNDirect, ${day(c.beta!.date)})`}
      {" × "}ERP {pct(c.erp!)} ({c.erp_source === "owner" ? "bạn nhập" : `Damodaran, ${day(c.damodaran?.published ?? null)}`}) · lợi suất yêu cầu đang đặt {formatRatio(c.required_return, 1)}</span></p>;
}

/** Cài đặt: the equity risk premium (the owner's, else Damodaran's for Vietnam), and the market cost of equity it gives (β = 1). A hint, never applied. */
export function CapmSettings() {
  const [view, setView] = useState<Capm | null>(null);
  const [erp, setErp] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  // Fill the box only while it is still empty, so a late reload never wipes what the owner is typing.
  useEffect(() => { api<Capm>("fairvalue/capm").then((v) => { setView(v); setErp((typed) => typed || (v.owner_erp ?? "").replace(".", ",")); },
    (e) => setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  async function save(value: string | null) {
    if (!view) return;
    try {
      const v = await api<Capm>("fairvalue/capm", { method: "PUT", body: { erp: value, expected_version: view.version, request_id: requestId() } });
      setView(v); setMessage(null); if (value === null) setErp("");
    } catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); }
  }
  return (
    <section className="surface" aria-label="Gợi ý CAPM">
      <h2>Gợi ý lợi suất yêu cầu (CAPM)</h2>
      <p className="caption">Ke = lợi suất trái phiếu Chính phủ 10 năm + beta × phần bù rủi ro vốn cổ phần (ERP). ERP mặc định lấy từ bảng quốc gia của
        Damodaran (NYU Stern) cho Việt Nam, tự đọc lại hằng tuần; bạn nhập số riêng thì phần mềm dùng số của bạn. Chỉ để tham khảo khi đặt Lợi suất yêu cầu ở
        mục trên; phần mềm không tự đổi. Trang từng mã tính theo beta của mã.</p>
      {view && <Formula c={view} market />}
      {view?.damodaran ? <p className="caption" data-testid="erp-damodaran">Damodaran cho Việt Nam: ERP {pct(view.damodaran.erp)}
        {view.damodaran.rating ? ` (theo xếp hạng Moody's ${view.damodaran.rating})` : ""}
        {view.damodaran.erp_cds ? `; theo CDS ${pct(view.damodaran.erp_cds)}` : ""}; bảng cập nhật ngày {day(view.damodaran.published)}.</p>
        : view && <p className="caption">Chưa tải được bảng Damodaran; lịch chạy sau giờ đóng cửa sẽ thử lại.</p>}
      <div className="formgrid"><label className="field">Phần bù rủi ro vốn cổ phần, ERP (%) — để trống là dùng số Damodaran
        <input inputMode="decimal" value={erp} placeholder={view?.damodaran ? view.damodaran.erp.replace(".", ",") : "7,8"} disabled={!view}
          onChange={(e) => setErp(e.target.value)} /></label></div>
      <div className="actions"><button className="btn primary" disabled={!view || !erp.trim()} onClick={() => void save(erp.trim())}>
        <Save size={16} aria-hidden="true" />Lưu ERP</button>
        {view?.erp_source === "owner" && <button className="btn" onClick={() => void save(null)}>Dùng số Damodaran</button>}</div>
      {message && <p className="errors" role="alert">{message}</p>}
    </section>
  );
}

/** Ticker page: the cost of equity on this ticker's beta. */
export function CapmTicker({ symbol }: { symbol: string }) {
  const [view, setView] = useState<Capm | null>(null);
  useEffect(() => { api<Capm>(`fairvalue/capm/${encodeURIComponent(symbol)}`).then(setView, () => setView(null)); }, [symbol]);
  if (!view) return null;
  const line = waccLine(view.wacc);
  return <div aria-label={`CAPM ${symbol}`} role="group"><Formula c={view} market={false} />
    {liquidityNote(view.thanh_khoan) && <p data-testid="beta-thanh-khoan"><span className="pill warn">{liquidityNote(view.thanh_khoan)}</span></p>}
    {betaNegativeNote(view.beta_khung) && <p data-testid="beta-am"><span className="pill warn">{betaNegativeNote(view.beta_khung)}</span></p>}
    {betaWindowsLine(view.beta_khung) && <p data-testid="beta-khung">{betaWindowsLine(view.beta_khung)} {betaKindNote(view.beta_khung) && <>{betaKindNote(view.beta_khung)} </>}{betaNearZeroNote(view.beta_khung) && <>{betaNearZeroNote(view.beta_khung)} </>}{betaR2Line(view.beta_khung)}
      {" "}<span className="caption">{view.beta_khung?.luu_y}</span></p>}
    {line && <p data-testid="wacc">{line}{waccFloorNote(view.wacc) && <> {waccFloorNote(view.wacc)}</>}{kdPaidNote(view.wacc) && <> {kdPaidNote(view.wacc)}</>}{kdBaseNote(view.wacc) && <> {kdBaseNote(view.wacc)}</>}
      {" "}<span className="caption">{view.wacc?.luu_y}</span></p>}
    {syntheticKdLine(view.kd_tong_hop) && <p data-testid="kd-tong-hop">{syntheticKdLine(view.kd_tong_hop)} <span className="caption">{view.kd_tong_hop?.luu_y}</span></p>}
    {ocsLine(view.cau_truc_toi_uu) && <div data-testid="cau-truc-toi-uu"><p>{ocsLine(view.cau_truc_toi_uu)} {ocsSensitivity(view.cau_truc_toi_uu)}</p>
      {ocsEdgeNote(view.cau_truc_toi_uu) && <p data-testid="cau-truc-bien"><span className="pill warn">{ocsEdgeNote(view.cau_truc_toi_uu)}</span></p>}
      {view.cau_truc_toi_uu && <OcsChart o={view.cau_truc_toi_uu} />}<p className="caption">{view.cau_truc_toi_uu?.luu_y}
        {view.cau_truc_toi_uu?.moc_kd?.cach === "spread_quoc_gia" ? " Mã chưa có Kd thực tế nên Kd lấy Rf + spread quốc gia Damodaran + spread của hạng." : ""}
        {view.cau_truc_toi_uu?.ngay_bang ? ` Bảng xếp hạng Damodaran ${view.cau_truc_toi_uu.ngay_bang}.` : ""} Các chấm rỗng ở mép trên là mức nợ có WACC vượt khung.</p></div>}
    {spreadLine(view.roic_wacc) && <p data-testid="roic-wacc">{spreadLine(view.roic_wacc)}
      {view.roic_wacc?.cau && <>{" "}<span className={view.roic_wacc.huy_gia_tri ? "pill warn" : undefined}>{view.roic_wacc.cau}</span></>}
      {" "}<span className="caption">{view.roic_wacc?.luu_y}</span></p>}
    {dcfLine(view.dcf) && <div data-testid="dcf"><p>{dcfLine(view.dcf)}</p>
      {dcfGrid(view.dcf) && <div className="tablewrap"><table className="fv-table" aria-label="Độ nhạy DCF"><caption>Giá trị vốn chủ theo DCF ÷ vốn hóa hiện tại (lần)</caption>
        <thead><tr><th scope="col">WACC \ tăng trưởng</th>{dcfGrid(view.dcf)!.growths.map((g) => <th key={g} scope="col">{g}</th>)}</tr></thead>
        <tbody>{dcfGrid(view.dcf)!.rows.map((r) => <tr key={r.wacc}><th scope="row">{r.wacc}</th>{r.cells.map((c, i) => <td key={i}>{c}</td>)}</tr>)}</tbody>
      </table></div>}
      <p className="caption">{view.dcf?.luu_y}</p></div>}
    {fcfeLine(view.dcf_fcfe) && <div data-testid="dcf-fcfe"><p>{fcfeLine(view.dcf_fcfe)}</p>
      {fcfeGrid(view.dcf_fcfe) && <div className="tablewrap"><table className="fv-table" aria-label="Độ nhạy DCF theo FCFE"><caption>Giá trị vốn chủ theo FCFE ÷ vốn hóa hiện tại (lần)</caption>
        <thead><tr><th scope="col">Ke \ tăng trưởng</th>{fcfeGrid(view.dcf_fcfe)!.growths.map((g) => <th key={g} scope="col">{g}</th>)}</tr></thead>
        <tbody>{fcfeGrid(view.dcf_fcfe)!.rows.map((r) => <tr key={r.ke}><th scope="row">{r.ke}</th>{r.cells.map((c, i) => <td key={i}>{c}</td>)}</tr>)}</tbody>
      </table></div>}
      <p className="caption">{view.dcf_fcfe?.luu_y}</p></div>}</div>;
}
