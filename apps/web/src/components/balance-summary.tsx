"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { changeText, pctText } from "./segment-note";

export type BalanceRow = { ben: "tai_san" | "nguon_von"; khoa: string; nhan: string; cap: 0 | 1 | 2; so: (number | null)[]; ty_trong: (number | null)[];
  thay_doi: (number | null)[]; thay_doi_pt: (number | null)[] };
type View =
  | { ma: string; thieu: true; ly_do: string }
  | { ma: string; thieu: false; nguon?: string | null; nam: string[]; dong: BalanceRow[]; lech: { nam: string; so: number }[]; ghi_chu: string };

const billions = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 0 });
const smallBillions = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

/** Đồng shown as tỷ đồng: whole tỷ, one decimal below 10 tỷ so a small line does not read as nothing. */
export function billionText(v: number | null): string {
  if (v === null) return "—";
  const b = v / 1e9;
  return Math.abs(b) < 10 && b !== 0 ? smallBillions.format(b) : billions.format(b);
}

export function gapText(lech: { nam: string; so: number }[]): string | null {
  if (!lech.length) return null;
  return `Số nguồn không cân (tổng tài sản − tổng nguồn vốn), giữ nguyên không sửa: ${lech.map((g) => `năm ${g.nam} lệch ${billionText(g.so)} tỷ`).join("; ")}.`;
}

/** Bảng cân đối rút gọn (21/12/2026): the four blocks of the lesson year by year, share of total assets and change on the year before. */
export function BalanceSummary({ symbol }: { symbol: string }) {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<View>(`balance-sheet/${symbol}`).then(setView, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, [symbol]);
  return (
    <section className="surface" aria-label="Bảng cân đối rút gọn">
      <h2>Bảng cân đối rút gọn</h2>
      <p className="caption">Tài sản ngắn hạn (vốn lưu động, phục vụ vận hành) và tài sản dài hạn (công suất, do đầu tư CAPEX), được tài trợ bằng nợ phải trả và
        vốn chủ; số cuối năm VNDirect, tỷ đồng. Dưới mỗi số: tỷ trọng trên tổng tài sản và thay đổi so với cuối năm trước. Dòng "khác" là phần còn lại của
        khối, để trống khi thiếu một dòng con.</p>
      {error && <p className="muted">{error}</p>}
      {view?.thieu && <p className="muted">{view.ly_do}</p>}
      {view && !view.thieu && (
        <div className="table-wrap" data-testid="balance-summary">
          <table>
            <thead><tr><th></th>{view.nam.map((y) => <th key={y}>{y}</th>)}</tr></thead>
            <tbody>
              {view.dong.map((r) => (
                <tr key={r.khoa}>
                  <th scope="row" style={{ paddingLeft: r.cap === 2 ? "1.5em" : undefined }}>{r.cap === 2 ? r.nhan : <strong>{r.nhan}</strong>}</th>
                  {r.so.map((v, k) => (
                    <td key={k}>{billionText(v)}
                      {v !== null && <><br /><span className="caption">{pctText(r.ty_trong[k])} · {changeText(r.thay_doi_pt[k])}</span></>}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          {gapText(view.lech) && <p className="caption">{gapText(view.lech)}</p>}
          <p className="caption">{view.ghi_chu}</p>
        </div>
      )}
    </section>
  );
}
