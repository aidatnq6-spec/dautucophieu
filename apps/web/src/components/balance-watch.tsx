"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { LoanNotes, type LoanNotesView } from "./loan-notes";

type DebtRow = { quarter: string; debt: string | null; cash: string | null; net_debt: string | null; net_cash: boolean | null; debt_to_equity: string | null };
type Flag = { kind: "fast_borrowing" | null; quarter: string | null; debt: string | null; debt_2y_ago: string | null; ratio: string | null };
type SectorDebt = { members: number; growth_2y: string | null; compared: number; top: string | null;
  quarters: { quarter: string; count: number; debt: string | null; net_debt: string | null; net_count: number }[] };
type CashRow = { quarter: string; advances: string | null; inventory: string | null; cfo: string | null; npat_parent: string | null };
type Signal = { kind: "handover" | "collecting" | null; quarter: string | null; advances_yoy: string | null; profit_yoy: string | null };
type LiquidityRow = { quarter: string; cash: string | null; st_investments: string | null; cash_like: string | null; st_debt: string | null;
  cover: string | null; cash_share: string | null };
export type Carry = { quarter: string | null; kind: "carry" | "no_debt" | "unusual_income" | "low_interest" | null; missing: string[]; fin_income: string | null; interest: string | null;
  net: string | null; avg_cash_like: string | null; avg_debt: string | null; yield: string | null; cost: string | null; spread: string | null };
export type InterestStress = { quarter: string | null; kind: "ok" | "loss" | "no_debt" | "no_interest" | null; missing: string[]; ebit: string | null;
  interest: string | null; debt: string | null; cost: string | null; cover: string | null; fall_to_4: string | null; fall_to_1: string | null;
  rates: string[]; grid: { fall: string; cover: string[] }[] };
type ArRow = { quarter: string; customers: string | null; prepay: string | null; loans: string | null; other: string | null; provision: string | null; progress?: string | null;
  total: string | null; gross?: string | null; coverage?: string | null; total_share: string | null; other_share: string | null; dso: string | null;
  prepay_days: string | null };
export type Dso = { quarter: string | null; days: string | null; year_ago: string | null; change: string | null; sector_median: string | null; sector_count: number };
export type OtherVsSector = { quarter: string | null; share: string | null; sector_median: string | null; sector_count: number; high: boolean | null; with_loans: boolean };
export type RaiseEvent = { issue_date: string; quarter: string; capital_added: string; prepay_before: string | null; prepay_after: string | null;
  after_quarter: string; prepay_added: string | null; flag: boolean };
export type Provision = { quarter: string | null; amount: string | null; share: string | null; year_ago: string | null; kind: "jump" | "none" | null };
type Balance = { symbol: string; sector: string | null; debt: { rows: DebtRow[]; flag: Flag }; sector_debt: SectorDebt | null;
  property: { rows: CashRow[]; signal: Signal } | null; liquidity: LiquidityRow[]; carry: Carry;
  receivables: { rows: ArRow[]; dso: Dso; provision: Provision; prepay_days: Dso; other_vs_sector: OtherVsSector }; raise_prepay: { flag: boolean; events: RaiseEvent[] };
  revisions?: Revision[]; lending?: Lending; provision_flow?: ProvisionFlow; inventory?: Inventory;
  loan_notes?: LoanNotesView; inventory_pace?: InventoryPace; inventory_provision_flow?: InventoryFlow; gross_loss?: GrossLoss; cover_thinning?: CoverThinning;
  year_end_provision?: YearEndProvision; price_check?: PriceCheck | null; interest_stress?: InterestStress };
/** Q4 as first reported against the source's year: a gap, a match, or not comparable before the source updated the year (23/11/2026). */
export function compareCell(gap: boolean | null): string {
  return gap === null ? "chưa so được" : gap ? "lệch" : "khớp";
}
/** Why a year was not compared, each reason as it is (review 23/11/2026 (4)). */
export function compareWhy(why: string | null | undefined): string | undefined {
  return { no_q4: "Không có số dư quý 4 tự lập: chưa so được", no_dates: "Chưa biết ngày cập nhật của nguồn: chưa so được",
    not_updated: "Số năm chưa được cập nhật sau quý 4: chưa so được" }[why ?? ""];
}
export type PriceCheck = { quarter: string | null; indicator: string; label: string; source?: string | null; price: string | null; price_year_ago: string | null;
  price_date: string | null; price_year_ago_date: string | null; change: string | null; coverage: string | null; coverage_year_ago: string | null;
  flag: boolean | null; why_not: string | null };
type YearRow = { year: string; change: string | null; q4_change: string | null; q4_share: string | null; q4_balance: string | null;
  year_balance: string | null; updated_on?: string | null; gap: boolean | null; why_not?: string | null; spike?: boolean };
export type YearEndProvision = { rows: YearRow[]; year: string | null; flag: boolean | null };
export type CoverThinning = { quarter: string | null; days: number | null; days_year_ago: number | null; coverage: string | null;
  coverage_year_ago: string | null; share: string | null; flag: boolean | null };
export type GrossLoss = { quarter: string | null; gross_profit: string | null; coverage: string | null; coverage_prev: string | null; share: string | null;
  flag: boolean | null };
type InvFlowRow = { quarter: string; balance: string | null; change: string | null; pbt: string | null; share: string | null; kind: "release" | "charge" | null };
export type InventoryFlow = { rows: InvFlowRow[]; quarter: string | null; kind: "release" | "charge" | null };
export type InventoryPace = Dso & { inventory_growth: string | null; cogs_growth: string | null; share?: string | null; flag: boolean | null };
type InvRow = { quarter: string; gross: string | null; provision: string | null; net: string | null; coverage: string | null; share: string | null;
  spike?: boolean };
export type Inventory = { rows: InvRow[] };
type FlowRow = { quarter: string; balance: string | null; change: string | null; pbt: string | null; share: string | null; release: boolean };
export type ProvisionFlow = { rows: FlowRow[]; flag: boolean; quarter: string | null };
export type Lending = { quarter: string | null; share: string | null; year_ago: string | null; flag: "high" | "rising" | null; partial: boolean };
export type Revision = { kind: "years" | "quarters"; period: string; line: string; label: string; old: string; new: string; seen_on: string };

const SHOWN = 8;  // quarters in each table
const q = (p: string) => `Q${p.slice(-1)}/${p.slice(0, 4)}`;
const ty = (v: string | null) => (v === null ? "—" : `${Math.round(Number(v) / 1e9).toLocaleString("vi-VN")} tỷ`);
const pct = (v: string) => `${Math.round(Math.abs(Number(v)) * 100).toLocaleString("vi-VN")}%`;
const move = (v: string) => `${Number(v) >= 0 ? "tăng" : "giảm"} ${pct(v)}`;

/** The warning line when borrowing at least doubled in two years; null otherwise. */
export function borrowingText(f: Flag): string | null {
  if (f.kind !== "fast_borrowing" || !f.quarter || f.debt === null) return null;
  const grew = f.ratio !== null
    ? `gấp ${Number(f.ratio).toLocaleString("vi-VN", { maximumFractionDigits: 2 })} lần hai năm trước (${ty(f.debt_2y_ago)})`
    : "trong khi hai năm trước không vay";
  return `Nợ vay ${q(f.quarter)} là ${ty(f.debt)}, ${grew}. Vay tăng nhanh làm tăng chi phí lãi và rủi ro khi lãi suất lên: đọc thuyết minh xem vay cho dự án nào.`;
}

/** What the customer advances say about the latest quarter. */
export function advancesText(s: Signal): string {
  if (!s.quarter || s.advances_yoy === null) return "Chưa đủ số để so tiền khách trả trước với cùng kỳ năm trước.";
  if (s.kind === "handover") {
    return `${q(s.quarter)}: lợi nhuận ${s.profit_yoy !== null ? `tăng ${pct(s.profit_yoy)} so cùng kỳ` : "chuyển từ lỗ sang lãi"} trong khi tiền khách trả trước giảm ${pct(s.advances_yoy)}. `
      + "Lợi nhuận đang đến từ bàn giao những căn khách đã trả tiền trước đó, không phải từ tiền mới thu vào; xem dự án nào còn mở bán để thu tiền tiếp.";
  }
  if (s.kind === "collecting") {
    return `${q(s.quarter)}: tiền khách trả trước tăng ${pct(s.advances_yoy)} so cùng kỳ. Doanh nghiệp đã thu tiền mở bán; lợi nhuận chỉ được ghi nhận khi bàn giao, `
      + "thường sau một đến hai năm (quan sát chung của ngành, không phải dự báo cho mã này).";
  }
  return `${q(s.quarter)}: tiền khách trả trước ${move(s.advances_yoy)} so cùng kỳ: chưa rõ chiều nào. Ngưỡng của phần mềm: giảm từ 10% kèm lợi nhuận tăng từ 50% `
    + "là đang bàn giao; tăng từ 20% là đang thu tiền chờ bàn giao.";
}

const rate = (v: string) => `${(Number(v) * 100).toLocaleString("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`;

/** Chênh lệch lãi vay – lãi gửi over the last four quarters, in words. */
export function carryText(c: Carry): string {
  if (!c.quarter) return "Báo cáo đã lưu chưa có doanh thu tài chính, nên chưa tính được.";
  if (c.missing.length) return `Chưa đủ bốn quý liên tiếp đến ${q(c.quarter)} để tính: thiếu số của ${c.missing.map(q).join(", ")}.`;
  const earned = `doanh thu tài chính ${ty(c.fin_income)} trên tiền và đầu tư ngắn hạn bình quân ${ty(c.avg_cash_like)}`
    + (c.yield !== null ? ` (khoảng ${rate(c.yield)}/năm)` : "");
  if (c.kind === "no_debt") return `Bốn quý đến ${q(c.quarter)}: không vay; ${earned}.`;
  const paid = `lãi vay ${ty(c.interest)} trên nợ vay bình quân ${ty(c.avg_debt)}${c.cost !== null ? ` (khoảng ${rate(c.cost)}/năm)` : ""}`;
  const gap = c.spread === null ? "" : ` Chênh lệch ${Number(c.spread) >= 0 ? "+" : "−"}${rate(String(Math.abs(Number(c.spread)))).replace("%", "")} điểm %.`;
  const verdict = c.kind === "carry"
    ? " Doanh nghiệp vừa vay vừa giữ nhiều tiền và thu từ tiền nhiều hơn trả lãi vay: kiểu \"vay rẻ, gửi đắt\"."
    : c.kind === "unusual_income"
      ? " Mức trên 10%/năm cao hơn mọi lãi tiền gửi: doanh thu tài chính còn gồm lãi tỷ giá, lãi bán hoặc lãi từ khoản đầu tư, cho vay; đọc thuyết minh, không coi là lãi gửi."
      : c.kind === "low_interest"
        ? " Chi phí vay dưới 2%/năm thấp hơn mọi lãi vay ngân hàng: lãi vay có thể đã được vốn hóa vào dự án hoặc tài sản dở dang (thường gặp ở bất động sản); đọc thuyết minh."
        : c.spread !== null && Number(c.spread) < 0 ? " Thu từ tiền thấp hơn chi phí vay." : "";
  return `Bốn quý đến ${q(c.quarter)}: ${earned}; ${paid}.${gap}${verdict}`;
}

const times = (v: string) => `${Number(v).toLocaleString("vi-VN", { maximumFractionDigits: 1 })} lần`;
/** Sức chịu đựng trả lãi (25/12/2026): how far EBIT can fall before it covers interest four times and once, or why that cannot be read. */
export function stressText(s: InterestStress): string {
  if (!s.quarter) return "Chưa có báo cáo quý để tính.";
  if (s.missing.length) return `Chưa đủ số bốn quý đến ${q(s.quarter)} để tính: thiếu LNTT, lãi vay hoặc nợ vay của ${s.missing.map(q).join(", ")}.`;
  if (s.kind === "no_debt") return `Bốn quý đến ${q(s.quarter)}: không có nợ vay và lãi vay.`;
  if (s.kind === "no_interest") return `${q(s.quarter)} có nợ vay ${ty(s.debt)} nhưng bốn quý không ghi chi phí lãi vay (có thể đã vốn hóa): không tính được.`;
  if (s.kind === "loss") return `Bốn quý đến ${q(s.quarter)}: EBIT ${ty(s.ebit)} không dương, không có lợi nhuận để trả lãi vay ${ty(s.interest)}.`;
  const four = s.fall_to_4 === null ? "Đã không quá mốc 4 lần" : `EBIT giảm ${rate(s.fall_to_4)} thì còn 4 lần`;
  const one = s.fall_to_1 === null ? "EBIT không đủ trả lãi hoặc chỉ vừa đủ" : `giảm ${rate(s.fall_to_1)} thì chỉ vừa đủ trả lãi`;
  const low = s.cost !== null && Number(s.cost) < 0.02
    ? " Lãi vay dưới 2% nợ vay: một phần lãi có thể đã được vốn hóa vào tài sản dở dang, nên số lần này cao hơn thực tế." : "";
  return `Bốn quý đến ${q(s.quarter)}: EBIT ${ty(s.ebit)} bằng ${times(s.cover!)} lãi vay ${ty(s.interest)}. ${four}; ${one}.${low}`;
}

/** Số ngày thu tiền of the latest quarter, against a year before and the sector. */
export function dsoText(d: Dso): string {
  if (!d.quarter || d.days === null) return "Chưa đủ phải thu khách hàng và doanh thu bốn quý để tính số ngày thu tiền.";
  const ago = d.change !== null
    ? Number(d.change) === 0 ? ", bằng cùng kỳ năm trước" : `, ${Number(d.change) > 0 ? "chậm hơn" : "nhanh hơn"} ${Math.abs(Number(d.change))} ngày so với cùng kỳ năm trước (${d.year_ago} ngày)`
    : "";
  const peers = d.sector_median !== null ? `; trung vị ngành ${d.sector_median} ngày (${d.sector_count} mã theo dõi khác)` : "";
  return `Số ngày thu tiền ${q(d.quarter)}: ${d.days} ngày${ago}${peers}.`;
}

/** Số ngày ứng trước nhà cung cấp of the latest quarter, against a year before and the sector. */
export function prepayDaysText(d: Dso): string {
  if (!d.quarter || d.days === null) return "Chưa đủ trả trước người bán và giá vốn bốn quý để tính số ngày ứng trước.";
  const ago = d.change !== null
    ? Number(d.change) === 0 ? ", bằng cùng kỳ năm trước" : `, ${Number(d.change) > 0 ? "dài hơn" : "ngắn hơn"} ${Math.abs(Number(d.change))} ngày so với cùng kỳ năm trước (${d.year_ago} ngày)`
    : "";
  const peers = d.sector_median !== null ? `; trung vị ngành ${d.sector_median} ngày (${d.sector_count} mã theo dõi khác)` : "";
  return `Số ngày ứng trước nhà cung cấp ${q(d.quarter)}: ${d.days} ngày${ago}${peers}.`;
}

/** Whether any quarter has receivables on a construction contract's own progress estimate (13/12/2026): most companies have none. */
export function hasProgress(rows: { progress?: string | null }[]): boolean {
  return rows.some((r) => r.progress != null && Number(r.progress) !== 0);
}

/** Other receivables and loans against total assets, set against the sector's median. */
export function otherSectorText(o: OtherVsSector): string {
  if (!o.quarter || o.share === null) return "Chưa đủ phải thu khác và tổng tài sản để so với ngành.";
  const own = o.with_loans ? `Phải thu khác và cho vay ${q(o.quarter)} bằng ${rate(o.share)} tổng tài sản`
    : `Phải thu khác ${q(o.quarter)} bằng ${rate(o.share)} tổng tài sản (chưa kể cho vay: từ 2026 nguồn không tách riêng)`;
  if (o.sector_median === null) return `${own}; chưa có mã cùng ngành nào trong danh sách theo dõi để so.`;
  const verdict = o.high ? " Cao hơn hẳn các mã cùng ngành: không phải đặc thù ngành, nên đọc thuyết minh xem phải thu của ai." : "";
  return `${own}; trung vị ngành ${rate(o.sector_median)} (${o.sector_count} mã theo dõi khác).${verdict}`;
}

/** One money-raising issue and what prepayments to suppliers did around it. */
export function raiseText(e: RaiseEvent): string {
  const day = e.issue_date.split("-").reverse().join("/");
  if (e.prepay_added === null) return `Đợt huy động vốn ngày ${day} (vốn điều lệ thêm ${ty(e.capital_added)}, ${q(e.quarter)}): thiếu số trả trước người bán để so.`;
  const moved = `trả trước người bán từ ${ty(e.prepay_before)} (trước đợt) lên ${ty(e.prepay_after)} (${q(e.after_quarter)})`;
  return e.flag
    ? `Đợt huy động vốn ngày ${day} thêm ${ty(e.capital_added)} vốn điều lệ (${q(e.quarter)}); ngay sau đó ${moved}, tăng ${ty(e.prepay_added)}, từ một nửa số vốn vừa góp. `
      + "Tiền vừa huy động có thể đã chuyển ra ngoài dưới danh nghĩa ứng trước: đọc thuyết minh xem trả trước cho ai, có phải bên liên quan không, và đã nhận hàng chưa."
    : `Đợt huy động vốn ngày ${day} thêm ${ty(e.capital_added)} vốn điều lệ (${q(e.quarter)}); ${moved}, thấp hơn một nửa số vốn vừa góp.`;
}

/** The bad-debt provision of the latest quarter, in words. */
/** Cho vay và phải thu khác so với vốn chủ (22/11/2026): the latest quarter against a year before, and why it is flagged. */
export function lendingText(l: Lending): string {
  if (!l.quarter || l.share === null) return "Chưa tính được cho vay và phải thu khác so với vốn chủ (thiếu dòng phải thu hoặc vốn chủ không dương).";
  const ago = l.year_ago !== null ? `; cùng kỳ năm trước ${rate(l.year_ago)}` : "";
  const why = l.flag === "high" ? " Từ 30% vốn chủ: xem ai đang vay, có phải bên liên quan không (Sổ phải thu bên liên quan)."
    : l.flag === "rising" ? " Tăng từ 10 điểm trong một năm: xem khoản cho vay mới là của ai." : "";
  if (l.partial) {
    return `${q(l.quarter)}: riêng phải thu khác bằng ${rate(l.share)} vốn chủ${ago}${ago && l.quarter < "2027" ? " gồm cả cho vay" : ""}.${why} Từ 2026 nguồn không tách riêng khoản cho vay `
      + `(Thông tư 99, nằm trong đầu tư giữ đến ngày đáo hạn) nên ${l.flag ? "mức thật có thể còn cao hơn" : "chưa đánh giá được cho vay có lớn hay không"}.`;
  }
  return `${q(l.quarter)}: cho vay và phải thu khác bằng ${rate(l.share)} vốn chủ${ago}.${why}`;
}

/** Dự phòng đi vào lợi nhuận (22/11/2026): the latest quarter's change of the provision balance against its profit before tax. */
export function provisionFlowText(f: ProvisionFlow): string {
  const r = f.rows[f.rows.length - 1];
  if (!r || r.change === null) return "Chưa tính được thay đổi dự phòng phải thu trong quý (thiếu số dư dự phòng của quý này hoặc quý trước).";
  const up = Number(r.change) >= 0;
  const share = r.share !== null ? `, bằng ${rate(r.share)} LNTT của quý` : r.pbt !== null ? " (LNTT của quý không dương: không tính tỷ lệ)" : "";
  const main = `${q(r.quarter)}: dự phòng phải thu ${up ? "tăng" : "giảm"} ${ty(String(Math.abs(Number(r.change))))}${share}.`;
  return up ? main : `${main} Số dư giảm có thể do hoàn nhập (làm tăng lợi nhuận) hoặc do xóa nợ (không ảnh hưởng lợi nhuận); nguồn công khai không tách được, cần xem thuyết minh.`;
}

/** Mức bao phủ dự phòng over the 12 quarters (22/11/2026): the latest against a year before and the first of the 12. */
export function coverageText(rows: ArRow[]): string {
  const known = rows.filter((r) => r.coverage != null);
  const last = known[known.length - 1];
  if (!last) return "Chưa tính được mức bao phủ dự phòng (thiếu dòng dự phòng hoặc phải thu).";
  const back = (n: number) => { const [y, k] = last.quarter.split("-Q").map(Number); const i = y * 4 + k - 1 - n; return `${Math.floor(i / 4)}-Q${(i % 4) + 1}`; };
  const ago = known.find((r) => r.quarter === back(4));
  const first = known[0] !== last ? known[0] : undefined;
  const parts = [ago ? `cùng kỳ năm trước ${rate(ago.coverage!)}` : null, first && first !== ago ? `${q(first.quarter)} ${rate(first.coverage!)}` : null].filter(Boolean);
  return `${q(last.quarter)}: dự phòng bằng ${rate(last.coverage!)} phải thu trước dự phòng (${ty(last.gross ?? null)}), giá trị thuần ${ty(last.total)}`
    + (parts.length ? `; ${parts.join("; ")}.` : ".");
}

/** Dự phòng giảm giá tồn kho đi vào lợi nhuận (22/11/2026): the latest quarter's change against its profit before tax. */
export function inventoryFlowText(f: InventoryFlow): string {
  const r = f.rows[f.rows.length - 1];
  if (!r || r.change === null) return "Chưa tính được thay đổi dự phòng giảm giá tồn kho trong quý (thiếu số dư của quý này hoặc quý trước).";
  const up = Number(r.change) >= 0;
  const share = r.share !== null ? `, bằng ${rate(r.share)} LNTT của quý` : r.pbt !== null ? " (LNTT của quý không dương: không tính tỷ lệ)" : "";
  const main = `${q(r.quarter)}: dự phòng giảm giá tồn kho ${up ? "tăng" : "giảm"} ${ty(String(Math.abs(Number(r.change))))}${share}.`;
  if (up) return r.kind === "charge" ? `${main} Trích thêm lớn: hàng đang mất giá, xem thuyết minh loại hàng nào.` : main;
  return `${main} Số dư giảm có thể do hoàn nhập (làm tăng lợi nhuận) hoặc do hàng đã bán, đã hủy; nguồn công khai không tách được, cần xem thuyết minh.`;
}

/** Tồn kho tăng nhanh hơn sức bán (22/11/2026): the days inventory lasts, against a year before and the sector, and the growth of
 * inventory against four quarters' cost of sales. */
export function inventoryPaceText(p: InventoryPace): string {
  if (!p.quarter || p.days === null) return "Chưa tính được số ngày tồn kho (thiếu tồn kho hoặc giá vốn bốn quý).";
  const ago = p.year_ago !== null ? `; cùng kỳ năm trước ${p.year_ago} ngày` : "";
  const sector = p.sector_median !== null ? `; trung vị ngành ${p.sector_median} ngày (${p.sector_count} mã)` : "";
  const growth = p.inventory_growth !== null && p.cogs_growth !== null
    ? ` Tồn kho tăng ${rate(p.inventory_growth)} so cùng kỳ, giá vốn bốn quý tăng ${rate(p.cogs_growth)}.` : "";
  const small = !p.flag && p.share != null && Number(p.share) < 0.1 ? ` Tồn kho chỉ ${rate(p.share)} tổng tài sản: không ghi cờ.` : "";
  const why = p.flag ? " Hàng nhập về nhanh hơn hàng bán ra: xem thuyết minh tồn kho (loại hàng nào tăng) và dự phòng giảm giá." : small;
  return `${q(p.quarter)}: tồn kho đủ ${p.days} ngày giá vốn${ago}${sector}.${growth}${why}`;
}

/** Bán dưới giá vốn nhưng dự phòng không tăng (23/11/2026): only a quarter with a gross loss says anything. */
export function grossLossText(g: GrossLoss): string | null {
  if (!g.quarter || g.gross_profit === null || Number(g.gross_profit) >= 0) return null;
  const cover = g.coverage !== null && g.coverage_prev !== null
    ? `, tỷ lệ trích lập dự phòng tồn kho ${rate(g.coverage)} (quý trước ${rate(g.coverage_prev)})` : "";
  const main = `${q(g.quarter)}: lỗ gộp ${ty(String(-Number(g.gross_profit)))} (bán dưới giá vốn)${cover}.`;
  if (g.flag) return `${main} Giá trị thuần có thể thu hồi đã thấp hơn giá ghi sổ mà dự phòng chưa tăng: xem thuyết minh hàng tồn kho.`;
  if (g.coverage !== null && g.coverage_prev !== null && Number(g.coverage) > Number(g.coverage_prev)) return `${main} Tỷ lệ trích lập dự phòng đã tăng theo.`;
  return main;
}

/** Giá đầu ra giảm nhưng dự phòng không đổi (23/11/2026): the goods price the value chain ties to the ticker, against a year before. */
export function priceCheckText(p: PriceCheck): string {
  if (!p.quarter || p.price === null || p.price_year_ago === null || p.change === null) return `${p.label}: ${p.why_not ?? "chưa có giá."}`;
  const n = (v: string) => Number(v).toLocaleString("vi-VN");
  const day = (d: string | null) => (d ? ` ngày ${d.slice(8, 10)}/${d.slice(5, 7)}/${d.slice(0, 4)}` : "");
  const moved = `${Number(p.change) < 0 ? "giảm" : "tăng"} ${rate(p.change.replace("-", ""))}`;
  const cover = p.coverage !== null && p.coverage_year_ago !== null
    ? `; tỷ lệ trích lập dự phòng tồn kho ${rate(p.coverage)} (cùng kỳ ${rate(p.coverage_year_ago)})` : "";
  // the dates and source of both prices (review 23/11/2026); not twice when the label names it (review 23/11/2026 (4))
  const source = p.source && !p.label.includes(p.source) ? `; nguồn ${p.source}` : "";
  const main = `${q(p.quarter)}: ${p.label} ${n(p.price)}${day(p.price_date)} (cùng kỳ ${n(p.price_year_ago)}${day(p.price_year_ago_date)}, ${moved}${source})${cover}.`;
  return p.flag ? `${main} Giá bán giảm mà dự phòng không tăng: giá trị thuần có thể thu hồi của hàng tồn có thể đã thấp hơn giá ghi sổ, xem thuyết minh.` : main;
}

/** Dự phòng chốt khi kiểm toán (23/11/2026): said only when Q4 as first reported differs from the audited year. */
export function auditGapText(y: YearEndProvision): string | null {
  const r = y.flag ? y.rows.find((row) => row.year === y.year) : undefined;
  if (!r || r.q4_balance === null || r.year_balance === null) return null;
  const diff = Number(r.year_balance) - Number(r.q4_balance);
  const on = r.updated_on ? ` cập nhật ngày ${r.updated_on.slice(8, 10)}/${r.updated_on.slice(5, 7)}/${r.updated_on.slice(0, 4)}` : "";
  // never "đã kiểm toán": VNDirect's year first carries the company's own Q4 and is updated later (23/11/2026)
  return `Năm ${r.year}: dự phòng giảm giá tồn kho cuối quý 4 tự lập ${ty(r.q4_balance)}; số năm VNDirect${on} là ${ty(r.year_balance)} `
    + `(${diff > 0 ? "thêm" : "bớt"} ${ty(String(Math.abs(diff)))}). Đối chiếu thuyết minh hàng tồn kho trên báo cáo năm đã kiểm toán.`
    + (r.spike ? " Số năm nhảy vọt so với các quý quanh đó: đối chiếu thuyết minh (có thể do hợp nhất kinh doanh, thoái vốn, hoặc lỗi dữ liệu nguồn)." : "");
}

/** Dự phòng mỏng dần trong khi hàng tồn lâu hơn (23/11/2026): said only when it is a sign. */
export function coverThinningText(c: CoverThinning): string | null {
  if (!c.flag || !c.quarter || c.coverage === null || c.coverage_year_ago === null) return null;
  return `${q(c.quarter)}: tồn kho đủ ${c.days} ngày giá vốn (cùng kỳ ${c.days_year_ago} ngày) trong khi tỷ lệ trích lập dự phòng còn ${rate(c.coverage)} `
    + `(cùng kỳ ${rate(c.coverage_year_ago)}). Hàng nằm kho lâu hơn mà phần dự phòng cho nó mỏng đi: xem thuyết minh hàng tồn kho theo tuổi hoặc theo loại.`;
}

/** Khối Tồn kho (22/11/2026): the latest quarter net, its share of total assets and the share provided for, against a year before. */
export function inventoryText(inv: Inventory): string {
  const last = inv.rows[inv.rows.length - 1];
  if (!last || last.net === null) return "Báo cáo đã lưu chưa có dòng hàng tồn kho.";
  const [y, k] = last.quarter.split("-Q").map(Number);
  const ago = inv.rows.find((r) => r.quarter === `${y - 1}-Q${k}`);
  const share = last.share !== null ? `, bằng ${rate(last.share)} tổng tài sản` : "";
  const cover = last.coverage !== null ? `; dự phòng giảm giá ${ty(last.provision)}, bằng ${rate(last.coverage)} giá gốc ${ty(last.gross)}` : "; chưa có giá gốc và dự phòng của quý này";
  const before = ago && ago.net !== null ? ` Cùng kỳ năm trước: ${ty(ago.net)}${ago.share !== null ? ` (${rate(ago.share)} tổng tài sản)` : ""}.` : "";
  return `${q(last.quarter)}: tồn kho thuần ${ty(last.net)}${share}${cover}.${before}`;
}

/** One figure the source changed for a closed period (Số đã công bố bị sửa, 22/11/2026): old → new and the day seen; no cause inferred. */
export function revisionText(r: Revision): string {
  const when = r.kind === "years" ? `Năm ${r.period}` : `Quý ${r.period.slice(-1)}/${r.period.slice(0, 4)}`;
  const seen = `${r.seen_on.slice(8, 10)}/${r.seen_on.slice(5, 7)}/${r.seen_on.slice(0, 4)}`;
  return `${when}, ${r.label}: ${ty(r.old)} → ${ty(r.new)} (thấy ${seen})`;
}

export function provisionText(p: Provision): string {
  if (!p.quarter || p.amount === null) return "Báo cáo đã lưu chưa có dòng dự phòng phải thu khó đòi.";
  if (p.kind === "none") return `${q(p.quarter)}: không trích dự phòng phải thu ngắn hạn khó đòi.`;
  const share = p.share !== null ? `, bằng ${rate(p.share)} phải thu ngắn hạn trước dự phòng` : "";
  const jump = p.kind === "jump" ? ` Tăng mạnh so với cùng kỳ năm trước (${ty(p.year_ago)}): doanh nghiệp vừa thừa nhận thêm khoản khó thu; đọc thuyết minh xem của khách hàng nào.` : "";
  return `${q(p.quarter)}: dự phòng phải thu ngắn hạn khó đòi ${ty(p.amount)}${share}.${jump}`;
}

/** One line on the sector's borrowing. */
export function sectorText(sector: string, s: SectorDebt): string | null {
  const last = s.quarters.at(-1);
  if (!last || last.debt === null) return null;
  const net = last.net_debt !== null ? `, nợ vay ròng ${ty(last.net_debt)}${last.net_count < last.count ? ` (${last.net_count} mã)` : ""}` : "";
  const two = s.growth_2y !== null
    ? ` So với hai năm trước: ${move(s.growth_2y)} trên ${s.compared} mã có đủ số${s.top ? `, tăng nhiều nhất là ${s.top}` : ""}.`
    : " Chưa đủ số để so với hai năm trước.";
  return `Ngành ${sector} (${s.members} mã theo dõi, ${last.count} mã có số ${q(last.quarter)}): tổng nợ vay ${ty(last.debt)}${net}.${two}`;
}

const stressRate = (r: string) => r === "0" ? "Lãi suất giữ nguyên" : `Lãi suất +${r} điểm %`;

export function BalanceWatch({ symbol }: { symbol: string }) {
  const [data, setData] = useState<Balance | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    api<Balance>(`stock/${encodeURIComponent(symbol)}/balance`).then(setData, (e) => {
      if (e instanceof ApiError && ["not_applicable", "symbol_not_watched"].includes(e.failure.code)) return;  // banks and insurers read their own figures
      setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải.");
    });
  }, [symbol]);
  if (message) return <section className="surface" aria-label="Nợ vay ròng"><h2>Nợ vay ròng</h2><p className="muted">{message}</p></section>;
  if (!data) return null;
  const rows = data.debt.rows.slice(-SHOWN).reverse();
  const latest = data.debt.rows.at(-1);
  const warn = borrowingText(data.debt.flag);
  const sector = data.sector && data.sector_debt ? sectorText(data.sector, data.sector_debt) : null;
  const progress = hasProgress(data.receivables.rows.slice(-SHOWN));  // Theo tiến độ HĐXD only for a contractor that has it (13/12/2026)
  return (
    <>
      <section className="surface" aria-label="Nợ vay ròng">
        <h2>Nợ vay ròng</h2>
        {warn && <p className="notice" data-testid="borrowing-flag">{warn}</p>}
        {latest?.net_cash && <p><span className="pill good">Tiền ròng</span> {q(latest.quarter)}: tiền và đầu tư ngắn hạn nhiều hơn nợ vay {ty(String(-Number(latest.net_debt)))}.</p>}
        <table className="fv-table" aria-label={`Nợ vay ròng ${symbol}`}>
          <thead><tr><th>Quý</th><th className="num">Nợ vay</th><th className="num">Tiền và đầu tư ngắn hạn</th><th className="num">Nợ vay ròng</th><th className="num">Nợ vay / vốn chủ</th></tr></thead>
          <tbody>{rows.map((r) => (
            <tr key={r.quarter}>
              <td data-label="Quý">{q(r.quarter)}</td>
              <td className="num" data-label="Nợ vay">{ty(r.debt)}</td>
              <td className="num" data-label="Tiền và đầu tư ngắn hạn">{ty(r.cash)}</td>
              <td className={`num${r.net_cash ? " positive" : ""}`} data-label="Nợ vay ròng">{ty(r.net_debt)}</td>
              <td className="num" data-label="Nợ vay / vốn chủ">{r.debt_to_equity === null ? "—" : `${Number(r.debt_to_equity).toLocaleString("vi-VN", { maximumFractionDigits: 2 })} lần`}</td>
            </tr>))}
          </tbody>
        </table>
        {sector && <p data-testid="sector-debt">{sector}</p>}
        <p className="caption">Nợ vay = vay ngắn hạn + vay dài hạn; nợ vay ròng = nợ vay − tiền − đầu tư ngắn hạn, âm là tiền ròng. Từ 2026 đầu tư ngắn hạn có thể gồm cả khoản cho vay (Thông tư 99) nên nợ
          vay ròng có thể thấp hơn trước chỉ do chuyển dòng. Cảnh báo khi nợ vay gấp từ 2 lần
          tám quý trước và bằng từ 5% tổng tài sản. Báo cáo công khai (VNDirect); ô thiếu số để trống. Không phải khuyến nghị.</p>
      </section>
      {data.interest_stress && <section className="surface" aria-label="Sức chịu đựng trả lãi">
        <h2>Sức chịu đựng trả lãi</h2>
        <p data-testid="interest-stress">{stressText(data.interest_stress)}</p>
        {data.interest_stress.grid.length > 0 && <table className="fv-table" aria-label={`Sức chịu đựng trả lãi ${symbol}`}>
          <thead><tr><th>Nếu EBIT</th>{data.interest_stress.rates.map((r) => <th key={r} className="num">{stressRate(r)}</th>)}</tr></thead>
          <tbody>{data.interest_stress.grid.map((g) => (
            <tr key={g.fall}>
              <td data-label="Nếu EBIT">{g.fall === "0" ? "giữ nguyên" : `giảm ${g.fall}%`}</td>
              {g.cover.map((c, i) => { const r = data.interest_stress!.rates[i]; return (
                <td key={r} className={`num${Number(c) < 4 ? " negative" : ""}`} data-label={stressRate(r)}>{times(c)}</td>); })}
            </tr>))}
          </tbody>
        </table>}
        <p className="caption">Phép thử giả định, không phải dự báo: số lần EBIT (lợi nhuận trước thuế + lãi vay, bốn quý) trả được lãi vay khi EBIT giảm và khi lãi
          suất tăng cả năm trên toàn bộ nợ vay cuối quý ({ty(data.interest_stress.debt)}); khoản vay lãi suất cố định chưa bị ảnh hưởng ngay. Đỏ là dưới 4 lần. EBIT gồm
          cả doanh thu tài chính và thu nhập khác. Báo cáo công khai (VNDirect). Không phải khuyến nghị.</p>
      </section>}
      <section className="surface" aria-label="Tiền và chênh lệch lãi suất">
        <h2>Tiền và chênh lệch lãi suất</h2>
        <p data-testid="carry">{data.carry.kind === "carry" && <><span className="pill good">Vay rẻ, gửi đắt</span> </>}{carryText(data.carry)}</p>
        <table className="fv-table" aria-label={`Thang thanh khoản ${symbol}`}>
          <thead><tr><th>Quý</th><th className="num">Tiền và tương đương tiền</th><th className="num">Đầu tư tài chính ngắn hạn</th>
            <th className="num">Vay ngắn hạn</th><th className="num">Tiền + đầu tư NH / vay NH</th><th className="num">Trên tổng tài sản</th></tr></thead>
          <tbody>{data.liquidity.slice(-SHOWN).reverse().map((r) => (
            <tr key={r.quarter}>
              <td data-label="Quý">{q(r.quarter)}</td>
              <td className="num" data-label="Tiền và tương đương tiền">{ty(r.cash)}</td>
              <td className="num" data-label="Đầu tư tài chính ngắn hạn">{ty(r.st_investments)}</td>
              <td className="num" data-label="Vay ngắn hạn">{ty(r.st_debt)}</td>
              <td className={`num${r.cover !== null && Number(r.cover) < 1 ? " negative" : ""}`} data-label="Tiền + đầu tư NH / vay NH">
                {r.cover === null ? "—" : `${Number(r.cover).toLocaleString("vi-VN", { maximumFractionDigits: 2 })} lần`}</td>
              <td className="num" data-label="Trên tổng tài sản">{r.cash_share === null ? "—" : rate(r.cash_share)}</td>
            </tr>))}
          </tbody>
        </table>
        <p className="caption">Tiền và tương đương tiền gồm cả tiền gửi kỳ hạn đến 3 tháng; đầu tư tài chính ngắn hạn chủ yếu là tiền gửi 3–12 tháng (có thể có cả
          chứng khoán kinh doanh; từ 2026 có thể gồm cả khoản cho vay, Thông tư 99, không chắc rút được như tiền gửi). Dưới 1 lần: tiền và đầu tư ngắn hạn chưa đủ trả vay ngắn hạn. Lợi suất trên tiền là ước tính thô: doanh thu tài chính còn gồm lãi
          tỷ giá, cổ tức và lãi bán khoản đầu tư; bình quân trên năm thời điểm cuối quý. “Vay rẻ, gửi đắt” khi nợ vay và tiền đều từ 5% tổng tài sản và chênh lệch
          dương, lợi suất trên tiền không quá 10%/năm và chi phí vay từ 2%/năm. Báo cáo công khai (VNDirect). Không phải khuyến nghị.</p>
      </section>
      <section className="surface" aria-label="Phải thu">
        <h2>Phải thu</h2>
        <p data-testid="dso">{dsoText(data.receivables.dso)}</p>
        <p data-testid="other-sector">{data.receivables.other_vs_sector.high && <><span className="pill warn">Cao hơn hẳn ngành</span> </>}
          {otherSectorText(data.receivables.other_vs_sector)}</p>
        <p data-testid="prepay-days">{prepayDaysText(data.receivables.prepay_days)}</p>
        {data.raise_prepay.events.map((e) => <p key={e.issue_date} data-testid="raise-prepay" className={e.flag ? "notice" : undefined}>
          {e.flag && <><span className="pill warn">Trả trước tăng sau huy động vốn</span> </>}{raiseText(e)}</p>)}
        {data.lending && <p data-testid="lending">{data.lending.flag && <><span className="pill warn">Cho vay lớn so với vốn chủ</span> </>}{lendingText(data.lending)}</p>}
        {data.loan_notes && <LoanNotes symbol={symbol} view={data.loan_notes} />}
        {data.provision_flow && <p data-testid="provision-flow">{data.provision_flow.flag && <><span className="pill warn">Giảm dự phòng lớn so với lợi nhuận</span> </>}{provisionFlowText(data.provision_flow)}</p>}
        <p data-testid="provision">{data.receivables.provision.kind === "jump" && <><span className="pill warn">Dự phòng tăng mạnh</span> </>}
          {provisionText(data.receivables.provision)}</p>
        <p data-testid="coverage">{coverageText(data.receivables.rows)}</p>
        <div className="tablewrap"><table className="fv-table" aria-label={`Phải thu ${symbol}`}>
          <thead><tr><th>Quý</th><th className="num">Khách hàng</th>{progress && <th className="num">Theo tiến độ HĐXD</th>}<th className="num">Trả trước người bán</th><th className="num">Cho vay</th>
            <th className="num">Phải thu khác</th><th className="num">Dự phòng</th><th className="num">Trước dự phòng</th><th className="num">Bao phủ</th><th className="num">Giá trị thuần</th><th className="num">Trên tổng tài sản</th>
            <th className="num">Số ngày thu tiền</th><th className="num">Số ngày ứng trước</th></tr></thead>
          <tbody>{data.receivables.rows.slice(-SHOWN).reverse().map((r) => (
            <tr key={r.quarter}>
              <td data-label="Quý">{q(r.quarter)}</td>
              <td className="num" data-label="Khách hàng">{ty(r.customers)}</td>
              {progress && <td className="num" data-label="Theo tiến độ HĐXD">{ty(r.progress ?? null)}</td>}
              <td className="num" data-label="Trả trước người bán">{ty(r.prepay)}</td>
              <td className="num" data-label="Cho vay">{ty(r.loans)}</td>
              <td className="num" data-label="Phải thu khác">{ty(r.other)}{r.other_share !== null && <span className="caption"> ({rate(r.other_share)} TS)</span>}</td>
              <td className="num" data-label="Dự phòng">{ty(r.provision)}</td>
              <td className="num" data-label="Trước dự phòng">{ty(r.gross ?? null)}</td>
              <td className="num" data-label="Bao phủ">{r.coverage == null ? "—" : rate(r.coverage)}</td>
              <td className="num" data-label="Giá trị thuần">{ty(r.total)}</td>
              <td className="num" data-label="Trên tổng tài sản">{r.total_share === null ? "—" : rate(r.total_share)}</td>
              <td className="num" data-label="Số ngày thu tiền">{r.dso === null ? "—" : `${r.dso} ngày`}</td>
              <td className="num" data-label="Số ngày ứng trước">{r.prepay_days === null ? "—" : `${r.prepay_days} ngày`}</td>
            </tr>))}
          </tbody>
        </table></div>
        <p className="caption">Mỗi cột cộng phần ngắn hạn và dài hạn (trả trước người bán: ngắn hạn); dự phòng mang dấu âm, đã trừ trong tổng. Số ngày thu tiền = phải
          thu khách hàng ngắn hạn cuối quý ÷ doanh thu bốn quý gần nhất × 365; trung vị ngành trên các mã theo dõi cùng ngành. Dự phòng được ghi là tăng mạnh khi
          tăng từ 50% so với cùng kỳ và bằng từ 1% phải thu ngắn hạn. Số ngày ứng trước = trả trước người bán cuối quý ÷ giá vốn bốn quý × 365: khoản này
          được thu hồi bằng hàng hóa, dịch vụ chứ không bằng tiền. Đợt huy động vốn (không tính cổ phiếu thưởng) được ghi nhận khi trả trước tăng từ một
          nửa số vốn điều lệ vừa thêm, trong quý ghi nhận vốn và quý kế tiếp. Phải thu từ bên liên quan và tên từng khách hàng chỉ có trong thuyết minh, không có ở đây.
          Từ năm 2026, Thông tư 99 bỏ chỉ tiêu phải thu về cho vay: khoản cho vay nằm trong đầu tư nắm giữ đến ngày đáo hạn, nguồn không tách riêng nên cột
          Cho vay để trống; số công ty ghi trong thuyết minh ở phần Cho vay theo thuyết minh. Phải thu giảm từ quý 1/2026 có thể chỉ do chuyển dòng, chưa chắc đã thu được tiền. Báo cáo công khai (VNDirect); ô thiếu số để trống. Không phải khuyến nghị.</p>
      </section>
      <section className="surface" aria-label="Số đã công bố bị sửa">
        <h2>Số đã công bố bị sửa</h2>
        {data.revisions && data.revisions.length > 0
          ? <ul className="ye-list">{data.revisions.map((r) => <li key={`${r.kind}${r.period}${r.line}${r.new}`}>{revisionText(r)}</li>)}</ul>
          : <p className="muted">Chưa thấy lần sửa nào.</p>}
        <p className="caption">Từ 22/11/2026, mỗi lần đồng bộ hằng tuần đọc lại hai năm báo cáo gần nhất; số của một kỳ đã đóng (LNST công ty mẹ, LNTT, vốn chủ,
          dự phòng phải thu) đổi quá cả 1% và 1 tỷ thì được ghi lại. Có thể do điều chỉnh hồi tố hoặc nguồn sửa lỗi nhập; xem thuyết minh và báo cáo kiểm
          toán. Lần sửa trước ngày đó hoặc cũ hơn hai năm không dựng lại được.</p>
      </section>
      {data.inventory && <section className="surface" aria-label="Tồn kho">
        <h2>Tồn kho</h2>
        <p data-testid="inventory">{inventoryText(data.inventory)}</p>
        {data.inventory_provision_flow && <p data-testid="inventory-flow">{data.inventory_provision_flow.kind && <><span className="pill warn">
          {data.inventory_provision_flow.kind === "release" ? "Hoàn nhập dự phòng tồn kho lớn" : "Trích thêm dự phòng tồn kho lớn"}</span> </>}
          {inventoryFlowText(data.inventory_provision_flow)}</p>}
        {data.inventory_pace && <p data-testid="inventory-pace">{data.inventory_pace.flag && <><span className="pill warn">Tồn kho tăng nhanh hơn giá vốn</span> </>}
          {inventoryPaceText(data.inventory_pace)}</p>}
        {data.gross_loss && grossLossText(data.gross_loss) && <p data-testid="gross-loss">{data.gross_loss.flag && <><span className="pill warn">
          Bán dưới giá vốn, dự phòng không tăng</span> </>}{grossLossText(data.gross_loss)}</p>}
        {data.cover_thinning && coverThinningText(data.cover_thinning) && <p data-testid="cover-thinning"><span className="pill warn">
          Dự phòng mỏng dần, hàng tồn lâu hơn</span> {coverThinningText(data.cover_thinning)}</p>}
        {data.price_check && <p data-testid="price-check">{data.price_check.flag && <><span className="pill warn">Giá bán giảm, dự phòng không tăng</span> </>}
          {priceCheckText(data.price_check)}</p>}
        <div className="tablewrap"><table className="fv-table" aria-label={`Tồn kho ${symbol}`}>
          <thead><tr><th>Quý</th><th className="num">Giá gốc</th><th className="num">Dự phòng giảm giá</th><th className="num">Bao phủ</th>
            <th className="num">Giá trị thuần</th><th className="num">Trên tổng tài sản</th></tr></thead>
          <tbody>{data.inventory.rows.slice(-SHOWN).reverse().map((r) => (
            <tr key={r.quarter}>
              <td data-label="Quý">{q(r.quarter)}</td>
              <td className="num" data-label="Giá gốc">{ty(r.gross)}</td>
              <td className="num" data-label="Dự phòng giảm giá">{ty(r.provision)}{r.spike && <span title="Nhảy vọt so với quý trước và quý sau: đối chiếu thuyết minh (có thể do hợp nhất kinh doanh, thoái vốn, hoặc lỗi dữ liệu nguồn)"> (?)</span>}</td>
              <td className="num" data-label="Bao phủ">{r.coverage === null ? "—" : rate(r.coverage)}</td>
              <td className="num" data-label="Giá trị thuần">{ty(r.net)}</td>
              <td className="num" data-label="Trên tổng tài sản">{r.share === null ? "—" : rate(r.share)}</td>
            </tr>))}</tbody>
        </table></div>
        {data.year_end_provision && auditGapText(data.year_end_provision) && <p data-testid="audit-gap"><span className="pill warn">
          Dự phòng tồn kho quý 4 khác số năm cập nhật sau</span> {auditGapText(data.year_end_provision)}</p>}
        {data.year_end_provision && data.year_end_provision.rows.length > 0 && <div className="tablewrap">
          <table className="fv-table" aria-label={`Dự phòng tồn kho theo năm ${symbol}`}>
            <thead><tr><th>Năm</th><th className="num">Dự phòng tăng cả năm</th><th className="num">Trong đó quý 4</th><th className="num">Phần quý 4</th>
              <th className="num">Quý 4 tự lập</th><th className="num">Số năm</th><th>Số năm cập nhật</th><th>Quý 4 so với số năm</th></tr></thead>
            <tbody>{[...data.year_end_provision.rows].reverse().map((r) => (
              <tr key={r.year}>
                <td data-label="Năm">{r.year}</td>
                <td className="num" data-label="Dự phòng tăng cả năm">{ty(r.change)}</td>
                <td className="num" data-label="Trong đó quý 4">{ty(r.q4_change)}</td>
                <td className="num" data-label="Phần quý 4">{r.q4_share === null ? "—" : rate(r.q4_share)}</td>
                <td className="num" data-label="Quý 4 tự lập">{ty(r.q4_balance)}</td>
                <td className="num" data-label="Số năm">{ty(r.year_balance)}{r.spike && <span title="Nhảy vọt so với các quý quanh đó: đối chiếu thuyết minh (có thể do hợp nhất kinh doanh, thoái vốn, hoặc lỗi dữ liệu nguồn)"> (?)</span>}</td>
                <td data-label="Số năm cập nhật">{r.updated_on ? `${r.updated_on.slice(8, 10)}/${r.updated_on.slice(5, 7)}/${r.updated_on.slice(0, 4)}` : "—"}</td>
                <td data-label="Quý 4 so với số năm" title={r.gap === null ? compareWhy(r.why_not) : undefined}>{compareCell(r.gap)}</td>
              </tr>))}</tbody>
          </table></div>}
        <p className="caption">Giá gốc và dự phòng giảm giá hàng tồn kho theo bảng cân đối (VNDirect); giá trị thuần = giá gốc − dự phòng. Bao phủ = dự phòng ÷
          giá gốc. Số ngày tồn kho = tồn kho thuần cuối quý ÷ giá vốn bốn quý × 365; được ghi là tăng nhanh hơn giá vốn khi tồn kho tăng so cùng kỳ
          nhanh hơn giá vốn bốn quý từ 20 điểm %, số ngày tăng và tồn kho từ 10% tổng tài sản (không ghi với Bất động sản, nơi tồn kho là dự án). Cơ cấu (nguyên vật liệu, dở dang, thành phẩm, hàng hóa) chỉ có trong thuyết minh, không có ở đây. Dự phòng theo năm: mức
          tăng cả năm theo số năm của VNDirect, phần quý 4 = số dư năm − số dư quý 3; dự phòng dồn vào quý 4 là thường gặp (kiểm kê ngày 31/12) nên
          không ghi cờ. Số năm của VNDirect lúc đầu là số quý 4 công ty tự lập, số kiểm toán chỉ thay vào sau (cột Số năm cập nhật); chỉ so khi số năm
          được cập nhật sau ngày báo cáo quý 4 có, và ghi khi lệch hơn 1 tỷ và 1%. (?) = nhảy vọt so với các kỳ quanh đó, đối chiếu thuyết minh (có thể do hợp nhất kinh doanh, thoái vốn, hoặc lỗi dữ liệu nguồn). Bán dưới giá vốn: lỗ gộp của quý mà tỷ lệ trích lập không
          tăng. Dự phòng mỏng dần: số ngày tồn kho tăng từ 20% so cùng kỳ mà tỷ lệ trích lập giảm từ 20%. Giá bán giảm: giá hàng hóa mà Chuỗi giá trị ngành
          gắn với mã (thép, cao su, urê, đường) cuối quý giảm từ 10% so cùng kỳ mà tỷ lệ trích lập không tăng; giá cũ hơn 75 ngày so với ngày cần so
          thì không dùng. Ô thiếu số để trống. Không phải khuyến nghị.</p>
      </section>}
      {data.property && <section className="surface" aria-label="Tiền khách trả trước">
        <h2>Tiền khách trả trước</h2>
        <p data-testid="advances-signal">{advancesText(data.property.signal)}</p>
        <table className="fv-table" aria-label={`Tiền khách trả trước ${symbol}`}>
          <thead><tr><th>Quý</th><th className="num">Khách trả trước</th><th className="num">Hàng tồn kho</th><th className="num">Dòng tiền kinh doanh</th><th className="num">LNST công ty mẹ</th></tr></thead>
          <tbody>{data.property.rows.slice(-SHOWN).reverse().map((r) => (
            <tr key={r.quarter}>
              <td data-label="Quý">{q(r.quarter)}</td>
              <td className="num" data-label="Khách trả trước">{ty(r.advances)}</td>
              <td className="num" data-label="Hàng tồn kho">{ty(r.inventory)}</td>
              <td className={`num${r.cfo !== null && Number(r.cfo) < 0 ? " negative" : ""}`} data-label="Dòng tiền kinh doanh">{ty(r.cfo)}</td>
              <td className={`num${r.npat_parent !== null && Number(r.npat_parent) < 0 ? " negative" : ""}`} data-label="LNST công ty mẹ">{ty(r.npat_parent)}</td>
            </tr>))}
          </tbody>
        </table>
        <p className="caption">Khách trả trước = người mua trả tiền trước ngắn hạn + dài hạn: tiền khách đã đóng cho căn chưa bàn giao. Khi bàn giao, khoản này giảm
          và chuyển thành doanh thu, lợi nhuận; vì vậy dòng tiền thường đi trước lợi nhuận. So với cùng quý năm trước. Không phải khuyến nghị.</p>
      </section>}
    </>
  );
}
