"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { missingReason, move, type Missing, type Reading } from "./value-chains";

/** Sự kiện vĩ mô → ngành (MAI buổi 5 mục 8, spec 2026-12-21): one group of macro variables, every value chain it reaches. */
type Effect = "tot" | "xau" | "trung_tinh" | "chua_danh_gia";
export type ImpactRow = { chuoi: string; nganh: string; da_duyet: boolean; khau: "dau_vao" | "trung_gian" | "dau_ra"; yeu_to: string; chi_bao: string;
  ma_chi_bao: string; khi_tang: "tot" | "xau"; trong_so: "chinh" | "phu" | "nho"; chieu: string | null; tac_dong: Effect;
  so_moi_nhat: { ngay: string; gia_tri: string } | null; thay_doi: string | null; thieu: string | null; reading: Reading | null; missing: Missing | null };
export type ImpactGroup = { id: string; ten: string; chi_bao: string[]; dong: ImpactRow[]; dem: Record<Effect, number> };
type Impact = { ngay: string; nhom: ImpactGroup[]; luu_y: string };

const STAGE = { dau_vao: "Đầu vào", trung_gian: "Trung gian", dau_ra: "Đầu ra" };
const EFFECT: Record<Effect, string> = { tot: "tốt", xau: "xấu", trung_tinh: "trung tính", chua_danh_gia: "chưa đánh giá được" };
const WEIGHT = { chinh: "chính", phu: "phụ", nho: "nhỏ" };
const TONE: Record<Effect, string> = { tot: "good", xau: "bad", trung_tinh: "", chua_danh_gia: "warn" };

/** What the series did over its month and what that means for the chain, or why it cannot be read yet. */
export function nowText(r: Pick<ImpactRow, "tac_dong" | "reading" | "missing">): string {
  if (r.tac_dong === "chua_danh_gia" || !r.reading) return `chưa đánh giá được: ${missingReason({ missing: r.missing, reading: r.reading }) ?? "chưa có số"}`;
  return `${move(r.reading)} → ${EFFECT[r.tac_dong]}`;
}

export function groupButton(g: ImpactGroup): string {
  return `${g.ten} (${new Set(g.dong.map((r) => r.chuoi)).size} chuỗi)`;
}

export function MacroImpact() {
  const [d, setD] = useState<Impact | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [chosen, setChosen] = useState("lai_suat");
  useEffect(() => { api<Impact>("macro/sector-impact").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const group = d?.nhom.find((g) => g.id === chosen) ?? d?.nhom[0];
  return (
    <section id="su-kien-vi-mo" className="surface" aria-label="Sự kiện vĩ mô → ngành">
      <h2>Sự kiện vĩ mô → ngành</h2>
      <p className="muted">Chọn một biến: mọi chuỗi giá trị chịu tác động, ở khâu nào, biến tăng là tốt hay xấu cho chuỗi, và tác động hiện tại theo chiều 1 tháng (số xuất nhập khẩu của Hải quan: tổng 3 tháng so với cùng kỳ năm trước).</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && group && <>
        <div className="actions" role="group" aria-label="Biến vĩ mô">
          {d.nhom.map((g) => <button key={g.id} type="button" className={g.id === group.id ? "primary" : "secondary"} aria-pressed={g.id === group.id}
            onClick={() => setChosen(g.id)}>{groupButton(g)}</button>)}
        </div>
        <p data-testid="su-kien-dem">Hiện tại: tốt {group.dem.tot} · xấu {group.dem.xau} · trung tính {group.dem.trung_tinh} · chưa đánh giá được {group.dem.chua_danh_gia}</p>
        {group.dong.length === 0 ? <p className="muted">Chưa chuỗi nào gắn biến này.</p> :
          <div className="tablewrap"><table className="fv-table" aria-label={`Chuỗi chịu tác động của ${group.ten}`}>
            <thead><tr><th scope="col">Chuỗi</th><th scope="col">Khâu</th><th scope="col">Yếu tố</th><th scope="col">Khi tăng</th><th scope="col">Trọng số</th><th scope="col">Hiện tại</th></tr></thead>
            <tbody>{group.dong.map((r, i) => <tr key={`${r.chuoi}-${r.yeu_to}-${i}`}>
              <th scope="row" style={{ whiteSpace: "normal" }}>{r.chuoi}{!r.da_duyet && <> <span className="pill">chưa duyệt</span></>}<br /><span className="caption">{r.nganh}</span></th>
              <td>{STAGE[r.khau]}</td>
              <td style={{ whiteSpace: "normal" }}>{r.yeu_to}</td>
              <td className={r.khi_tang === "tot" ? "good" : "bad"}>{EFFECT[r.khi_tang]}</td>
              <td>{WEIGHT[r.trong_so]}</td>
              <td style={{ whiteSpace: "normal" }} className={TONE[r.tac_dong]}>{nowText(r)}</td>
            </tr>)}</tbody>
          </table></div>}
        <p className="caption">Số đến ngày {d.ngay.split("-").reverse().join("/")}. {d.luu_y}</p>
      </>}
    </section>
  );
}
