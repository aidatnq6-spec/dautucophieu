"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

/** Lãi suất ngắn–dài và truyền dẫn tiền tệ (MAI buổi 1, bước 4 và 5, 19/12/2026). */
export type SpreadDay = { ngay: string; tpcp_10y: string; qua_dem: string; mot_thang: string; chenh_qua_dem: string; chenh_mot_thang: string;
  dao_nguoc_qua_dem: boolean; dao_nguoc_mot_thang: boolean };
type Spread = { ngay: SpreadDay[]; moi_nhat: SpreadDay | null; so_ngay: number; so_ngay_dao_nguoc_mot_thang: number; so_ngay_dao_nguoc_qua_dem: number;
  canh_bao: string | null; ly_do: string | null };
type Direction = "tang" | "giam" | "ngang";
export type Move = { ngay: string | null; gia_tri: string | null; ngay_so_sanh: string | null; so_sanh: string | null; thay_doi: string | null;
  huong: Direction | null };
export type M2 = { thang: string; gia_tri: string; cung_ky: string | null; tang_so_cung_ky: string | null; ly_do_cung_ky: string | null; truoc: string | null;
  huong: Direction | null; cuoi_nam: string | null; gia_tri_cuoi_nam: string | null; tang_so_cuoi_nam: string | null } | { ly_do: string };
export type Omo = { tu_ngay: string; den_ngay: string; bom_5_phien: string; bom_5_phien_truoc: string | null; huong: Direction | null;
  rong: string | null; dao_han: string | null; ly_do_rong: string | null } | { ly_do: string };
type Data = { lai_suat_ngan_dai: Spread; truyen_dan: { m2: M2; lien_ngan_hang: { qua_dem: Move; mot_thang: Move }; omo: Omo;
  nhan: string | null; ly_do_nhan: string | null; nguong: string; so_phien: number; luu_y: string } };

const dmy = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const pct = (v: string) => `${formatDecimal(v, 2)}%`;
const signed = (v: string) => `${v.startsWith("-") ? "" : "+"}${formatDecimal(v, 2)}`;
const ARROW: Record<Direction, string> = { tang: "↑ tăng", giam: "↓ giảm", ngang: "→ đi ngang" };

export function spreadLine(d: SpreadDay): string {
  return `${dmy(d.ngay)}: TPCP 10 năm ${pct(d.tpcp_10y)}; qua đêm ${pct(d.qua_dem)} (chênh ${signed(d.chenh_qua_dem)} điểm); `
    + `1 tháng ${pct(d.mot_thang)} (chênh ${signed(d.chenh_mot_thang)} điểm).`;
}

export function countsText(s: Pick<Spread, "so_ngay" | "so_ngay_dao_nguoc_mot_thang" | "so_ngay_dao_nguoc_qua_dem">): string {
  return `Trong ${s.so_ngay} ngày có đủ ba số: ${s.so_ngay_dao_nguoc_mot_thang} ngày lãi 1 tháng cao hơn TPCP 10 năm, `
    + `${s.so_ngay_dao_nguoc_qua_dem} ngày lãi qua đêm cao hơn.`;
}

export function moveText(m: Move): string {
  if (m.gia_tri === null || m.ngay === null) return "Chưa có số trong kho";
  const head = `${pct(m.gia_tri)} (${dmy(m.ngay)})`;
  if (m.thay_doi === null || m.so_sanh === null || m.ngay_so_sanh === null || m.huong === null) return `${head}, chưa đủ 20 phiên để so`;
  const change = m.huong === "ngang" ? "" : ` ${formatDecimal(m.thay_doi.replace(/^-/, ""), 2)} điểm`;
  return `${head}, ${ARROW[m.huong]}${change} so với ${pct(m.so_sanh)} ngày ${dmy(m.ngay_so_sanh)}`;
}

export function m2Text(m: M2): string {
  if ("ly_do" in m) return m.ly_do;
  const grow = (v: string) => (v.startsWith("-") ? `giảm ${pct(v.slice(1))}` : `tăng ${pct(v)}`);
  const parts = [`Tháng ${m.thang.slice(5, 7)}/${m.thang.slice(0, 4)}: ${formatDecimal(m.gia_tri, 0)} tỷ đồng`];
  if (m.tang_so_cuoi_nam !== null && m.cuoi_nam !== null) {
    parts.push(`${grow(m.tang_so_cuoi_nam)} so với cuối năm ${m.cuoi_nam.slice(0, 4)} (${formatDecimal(m.gia_tri_cuoi_nam, 0)} tỷ)`);
  }
  if (m.tang_so_cung_ky !== null) {
    const trend = m.truoc !== null && m.huong ? ` (tháng trước ${pct(m.truoc)}, ${ARROW[m.huong]})` : "";
    parts.push(`${grow(m.tang_so_cung_ky)} so với ${formatDecimal(m.cung_ky, 0)} tỷ cùng tháng năm trước${trend}`);
  }
  return `${parts.join(", ")}.${m.ly_do_cung_ky ? ` ${m.ly_do_cung_ky}.` : ""}`;
}

export function omoText(o: Omo): string {
  if ("ly_do" in o) return o.ly_do;
  const span = `${o.tu_ngay.slice(8, 10)}/${o.tu_ngay.slice(5, 7)}–${dmy(o.den_ngay)}`;
  const before = o.bom_5_phien_truoc !== null && o.huong ? `, ${ARROW[o.huong]} so với ${formatDecimal(o.bom_5_phien_truoc, 0)} tỷ 5 phiên trước` : "";
  const net = o.rong !== null && o.dao_han !== null ? ` Đáo hạn ${formatDecimal(o.dao_han, 0)} tỷ, ròng ${formatDecimal(o.rong, 0)} tỷ.` : "";
  return `Bơm ${formatDecimal(o.bom_5_phien, 0)} tỷ đồng trong 5 phiên ${span}${before}.${net}${o.ly_do_rong ? ` ${o.ly_do_rong}.` : ""}`;
}

/** Vĩ mô: the short–long rate spread by day and the direction of the monetary transmission, labelled only by the owner's threshold. */
export function MonetaryTransmission() {
  const [d, setD] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Data>("macro/transmission").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const s = d?.lai_suat_ngan_dai;
  const t = d?.truyen_dan;
  return (
    <section className="surface" aria-label="Lãi suất ngắn–dài và truyền dẫn tiền tệ">
      <h2>Lãi suất ngắn–dài và truyền dẫn tiền tệ</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {s && t && <>
        <h3>Lợi suất TPCP 10 năm so với lãi suất liên ngân hàng</h3>
        <p className="caption">Bình thường lãi dài hạn cao hơn ngắn hạn. Khi lãi liên ngân hàng cao hơn TPCP 10 năm (chênh âm), đường lãi suất đảo ngược:
          tiền ngắn hạn đang căng.</p>
        {s.moi_nhat ? <div data-testid="lai-suat-ngan-dai">
          {s.canh_bao && <p className="notice" role="status">{s.canh_bao}.</p>}
          <p>{spreadLine(s.moi_nhat)}</p>
          <p className="caption">{countsText(s)}</p>
          <div className="tablewrap"><table className="fv-table" aria-label="Chênh lệch TPCP 10 năm và liên ngân hàng các ngày gần nhất">
            <thead><tr><th scope="col">Ngày</th><th scope="col" className="num">TPCP 10 năm</th><th scope="col" className="num">Qua đêm</th>
              <th scope="col" className="num">Chênh</th><th scope="col" className="num">1 tháng</th><th scope="col" className="num">Chênh</th></tr></thead>
            <tbody>{s.ngay.slice(-10).reverse().map((r) => <tr key={r.ngay}><th scope="row">{dmy(r.ngay)}</th><td className="num">{pct(r.tpcp_10y)}</td>
              <td className="num">{pct(r.qua_dem)}</td><td className="num">{signed(r.chenh_qua_dem)}</td><td className="num">{pct(r.mot_thang)}</td>
              <td className="num">{r.dao_nguoc_mot_thang ? <span className="pill warn">{signed(r.chenh_mot_thang)}</span> : signed(r.chenh_mot_thang)}</td></tr>)}</tbody>
          </table></div></div> : <p className="muted">{s.ly_do}</p>}
        <h3>Truyền dẫn tiền tệ</h3>
        <p data-testid="truyen-dan-nhan">{t.nhan ? <>Theo ngưỡng của bạn: <strong>{t.nhan}</strong></> : <span className="muted">Chưa gắn nhãn: {t.ly_do_nhan}.</span>}</p>
        <ul className="bm-list" aria-label="Hướng đi của tiền tệ">
          <li><strong>Liên ngân hàng 1 tháng:</strong> {moveText(t.lien_ngan_hang.mot_thang)}</li>
          <li><strong>Liên ngân hàng qua đêm:</strong> {moveText(t.lien_ngan_hang.qua_dem)}</li>
          <li><strong>M2:</strong> {m2Text(t.m2)}</li>
          <li><strong>OMO:</strong> {omoText(t.omo)}</li>
        </ul>
        <p className="caption">{t.luu_y}</p>
      </>}
    </section>
  );
}
