"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

/** Lãi suất ngắn–dài và truyền dẫn tiền tệ (MAI buổi 1, bước 4 và 5, 19/12/2026); tín dụng, tiền mặt và thước đo Fisher (MAI buổi 3). */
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
export type Credit = { thang: string; tang_so_cuoi_nam: string; cung_thang_nam_truoc: string | null; canh_bao: string | null; ly_do_so_sanh: string | null;
  so_sanh: { thang: string; tin_dung: string; m2: string; chenh: string } | null } | { ly_do: string };
export type Cash = { thang: string; ty_le: string; thang_truoc: string | null; truoc: string | null; thay_doi: string | null; huong: Direction | null;
  cung_ky: string | null } | { ly_do: string };
export type Fisher = { nam: number; gdp_chi_tieu: string; cpi_chi_tieu: string; nguon_gdp: string; nguon_cpi: string; muc_tham_chieu: string; thang: string;
  so_thang: number; tang_so_cuoi_nam: string | null; tang_so_cung_ky: string | null; chenh: string | null; nhan: string | null; ly_do_nhan: string | null;
  nguong: string; luu_y: string };
type MoneyMonth = { thang: string; tin_dung: string | null; m2: string | null; chenh: string | null; tien_mat: string | null };
type Money = { cac_thang: MoneyMonth[]; tin_dung: Credit; tien_mat: Cash; nguong: string; luu_y: string };
type Data = { tin_dung_tien_mat: Money; fisher: Fisher | { ly_do: string }; lai_suat_ngan_dai: Spread; truyen_dan: { m2: M2; lien_ngan_hang: { qua_dem: Move; mot_thang: Move }; omo: Omo;
  nhan: string | null; ly_do_nhan: string | null; nguong: string; so_phien: number; luu_y: string } };

const dmy = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const pct = (v: string) => `${formatDecimal(v, 2)}%`;
const signed = (v: string) => `${v.startsWith("-") ? "" : "+"}${formatDecimal(v, 2)}`;
const my = (iso: string) => `${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const grow = (v: string) => (v.startsWith("-") ? `giảm ${pct(v.slice(1))}` : `tăng ${pct(v)}`);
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

export function creditText(c: Credit): string {
  if ("ly_do" in c) return c.ly_do;
  const before = c.cung_thang_nam_truoc !== null ? ` (cùng tháng năm trước: ${grow(c.cung_thang_nam_truoc)})` : "";
  const s = c.so_sanh;
  return `Tháng ${my(c.thang)}: ${grow(c.tang_so_cuoi_nam)} so với cuối năm trước${before}.`
    + (s ? ` Đến tháng ${my(s.thang)}: tín dụng ${grow(s.tin_dung)}, M2 ${grow(s.m2)}, chênh ${signed(s.chenh)} điểm.` : ` ${c.ly_do_so_sanh}.`);
}

export function cashText(c: Cash): string {
  if ("ly_do" in c) return c.ly_do;
  const before = c.truoc !== null && c.thang_truoc !== null && c.huong ? `, ${ARROW[c.huong]} so với ${pct(c.truoc)} tháng ${my(c.thang_truoc)}` : "";
  return `Tháng ${my(c.thang)}: ${pct(c.ty_le)} M2${before}${c.cung_ky !== null ? `; cùng tháng năm trước ${pct(c.cung_ky)}` : ""}.`;
}

export function fisherText(f: Fisher): string {
  if (f.tang_so_cung_ky !== null && f.chenh !== null) {
    return `M2 tháng ${my(f.thang)} ${grow(f.tang_so_cung_ky)} so cùng kỳ, chênh ${signed(f.chenh)} điểm so với mức tham chiếu.`;
  }
  return f.tang_so_cuoi_nam !== null ? `M2 ${f.so_thang} tháng đầu năm ${f.nam} ${grow(f.tang_so_cuoi_nam)} so với cuối năm trước.`
    : `Chưa có mức tăng M2 năm ${f.nam} so với cuối năm trước.`;
}

function CreditAndCash({ m }: { m: Money }) {
  const cell = (v: string | null) => (v === null ? <span className="muted">thiếu</span> : pct(v));
  const warned = "canh_bao" in m.tin_dung ? m.tin_dung.canh_bao : null;
  return <div data-testid="tin-dung-tien-mat">
    <h3>Tín dụng và tiền mặt trong M2</h3>
    {warned && <p className="notice" role="status">{warned}.</p>}
    <ul className="bm-list" aria-label="Tín dụng và tiền mặt">
      <li><strong>Tín dụng:</strong> {creditText(m.tin_dung)}</li>
      <li><strong>Tiền mặt lưu thông:</strong> {cashText(m.tien_mat)}</li>
    </ul>
    {m.cac_thang.length > 0 && <div className="tablewrap"><table className="fv-table" aria-label="Tín dụng, M2 và tiền mặt theo tháng">
      <thead><tr><th scope="col">Tháng</th><th scope="col" className="num">Tín dụng so cuối năm trước</th><th scope="col" className="num">M2 so cuối năm trước</th>
        <th scope="col" className="num">Chênh (điểm)</th><th scope="col" className="num">Tiền mặt/M2</th></tr></thead>
      <tbody>{[...m.cac_thang].reverse().map((r) => <tr key={r.thang}><th scope="row">{my(r.thang)}</th><td className="num">{cell(r.tin_dung)}</td>
        <td className="num">{cell(r.m2)}</td><td className="num">{r.chenh === null ? "—" : Number(r.chenh) >= Number(m.nguong)
          ? <span className="pill warn">{signed(r.chenh)}</span> : signed(r.chenh)}</td><td className="num">{cell(r.tien_mat)}</td></tr>)}</tbody>
    </table></div>}
    <p className="caption">{m.luu_y} M2 ghi thiếu là tháng trong kho chưa có số hoặc cuối năm trước đó còn theo phương pháp cũ của NHNN.</p>
  </div>;
}

function FisherGauge({ f }: { f: Data["fisher"] }) {
  return <div data-testid="fisher">
    <h3>Thước đo Fisher: M2 so với nhu cầu tiền</h3>
    {"ly_do" in f ? <p className="muted">{f.ly_do}.</p> : <>
      <p>Mức tham chiếu năm {f.nam}: <strong>{pct(f.muc_tham_chieu)}</strong> = chỉ tiêu GDP {pct(f.gdp_chi_tieu)} + chỉ tiêu lạm phát {pct(f.cpi_chi_tieu)}.</p>
      <p>{fisherText(f)}</p>
      <p>{f.nhan ? <>Theo ngưỡng ±{formatDecimal(f.nguong, 0)} điểm của bạn: <strong>{f.nhan}</strong></> : <span className="muted">Chưa gắn nhãn: {f.ly_do_nhan}.</span>}</p>
      <p className="caption">{f.luu_y} Nguồn chỉ tiêu: {f.nguon_gdp}; {f.nguon_cpi}.</p></>}
  </div>;
}

/** Vĩ mô: the short–long rate spread by day and the direction of the monetary transmission, labelled only by the owner's threshold. */
export function MonetaryTransmission() {
  const [d, setD] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Data>("macro/transmission").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const s = d?.lai_suat_ngan_dai;
  const t = d?.truyen_dan;
  return (
    <section id="truyen-dan-tien-te" className="surface" aria-label="Lãi suất ngắn–dài và truyền dẫn tiền tệ">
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
        <CreditAndCash m={d.tin_dung_tien_mat} />
        <FisherGauge f={d.fisher} />
      </>}
    </section>
  );
}
