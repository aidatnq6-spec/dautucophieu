"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

/** Áp lực tỷ giá và cán cân thanh toán (MAI buổi 4, spec 2026-12-20): the VND–USD rate gap, the balance of payments and the reserves. */
export type GapTerm = { ky_han: string; ngay: string; lai_suat: string; sofr: string; chenh: string; so_phien: number; so_phien_am: number };
type Gap = { nhan: string | null; ly_do_nhan: string | null; so_phien_am: number; so_phien: number; cac_ky_han: GapTerm[]; luu_y: string };
type Quarter = { ky: string; ten: string; vang_lai: string; von_tai_chinh: string; nen_tang: string; loi_sai_sot: string; tong_the: string; nhan: string; nguon: string };
export type Errors = { moi_nhat: string; trung_vi_truoc: string | null; so_quy_truoc: number; so_quy_am: number; so_quy: number };
export type Reserves = { thang: string; ty_usd: string; thang_truoc: string | null; doi: string | null; thang_nhap_khau: string | null; quy_nhap_khau: string | null };
type Balance = { quy: Quarter[]; so_quy_theo_nhan: Record<string, number>; loi_sai_sot: Errors; du_tru: Reserves | null; luu_y: string };
type Pressure = { nhan: string | null; canh_bao: boolean; dau_hieu: string[]; ly_do: string | null; cach_tran: string | null };
type View = { ap_luc: Pressure; chenh_lai_suat: Gap; can_can: Balance | { ly_do: string } };

const SHOWN = 8;
const dmy = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const month = (m: string) => `${m.slice(5, 7)}/${m.slice(0, 4)}`;
const signed = (v: string, digits: number) => `${v.startsWith("-") || Number(v) === 0 ? "" : "+"}${formatDecimal(v, digits)}`;

export function gapText(t: GapTerm): string {
  return `${t.ky_han}: ${formatDecimal(t.lai_suat, 2)}% so với SOFR ${formatDecimal(t.sofr, 2)}%, chênh ${signed(t.chenh, 2)} điểm ngày ${dmy(t.ngay)}; âm ${t.so_phien_am}/${t.so_phien} phiên.`;
}

export function errorsText(e: Errors): string {
  const usual = e.trung_vi_truoc === null ? "" : `, trung vị ${e.so_quy_truoc} quý trước là ${signed(e.trung_vi_truoc, 1)} tỷ`;
  return `Lỗi và sai sót quý mới nhất ${signed(e.moi_nhat, 1)} tỷ USD${usual}; âm ${e.so_quy_am}/${e.so_quy} quý.`;
}

export function reservesText(r: Reserves): string {
  const change = r.doi !== null && r.thang_truoc ? `, ${signed(r.doi, 1)} tỷ so với tháng ${month(r.thang_truoc)}` : "";
  const cover = r.thang_nhap_khau ? ` Bằng ${formatDecimal(r.thang_nhap_khau, 1)} tháng nhập khẩu hàng hóa và dịch vụ.` : "";
  return `${formatDecimal(r.ty_usd, 1)} tỷ USD cuối tháng ${month(r.thang)}${change}.${cover}`;
}

export function FxPressure() {
  const [d, setD] = useState<View | null>(null);
  const [all, setAll] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<View>("macro/fx-pressure").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const b = d?.can_can;
  return (
    <section id="ap-luc-ty-gia" className="surface" aria-label="Áp lực tỷ giá và cán cân thanh toán">
      <h2>Áp lực tỷ giá và cán cân thanh toán</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && b && <>
        <p data-testid="ap-luc">{d.ap_luc.nhan ? <>Theo ngưỡng của bạn: <strong>{d.ap_luc.nhan}</strong>{d.ap_luc.dau_hieu.length > 0 && ` (${d.ap_luc.dau_hieu.join("; ")})`}</>
          : <span className="muted">Chưa gắn nhãn: {d.ap_luc.ly_do}.</span>}</p>
        <h3>Chênh lệch lãi suất VND–USD (dẫn dắt)</h3>
        {d.chenh_lai_suat.cac_ky_han.length > 0 ? <ul className="bm-list" aria-label="Liên ngân hàng trừ SOFR">
          {d.chenh_lai_suat.cac_ky_han.map((t) => <li key={t.ky_han}>{gapText(t)}</li>)}</ul> : <p className="muted">Chưa có phiên nào có cả lãi suất liên ngân hàng và SOFR.</p>}
        <p className="caption">{d.chenh_lai_suat.luu_y}</p>
        <h3>Cán cân thanh toán theo quý (xác nhận)</h3>
        {"ly_do" in b ? <p className="muted" data-testid="can-can">{b.ly_do}.</p> : <div data-testid="can-can">
          <div className="tablewrap"><table className="fv-table" aria-label="Cán cân thanh toán theo quý, tỷ USD">
            <thead><tr><th scope="col">Quý</th><th scope="col" className="num">Vãng lai</th><th scope="col" className="num">Vốn, tài chính</th><th scope="col" className="num">Lỗi, sai sót</th>
              <th scope="col" className="num">Tổng thể</th><th scope="col">Nhãn</th><th scope="col">Nguồn</th></tr></thead>
            <tbody>{(all ? b.quy : b.quy.slice(0, SHOWN)).map((q) => <tr key={q.ky}><th scope="row">{q.ten}</th><td className="num">{signed(q.vang_lai, 1)}</td>
              <td className="num">{signed(q.von_tai_chinh, 1)}</td><td className="num">{signed(q.loi_sai_sot, 1)}</td><td className="num">{signed(q.tong_the, 1)}</td>
              <td style={{ whiteSpace: "normal" }}>{q.nhan}</td><td>{q.nguon}</td></tr>)}</tbody>
          </table></div>
          {b.quy.length > SHOWN && <button type="button" className="secondary" onClick={() => setAll(!all)}>{all ? "Thu gọn" : `Xem cả ${b.quy.length} quý`}</button>}
          <p>{errorsText(b.loi_sai_sot)}</p>
          <p><strong>Dự trữ ngoại hối (IMF, không gồm vàng):</strong> {b.du_tru ? reservesText(b.du_tru) : <span className="muted">chưa có số trong kho.</span>}</p>
          <p className="caption">Đơn vị: tỷ USD. {b.luu_y}</p>
        </div>}
      </>}
    </section>
  );
}
