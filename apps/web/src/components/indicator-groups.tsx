"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";

/** Chỉ báo Dẫn dắt / Trùng / Trễ (MAI buổi 1, 19/12/2026): Vietnam's stored series in the lesson's three groups. */
export type Indicator = { ma: string; ten: string; don_vi: string; gia_tri: string | null; ngay: string | null; truoc: string | null;
  huong: "tang" | "giam" | "ngang" | null; ghi_chu: string | null; ly_do: string | null };
type Group = { ma: string; ten: string; y_nghia: string; chi_bao: Indicator[] };
type Groups = { nhom: Group[]; luu_y: string };

const number = (v: string, digits = 2) => {
  const n = Number(v);
  const text = Math.abs(n).toLocaleString("vi-VN", { maximumFractionDigits: digits });
  return n < 0 ? `−${text}` : text;
};
const DIRECTION = { tang: "↑ tăng", giam: "↓ giảm", ngang: "→ đi ngang" } as const;

/** One row's cells: the figure with its unit (a figure past a billion in tỷ), the date (a year for a yearly series), the one before, the direction. */
export function indicatorCells(i: Indicator): { value: string; date: string; before: string; direction: string } {
  if (i.gia_tri === null) return { value: `Thiếu: ${i.ly_do ?? "chưa có số"}`, date: "", before: "", direction: "" };
  const big = Math.abs(Number(i.gia_tri)) >= 1e9;
  const value = big ? `${number(String(Number(i.gia_tri) / 1e9))} tỷ ${i.don_vi}` : i.don_vi === "%" ? `${number(i.gia_tri)}%` : `${number(i.gia_tri)} ${i.don_vi}`;
  const date = !i.ngay ? "" : i.ngay.length === 4 ? `năm ${i.ngay}` : i.ngay.split("-").reverse().join("/");
  const before = i.truoc === null ? "" : big ? `${number(String(Number(i.truoc) / 1e9))} tỷ` : number(i.truoc);
  return { value, date, before, direction: i.huong ? DIRECTION[i.huong] : "" };
}

/** Vĩ mô: the lesson's leading, coincident and lagging indicators, each with its figure, date and direction. */
export function IndicatorGroups() {
  const [g, setG] = useState<Groups | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Groups>("macro/indicator-groups").then(setG, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  return (
    <section className="surface" aria-label="Chỉ báo dẫn dắt, trùng, trễ">
      <h2>Chỉ báo dẫn dắt, trùng và trễ</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!g && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {g && <>
        {g.nhom.map((group) => <div key={group.ma} data-testid={`nhom-${group.ma}`}>
          <h3>{group.ten}</h3><p className="caption">{group.y_nghia}</p>
          <div className="tablewrap"><table className="fv-table" aria-label={group.ten} style={{ tableLayout: "fixed", width: "100%" }}>
            <colgroup><col style={{ width: "46%" }} /><col style={{ width: "16%" }} /><col style={{ width: "14%" }} /><col style={{ width: "12%" }} /><col style={{ width: "12%" }} /></colgroup>
            <thead><tr><th scope="col">Chỉ báo</th><th scope="col" className="num">Mới nhất</th><th scope="col">Ngày</th>
              <th scope="col" className="num">Kỳ trước</th><th scope="col">Hướng</th></tr></thead>
            <tbody>{group.chi_bao.map((i) => { const c = indicatorCells(i); return <tr key={i.ma}>
              <th scope="row" style={{ whiteSpace: "normal" }}>{i.ten}{i.ghi_chu && <div className="caption">{i.ghi_chu}</div>}</th>
              {i.gia_tri === null ? <td colSpan={4} className="muted" style={{ whiteSpace: "normal" }}>{c.value}</td> : <>
                <td className="num">{c.value}</td><td>{c.date}</td><td className="num">{c.before}</td><td>{c.direction}</td></>}</tr>; })}</tbody>
          </table></div></div>)}
        <p className="caption">{g.luu_y}</p>
      </>}
    </section>
  );
}
