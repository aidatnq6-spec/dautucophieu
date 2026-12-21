"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Unit = "USD" | "tấn" | "USD/tấn";
type Reading = { thay_doi: string; tu: string; den: string };
type Row = { id: string; bang: string; ten: string; do: string; don_vi: Unit; so: (string | null)[]; ba_thang: Reading | null; cu: boolean;
  nguon: string | null; chuoi: string[]; ly_do: string | null };
type Data = { thang: string[]; ban_thang?: string[]; dong: Row[]; nguon: string; luu_y: string };

/** A stored integer or decimal string moved `places` to the left, on the string (no binary rounding). */
function shift(value: string, places: number): string {
  const [i, f = ""] = value.split(".");
  const whole = i.padStart(places + 1, "0");
  return `${whole.slice(0, -places)}.${whole.slice(-places)}${f}`;
}

export function cellText(value: string | null, unit: Unit): string {
  if (value === null) return "—";
  if (unit === "USD") return formatDecimal(shift(value, 6), 1);
  if (unit === "tấn") return formatDecimal(shift(value, 3), 1);
  return formatDecimal(value, 0);
}

export const unitText = (unit: Unit) => (unit === "USD" ? "triệu USD" : unit === "tấn" ? "nghìn tấn" : "USD/tấn");
export const monthText = (iso: string) => { const [y, m] = iso.split("-"); return `${m}/${y}`; };

export function readingText(r: Reading): string {
  const shown = formatRatio(r.thay_doi, 1);
  return /[1-9]/.test(shown) && !shown.startsWith("−") ? `+${shown}` : shown;
}

/** Xuất nhập khẩu theo tháng (Hải quan), owner 21/12/2026: the customs series Chuỗi giá trị reads, by month as stored. */
export function CustomsTrade() {
  const [d, setD] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Data>("macro/customs").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const rows = d ? [...d.dong].sort((a, b) => a.bang.localeCompare(b.bang)) : [];
  return (
    <section className="surface" id="xuat-nhap-khau-hai-quan" aria-label="Xuất nhập khẩu theo tháng (Hải quan)">
      <h2>Xuất nhập khẩu theo tháng (Hải quan)</h2>
      <p className="caption">Các mặt hàng Chuỗi giá trị đang dùng, từng tháng như trong kho, kèm phép so 3 tháng với cùng kỳ năm trước.</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && <>
        {d.thang.length === 0 && <p className="muted" role="status">Chưa có số Hải quan trong kho; lượt 20:00 tự đọc bảng theo tháng.</p>}
        <div className="tablewrap"><table className="fv-table" aria-label="Số Hải quan theo tháng">
          <thead><tr><th scope="col">Mặt hàng</th><th scope="col">Đơn vị</th>
            {d.thang.map((m, i) => <th scope="col" className="num" key={m}>{monthText(m)}{d.ban_thang?.[i] && <div className="caption">{d.ban_thang[i]}</div>}</th>)}
            <th scope="col" className="num">3 tháng so cùng kỳ</th><th scope="col">Dùng trong chuỗi</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.id} data-testid={`hai-quan-${r.id}`}>
            <th scope="row" style={{ whiteSpace: "normal", minWidth: 180 }}>{r.bang}: {r.ten}<div className="caption">{r.do}
              {r.nguon && <> · <a href={r.nguon} target="_blank" rel="noreferrer">bảng gần nhất</a></>}</div></th>
            <td>{unitText(r.don_vi)}</td>
            {d.thang.map((m, i) => <td className="num" key={m}>{cellText(r.so[i] ?? null, r.don_vi)}</td>)}
            <td className="num">{r.ba_thang ? <>{readingText(r.ba_thang)}{r.cu && <div className="caption">số cũ</div>}</>
              : <span className="muted">{r.ly_do}</span>}</td>
            <td style={{ whiteSpace: "normal" }}>{r.chuoi.length ? r.chuoi.join(", ") : <span className="muted">—</span>}</td>
          </tr>)}</tbody>
        </table></div>
        <p className="caption">{d.luu_y} Nguồn: {d.nguon}.</p>
      </>}
    </section>
  );
}
