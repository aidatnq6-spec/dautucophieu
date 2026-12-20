"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";
import { PublicDebtPart, type PublicDebt } from "./public-debt";

/** Tài khóa và phối hợp chính sách (MAI buổi 3, 19/12/2026): the budget since January and its label beside the monetary one. */
type Stance = "mở rộng" | "trung tính" | "thắt chặt";
export type FiscalMonth = { thang: string; nhan: Stance | null; thu?: string; thu_du_toan?: string; thu_cung_ky?: string; chi?: string; chi_du_toan?: string;
  chi_cung_ky?: string; dau_tu?: string; dau_tu_ke_hoach?: string; dau_tu_cung_ky?: string; dau_tu_ke_hoach_nam_truoc?: string };
export type Fiscal = { thang: string; moi_nhat: FiscalMonth; nhan: Stance | null; can_doi: string | null; thang_nhan: string | null;
  can_cu_nhan: { chi_cung_ky: string; dau_tu_cung_ky: string } | null; ly_do_nhan: string | null;
  giai_ngan: { thang: string; ke_hoach: string; nam_truoc: string; chenh: string } | null; cac_thang: FiscalMonth[]; nguong: string; luu_y: string };
export type Mix = { tien_te: string | null; tai_khoa: string | null; mo_ta: string | null; o_bai_hoc: boolean | null; ly_do: string | null; luu_y: string };
type Data = { tai_khoa: Fiscal | { ly_do: string }; phoi_hop: Mix; no_cong: PublicDebt };

const my = (iso: string) => `${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const pct = (v: string) => `${formatDecimal(v, 1)}%`;
const grow = (v: string) => (v.startsWith("-") ? `giảm ${pct(v.slice(1))}` : `tăng ${pct(v)}`);
const MONEY = ["nới lỏng", "trung tính", "thắt chặt"] as const;
const BUDGET = ["mở rộng", "trung tính", "thắt chặt"] as const;

/** One figure of the budget since January, or that the report does not have it. */
export function budgetText(name: string, amount?: string, share?: string, change?: string, plan = "dự toán"): string {
  if (amount === undefined || share === undefined || change === undefined) return `${name}: báo cáo tháng này không có số.`;
  return `${name}: ${formatDecimal(amount, 1)} nghìn tỷ đồng, bằng ${pct(share)} ${plan} năm, ${grow(change)} so cùng kỳ.`;
}

export function balanceText(v: string): string {
  return v.startsWith("-") ? `Chi nhiều hơn thu ${formatDecimal(v.slice(1), 1)} nghìn tỷ đồng từ đầu năm.` : `Thu nhiều hơn chi ${formatDecimal(v, 1)} nghìn tỷ đồng từ đầu năm.`;
}

export function disbursementText(g: NonNullable<Fiscal["giai_ngan"]>): string {
  const gap = formatDecimal(g.chenh.replace(/^-/, ""), 1);
  const pace = g.chenh === "0" ? "bằng cùng kỳ" : g.chenh.startsWith("-") ? `chậm hơn cùng kỳ ${gap} điểm` : `nhanh hơn cùng kỳ ${gap} điểm`;
  return `Đến tháng ${my(g.thang)} đạt ${pct(g.ke_hoach)} kế hoạch năm, cùng kỳ năm trước ${pct(g.nam_truoc)}: ${pace}.`;
}

function MixTable({ m }: { m: Mix }) {
  return <div data-testid="phoi-hop">
    <h3>Phối hợp tiền tệ và tài khóa</h3>
    {m.ly_do ? <p className="muted">{m.ly_do}.</p> : <p>Tiền tệ <strong>{m.tien_te}</strong>, tài khóa <strong>{m.tai_khoa}</strong>: {m.mo_ta}.{" "}
      {m.o_bai_hoc ? "Đây là kết hợp bài học coi là thuận lợi nhất cho chứng khoán." : "Đây không phải kết hợp bài học coi là thuận lợi nhất cho chứng khoán."}</p>}
    <div className="tablewrap"><table className="fv-table" aria-label="Bảng phối hợp tiền tệ và tài khóa">
      <thead><tr><th scope="col">Tiền tệ \ Tài khóa</th>{BUDGET.map((b) => <th key={b} scope="col">{b}</th>)}</tr></thead>
      <tbody>{MONEY.map((t) => <tr key={t}><th scope="row">{t}</th>{BUDGET.map((b) => {
        const here = m.tien_te === t && m.tai_khoa === b, lesson = t === "nới lỏng" && b === "mở rộng";
        return <td key={b}>{here && <span className="pill">Hiện tại</span>}{here && lesson ? " " : ""}{lesson && <span className="caption">thuận lợi nhất theo bài</span>}
          {!here && !lesson && <span className="muted">—</span>}</td>; })}</tr>)}</tbody>
    </table></div>
    <p className="caption">{m.luu_y}</p>
  </div>;
}

export function FiscalPolicy() {
  const [d, setD] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Data>("macro/fiscal").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const f = d?.tai_khoa;
  const cell = (v?: string) => (v === undefined ? <span className="muted">thiếu</span> : pct(v));
  return (
    <section id="tai-khoa-chinh-sach" className="surface" aria-label="Tài khóa và phối hợp chính sách">
      <h2>Tài khóa và phối hợp chính sách</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && f && <>
        {"ly_do" in f ? <p className="muted" data-testid="tai-khoa">{f.ly_do}.</p> : <div data-testid="tai-khoa">
          <p>{f.nhan && f.can_cu_nhan && f.thang_nhan ? <>Theo ngưỡng của bạn: <strong>{f.nhan}</strong> (đến tháng {my(f.thang_nhan)}: tổng chi {grow(f.can_cu_nhan.chi_cung_ky)},
            vốn đầu tư từ ngân sách {grow(f.can_cu_nhan.dau_tu_cung_ky)} so cùng kỳ)</> : <span className="muted">Chưa gắn nhãn: {f.ly_do_nhan}.</span>}</p>
          <ul className="bm-list" aria-label={`Ngân sách từ đầu năm đến tháng ${my(f.thang)}`}>
            <li>{budgetText("Tổng thu", f.moi_nhat.thu, f.moi_nhat.thu_du_toan, f.moi_nhat.thu_cung_ky)}</li>
            <li>{budgetText("Tổng chi", f.moi_nhat.chi, f.moi_nhat.chi_du_toan, f.moi_nhat.chi_cung_ky)}</li>
            <li>{budgetText("Vốn đầu tư từ ngân sách", f.moi_nhat.dau_tu, f.moi_nhat.dau_tu_ke_hoach, f.moi_nhat.dau_tu_cung_ky, "kế hoạch")}</li>
            {f.can_doi !== null && <li>{balanceText(f.can_doi)}</li>}
            {f.giai_ngan && <li><strong>Tiến độ giải ngân:</strong> {disbursementText(f.giai_ngan)}</li>}
          </ul>
          <div className="tablewrap"><table className="fv-table" aria-label="Thu chi ngân sách lũy kế theo tháng">
            <thead><tr><th scope="col">Đến tháng</th><th scope="col" className="num">Thu so cùng kỳ</th><th scope="col" className="num">Chi so cùng kỳ</th>
              <th scope="col" className="num">Chi/dự toán</th><th scope="col" className="num">Đầu tư so cùng kỳ</th><th scope="col" className="num">Đầu tư/kế hoạch</th>
              <th scope="col">Nhãn</th></tr></thead>
            <tbody>{[...f.cac_thang].reverse().map((r) => <tr key={r.thang}><th scope="row">{my(r.thang)}</th><td className="num">{cell(r.thu_cung_ky)}</td>
              <td className="num">{cell(r.chi_cung_ky)}</td><td className="num">{cell(r.chi_du_toan)}</td><td className="num">{cell(r.dau_tu_cung_ky)}</td>
              <td className="num">{cell(r.dau_tu_ke_hoach)}</td><td>{r.nhan ?? <span className="muted">chưa đủ số</span>}</td></tr>)}</tbody>
          </table></div>
          <p className="caption">{f.luu_y} Báo cáo quý không có số đầu tư lũy kế nên tháng cuối quý ghi thiếu.</p></div>}
        <MixTable m={d.phoi_hop} />
        <PublicDebtPart d={d.no_cong} />
      </>}
    </section>
  );
}
