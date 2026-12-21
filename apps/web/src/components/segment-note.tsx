"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { pageList } from "./indirect-notes";

type Period = "nay" | "truoc" | null;
type Row = { nhan: string; khoa: string | null; so: number[]; ty_trong: (number | null)[] };
type Table = { trang: number; ky: Period; tieu_de_cot: string; cot: string[] | null; don_vi: string | null; dong: Row[]; tai_san_thuan: number[] | null };
type Section = { loai: "thuyet_minh" | "chinh_sach"; tieu_de: string; trang: number[]; van_ban: string; bi_cat: boolean };
type Return = { cot: string[] | null; lntt: number[]; tai_san_thuan: number[]; phan_tram: (number | null)[]; trang: [number, number] };
type Change = { khoa: string; nhan: string; cot: string[] | null; nay: number[]; truoc: number[]; thay_doi: (number | null)[] };
type Year = { dong: { nhan: string; so: number; ty_trong: number | null }[]; tong: number } | null;
type TwoYears = { trang: number; tieu_de: string | null; khoa: string | null; don_vi: string | null; nay: Year; truoc: Year; thay_doi: (number | null)[] | null };
type View =
  | { ma: string; thieu: true; ly_do: string }
  | { ma: string; thieu: false; nam: string; tieu_de: string | null; nguon: string | null; muc: Section[]; mot_bo_phan: string[]; bang: Table[]; bang_hai_ky?: TwoYears[];
      khong_khop: { nhan: string; trang: number; ky: Period }[]; ty_suat: Return | null; so_sanh: Change[]; ghi_chu: string | null };

const number = new Intl.NumberFormat("vi-VN");
const decimal = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

export const amountText = (n: number) => number.format(n);
export const pctText = (p: number | null) => (p === null ? "—" : `${decimal.format(p)}%`);
export const changeText = (p: number | null) => (p === null ? "—" : `${p > 0 ? "+" : ""}${decimal.format(p)}%`);
export const periodText = (ky: Period) => (ky === "nay" ? "Năm nay / cuối năm" : ky === "truoc" ? "Năm trước / đầu năm" : "Kỳ không rõ");

/** The column names as the statement prints them, or "Cột 1…" when the header could not be split (the header is then shown verbatim). */
export function columnNames(cot: string[] | null, width: number): string[] {
  return cot ?? Array.from({ length: width }, (_, i) => (i === width - 1 ? "Tổng" : `Cột ${i + 1}`));
}

/** The lines of a two-column block with both years side by side; the share is this year's, or the prior year's when this year did not add up. */
export function blockRows(b: { nay: Year; truoc: Year }): { nhan: string; nay: number | null; truoc: number | null; ty_trong: number | null }[] {
  const lines = (b.nay ?? b.truoc)?.dong ?? [];
  const rows = lines.map((d, i) => ({ nhan: d.nhan, nay: b.nay?.dong[i]?.so ?? null, truoc: b.truoc?.dong[i]?.so ?? null,
    ty_trong: (b.nay ?? b.truoc)?.dong[i]?.ty_trong ?? null }));
  return [...rows, { nhan: "Tổng", nay: b.nay?.tong ?? null, truoc: b.truoc?.tong ?? null, ty_trong: null }];
}

export function unreadText(rows: { nhan: string; trang: number }[]): string | null {
  if (!rows.length) return null;
  return `Dòng OCR đọc lệch (các mảng không cộng khớp cột Tổng), không lấy số: ${rows.map((r) => `${r.nhan} (trang ${r.trang})`).join("; ")}.`;
}

/** Thuyết minh Báo cáo bộ phận: the segment note of the latest annual statements kept whole, rows taken only when they add up. */
export function SegmentNote({ symbol }: { symbol: string }) {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<View>(`segments/${symbol}`).then(setView, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, [symbol]);
  return (
    <section className="surface" aria-label="Báo cáo bộ phận">
      <h2>Báo cáo bộ phận</h2>
      <p className="caption">Mảng nào tạo lãi, mảng nào ngốn vốn: thuyết minh Báo cáo bộ phận (VAS 28) trong BCTC năm đã kiểm toán gần nhất, đọc trọn trên
        máy (thường là bản quét nên chữ số có thể sai). Bảng chỉ lấy dòng mà các mảng cộng khớp cột Tổng; phần không phân bổ không chia cho mảng nào.
        Đối chiếu bản gốc trước khi dùng số.</p>
      {error && <p className="muted">{error}</p>}
      {view?.thieu && <p className="muted">{view.ly_do}</p>}
      {view && !view.thieu && (
        <div data-testid="segment-note">
          <h3>{view.tieu_de ?? `BCTC năm ${view.nam}`}{view.nguon && <span className="caption"> · <a href={view.nguon} target="_blank" rel="noreferrer">bản gốc</a></span>}</h3>
          {view.ghi_chu && <p className="muted">{view.ghi_chu}</p>}
          {view.mot_bo_phan.length > 0 && (
            <blockquote data-testid="one-segment">{view.mot_bo_phan.map((s, i) => <p key={i}>{s}</p>)}</blockquote>
          )}
          {view.bang.map((t, i) => {
            const width = t.dong[0].so.length;
            const names = columnNames(t.cot, width);
            return (
              <div key={i} className="table-wrap">
                <p className="caption"><strong>{periodText(t.ky)}</strong> · trang {t.trang}{t.don_vi ? ` · ${t.don_vi}` : ""}
                  {!t.cot && <> · tiêu đề cột nguyên văn: “{t.tieu_de_cot}”</>}</p>
                <table>
                  <thead><tr><th></th>{names.map((n, j) => <th key={j}>{n}</th>)}</tr></thead>
                  <tbody>
                    {t.dong.map((r, j) => (
                      <tr key={j}>
                        <th scope="row">{r.nhan}<br /><span className="caption">tỷ trọng</span></th>
                        {r.so.map((v, k) => <td key={k}>{amountText(v)}{k < width - 1 && <><br /><span className="caption">{pctText(r.ty_trong[k])}</span></>}</td>)}
                      </tr>
                    ))}
                    {t.tai_san_thuan && <tr><th scope="row">Tài sản thuần (tài sản − nợ bộ phận)</th>{t.tai_san_thuan.map((v, k) => <td key={k}>{amountText(v)}</td>)}</tr>}
                  </tbody>
                </table>
              </div>
            );
          })}
          {(view.bang_hai_ky ?? []).map((b, i) => (
            <div key={`h${i}`} className="table-wrap">
              <p className="caption"><strong>{b.tieu_de ?? "Bảng theo khu vực"}</strong> · trang {b.trang}{b.don_vi ? ` · ${b.don_vi}` : ""} · năm nào các dòng
                không cộng đúng dòng tổng thì để trống</p>
              <table>
                <thead><tr><th></th><th>Năm nay</th><th>tỷ trọng</th><th>Năm trước</th>{b.thay_doi && <th>Thay đổi</th>}</tr></thead>
                <tbody>{blockRows(b).map((r, j) => (
                  <tr key={j}><th scope="row">{r.nhan}</th><td>{r.nay === null ? "—" : amountText(r.nay)}</td><td>{pctText(r.ty_trong)}</td>
                    <td>{r.truoc === null ? "—" : amountText(r.truoc)}</td>{b.thay_doi && <td>{changeText(b.thay_doi[j] ?? null)}</td>}</tr>
                ))}</tbody>
              </table>
            </div>
          ))}
          {unreadText(view.khong_khop) && <p className="caption">{unreadText(view.khong_khop)}</p>}
          {view.ty_suat && (
            <div className="table-wrap">
              <p className="caption"><strong>LNTT trên tài sản thuần</strong> · lợi nhuận trang {view.ty_suat.trang[0]}, tài sản trang {view.ty_suat.trang[1]}</p>
              <table>
                <thead><tr><th></th>{columnNames(view.ty_suat.cot, view.ty_suat.lntt.length + 1).slice(0, -1).map((n, j) => <th key={j}>{n}</th>)}</tr></thead>
                <tbody>
                  <tr><th scope="row">Lợi nhuận</th>{view.ty_suat.lntt.map((v, k) => <td key={k}>{amountText(v)}</td>)}</tr>
                  <tr><th scope="row">Tài sản thuần</th>{view.ty_suat.tai_san_thuan.map((v, k) => <td key={k}>{amountText(v)}</td>)}</tr>
                  <tr><th scope="row">Tỷ suất</th>{view.ty_suat.phan_tram.map((v, k) => <td key={k}>{pctText(v)}</td>)}</tr>
                </tbody>
              </table>
            </div>
          )}
          {view.so_sanh.length > 0 && (
            <div className="table-wrap">
              <p className="caption"><strong>So năm trước</strong> (dòng cộng khớp ở cả hai kỳ)</p>
              <table>
                <thead><tr><th></th>{columnNames(view.so_sanh[0].cot, view.so_sanh[0].nay.length).map((n, j) => <th key={j}>{n}</th>)}</tr></thead>
                <tbody>{view.so_sanh.map((c, j) => (
                  <tr key={j}><th scope="row">{c.nhan}</th>{c.thay_doi.map((v, k) => <td key={k}>{changeText(v)}</td>)}</tr>
                ))}</tbody>
              </table>
            </div>
          )}
          {view.muc.map((m, i) => (
            <details key={i}>
              <summary>{m.loai === "chinh_sach" ? "Chính sách kế toán" : "Thuyết minh"} — {m.tieu_de} <span className="caption">(trang {pageList(m.trang)})</span></summary>
              <pre className="filing-text">{m.van_ban}</pre>
              {m.bi_cat && <p className="caption">Mục dài, chỉ hiện phần đầu; đọc tiếp trong bản gốc.</p>}
            </details>
          ))}
        </div>
      )}
    </section>
  );
}
