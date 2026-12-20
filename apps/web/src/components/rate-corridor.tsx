"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

/** Hành lang lãi suất điều hành (MAI buổi 3, 19/12/2026): interbank rates against NHNN's refinancing rate. */
export type PolicyRate = { value: string; decision: string; decided: string; applied: string; ngay_lech: boolean };
type Dated = { ngay: string; lai_suat: string };
export type Term = Dated & { ky_han: string; chenh: string; so_phien: number; so_phien_vuot: number };
type Session = Dated & { tran: string; chenh: string; vuot: boolean };
type Reserve = { decision: string; applied: string; rows: { nhom: string; vnd_duoi_12_thang: string; vnd_tu_12_thang: string }[] };
type Corridor = { tran: PolicyRate; tai_chiet_khau: PolicyRate | null; omo: Dated | null; san: Dated | null; ly_do_san: string | null; cac_phien: Session[];
  so_phien: number; so_phien_vuot: number; nhan: string | null; ly_do_nhan: string | null; cac_ky_han: Term[]; du_tru_bat_buoc: Reserve | null; nguong: number;
  luu_y: string };

const dmy = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const pct = (v: string) => `${formatDecimal(v, 2)}%`;
const signed = (v: string) => `${v.startsWith("-") ? "" : "+"}${formatDecimal(v, 2)}`;

export function rateText(r: PolicyRate): string {
  const date = r.ngay_lech ? `; NHNN ghi ngày áp dụng ${dmy(r.applied)}, sớm hơn ngày quyết định, nên ứng dụng tính từ ngày quyết định` : `, áp dụng từ ${dmy(r.applied)}`;
  return `${pct(r.value)} (${r.decision}${date})`;
}

export function termText(t: Term): string {
  const gap = formatDecimal(t.chenh.replace(/^-/, ""), 2);
  const place = t.chenh === "0" ? "bằng trần" : t.chenh.startsWith("-") ? `thấp hơn trần ${gap} điểm` : `vượt trần ${gap} điểm`;
  return `${t.ky_han}: ${pct(t.lai_suat)} ngày ${dmy(t.ngay)}, ${place}; vượt trần ${t.so_phien_vuot}/${t.so_phien} phiên đã lưu.`;
}

export function RateCorridor() {
  const [d, setD] = useState<Corridor | { ly_do: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Corridor | { ly_do: string }>("macro/corridor").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  return (
    <section id="hanh-lang-lai-suat" className="surface" aria-label="Hành lang lãi suất điều hành">
      <h2>Hành lang lãi suất điều hành</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && ("ly_do" in d ? <p className="muted" data-testid="hanh-lang">{d.ly_do}.</p> : <div data-testid="hanh-lang">
        <p>{d.nhan ? <>Theo ngưỡng của bạn: <strong>{d.nhan}</strong> (qua đêm vượt trần {d.so_phien_vuot}/{d.so_phien} phiên gần nhất)</>
          : <span className="muted">Chưa gắn nhãn: {d.ly_do_nhan}.</span>}</p>
        <ul className="bm-list" aria-label="Các mức lãi suất điều hành">
          <li><strong>Trần (tái cấp vốn):</strong> {rateText(d.tran)}</li>
          <li><strong>Mua kỳ hạn OMO:</strong> {d.omo ? `${pct(d.omo.lai_suat)} phiên ${dmy(d.omo.ngay)}` : <span className="muted">chưa có phiên nào trong kho</span>}</li>
          <li><strong>Sàn (tín phiếu NHNN):</strong> {d.san ? `${pct(d.san.lai_suat)}, phiên bán gần nhất ${dmy(d.san.ngay)}` : <span className="muted">{d.ly_do_san}</span>}</li>
          {d.tai_chiet_khau && <li><strong>Tái chiết khấu:</strong> {rateText(d.tai_chiet_khau)}</li>}
        </ul>
        {d.cac_ky_han.length > 0 && <><h3>Lãi suất liên ngân hàng so với trần</h3>
          <ul className="bm-list" aria-label="Liên ngân hàng so với trần">{d.cac_ky_han.map((t) => <li key={t.ky_han}>{termText(t)}</li>)}</ul></>}
        {d.cac_phien.length > 0 && <div className="tablewrap"><table className="fv-table" aria-label="Lãi suất qua đêm so với trần theo phiên">
          <thead><tr><th scope="col">Phiên</th><th scope="col" className="num">Qua đêm</th><th scope="col" className="num">Trần</th><th scope="col" className="num">Chênh (điểm)</th></tr></thead>
          <tbody>{[...d.cac_phien].reverse().map((r) => <tr key={r.ngay}><th scope="row">{dmy(r.ngay)}</th><td className="num">{pct(r.lai_suat)}</td><td className="num">{pct(r.tran)}</td>
            <td className="num">{r.vuot ? <span className="pill warn">{signed(r.chenh)}</span> : signed(r.chenh)}</td></tr>)}</tbody>
        </table></div>}
        <h3>Dự trữ bắt buộc với tiền gửi bằng đồng</h3>
        {d.du_tru_bat_buoc ? <>
          <div className="tablewrap"><table className="fv-table" aria-label="Tỷ lệ dự trữ bắt buộc tiền đồng">
            <thead><tr><th scope="col">Nhóm</th><th scope="col" className="num">Dưới 12 tháng</th><th scope="col" className="num">Từ 12 tháng</th></tr></thead>
            <tbody>{d.du_tru_bat_buoc.rows.map((r) => <tr key={r.nhom}><th scope="row" style={{ whiteSpace: "normal" }}>{r.nhom}</th>
              <td className="num" style={{ whiteSpace: "normal" }}>{r.vnd_duoi_12_thang}</td><td className="num" style={{ whiteSpace: "normal" }}>{r.vnd_tu_12_thang}</td></tr>)}</tbody>
          </table></div>
          <p className="caption">Theo {d.du_tru_bat_buoc.decision}, áp dụng từ {dmy(d.du_tru_bat_buoc.applied)}. Tỷ lệ giảm thì số nhân tiền tăng, cung tiền mở rộng.</p>
        </> : <p className="muted">Chưa có bảng dự trữ bắt buộc trong kho.</p>}
        <p className="caption">{d.luu_y}</p>
      </div>)}
    </section>
  );
}
