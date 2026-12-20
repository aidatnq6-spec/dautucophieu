"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";

/** Bảng tóm tắt vĩ mô (spec 2026-12-20): the labels of the blocks below, one row each; no score and no verdict of its own. */
export type SummaryRow = { id: string; ten: string; nhan: string | null; canh_bao: boolean; so: string | null; ky: string | null; ngay: string | null;
  ly_do: string | null; cu: boolean };
type Summary = { dong: SummaryRow[]; luu_y: string };

/** The id of the block each row sums up. */
export const ANCHORS: Record<string, string> = { tien_te: "truyen-dan-tien-te", tai_khoa: "tai-khoa-chinh-sach", duong_lai_suat: "truyen-dan-tien-te",
  hanh_lang: "hanh-lang-lai-suat", tin_dung: "truyen-dan-tien-te", ap_luc_ty_gia: "ap-luc-ty-gia", cu_soc: "bon-cu-soc", lam_phat: "gdp-viet-nam" };

export function periodText(r: Pick<SummaryRow, "ky" | "cu">): string {
  return r.ky ? `${r.ky}${r.cu ? " (số cũ)" : ""}` : "—";
}

export function MacroSummary() {
  const [d, setD] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<Summary>("macro/summary").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  return (
    <section className="surface" aria-label="Bảng tóm tắt vĩ mô">
      <h2>Bảng tóm tắt vĩ mô</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && <>
        <div className="tablewrap"><table className="fv-table" aria-label="Nhãn hiện tại của từng khối vĩ mô">
          <thead><tr><th scope="col">Khối</th><th scope="col">Nhãn</th><th scope="col">Số chính</th><th scope="col">Kỳ</th></tr></thead>
          <tbody>{d.dong.map((r) => <tr key={r.id} data-testid={`tom-tat-${r.id}`}>
            <th scope="row"><a href={`#${ANCHORS[r.id]}`}>{r.ten}</a></th>
            <td>{r.nhan ? <span className={r.canh_bao ? "pill warn" : "pill"}>{r.nhan}</span> : <span className="muted">chưa có nhãn</span>}</td>
            <td style={{ whiteSpace: "normal", minWidth: 220 }}>{r.so}{r.ly_do && <span className="muted">{r.so ? " · " : ""}{r.ly_do}</span>}</td>
            <td>{periodText(r)}</td>
          </tr>)}</tbody>
        </table></div>
        <p className="caption">{d.luu_y}</p>
      </>}
    </section>
  );
}
