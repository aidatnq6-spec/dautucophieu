"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

type Group = { id: string; ten: string; quyen_so: string; dan_dat: string | null };
type Data = { nhom: Group[]; nam_goc: number; nguon: string; link: string; luu_y: string };
export type Sum = { rows: Record<string, string>; total: string | null; covered: string; invalid: string[] };

const CHANGE = /^([+\-−]?)(\d{1,4})(?:[.,](\d{1,2}))?$/;
const hundredths = (sign: string, whole: string, part = "") => (sign === "-" || sign === "−" ? -1 : 1) * (Number(whole) * 100 + Number(part.padEnd(2, "0")));

/** Whole numbers only (change × 100) × (weight × 100) = points × 1.000.000, so no binary rounding. A blank group is left out, never zero. */
export function contributions(groups: Pick<Group, "id" | "quyen_so">[], typed: Record<string, string>): Sum {
  const rows: Record<string, string> = {}, invalid: string[] = [];
  let total = 0, covered = 0, any = false;
  for (const g of groups) {
    const raw = (typed[g.id] ?? "").trim();
    if (!raw) continue;
    const m = CHANGE.exec(raw), change = m ? hundredths(m[1], m[2], m[3]) : NaN;
    if (!m || change < -10_000 || change > 100_000) { invalid.push(g.id); continue; }
    const [whole, part] = g.quyen_so.split("."), weight = hundredths("", whole, part);
    const points = change * weight;
    rows[g.id] = (points / 1_000_000 || 0).toFixed(4);
    total += points; covered += weight; any = true;
  }
  return { rows, total: any ? (total / 1_000_000 || 0).toFixed(4) : null, covered: (covered / 100).toFixed(2), invalid };
}

const signed = (v: string) => {
  const shown = formatDecimal(v.replace(/^-/, ""), 2);
  return /^[0,]+$/.test(shown) ? shown : `${v.startsWith("-") ? "−" : "+"}${shown}`;
};

export function totalText(s: Sum): string {
  if (s.total === null) return "Chưa nhập mức tăng nào.";
  if (s.covered === "100.00") return `Theo giả định của bạn, CPI chung thay đổi ${signed(s.total)}% (đủ 100% rổ hàng).`;
  return `Các nhóm đã nhập đóng góp ${signed(s.total)} điểm % vào CPI. Mới nhập ${formatDecimal(s.covered, 2)}% rổ hàng; các nhóm còn lại chưa tính, nên đây chưa phải CPI chung.`;
}

/** Đóng góp vào CPI theo nhóm hàng (MAI buổi 2.2, 19/12/2026): the owner's assumed price changes times the published weights; not stored. */
export function CpiBasket() {
  const [d, setD] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [typed, setTyped] = useState<Record<string, string>>({});
  useEffect(() => { api<Data>("macro/cpi-basket").then(setD, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const s = d ? contributions(d.nhom, typed) : null;
  return (
    <section className="surface" aria-label="Đóng góp vào CPI theo nhóm hàng">
      <h2>Đóng góp vào CPI theo nhóm hàng</h2>
      <p className="caption">Nhập mức tăng giá bạn giả định cho từng nhóm (giảm thì thêm dấu trừ) để xem nhóm đó đẩy CPI bao nhiêu.
        Mọi dòng phải so với cùng một kỳ: cùng là tháng trước, hoặc cùng là năm trước.</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && s && <>
        <div className="tablewrap"><table className="fv-table" aria-label="Quyền số và đóng góp vào CPI">
          <thead><tr><th scope="col">Nhóm hàng</th><th scope="col" className="num">Quyền số</th><th scope="col">Mức tăng giả định (%)</th>
            <th scope="col" className="num">Đóng góp (điểm %)</th></tr></thead>
          <tbody>{d.nhom.map((g) => <tr key={g.id}>
            <th scope="row">{g.ten}{g.dan_dat && <div className="caption">Theo dõi: {g.dan_dat}</div>}</th>
            <td className="num">{formatDecimal(g.quyen_so, 2)}%</td>
            <td><input aria-label={`Mức tăng giả định: ${g.ten}`} aria-invalid={s.invalid.includes(g.id)} inputMode="text" maxLength={8} size={7}
              value={typed[g.id] ?? ""} onChange={(e) => setTyped({ ...typed, [g.id]: e.target.value })} /></td>
            <td className="num">{s.rows[g.id] === undefined ? "" : signed(s.rows[g.id])}</td></tr>)}</tbody></table></div>
        {s.invalid.length > 0 && <p className="errors" role="alert">Mức tăng là số từ −100 đến 1000, tối đa hai chữ số thập phân (ví dụ 5,25). Chưa tính:{" "}
          {d.nhom.filter((g) => s.invalid.includes(g.id)).map((g) => g.ten).join("; ")}.</p>}
        <p data-testid="cpi-dong-gop" role="status"><strong>{totalText(s)}</strong></p>
        {s.total !== null && <button type="button" className="btn" onClick={() => setTyped({})}>Xóa giả định</button>}
        <p className="caption">{d.luu_y} <a href={d.link} target="_blank" rel="noreferrer">Nguồn quyền số: {d.nguon}</a>.</p>
      </>}
    </section>
  );
}
