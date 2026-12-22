"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { changeText, pctText } from "./segment-note";

export type BalanceRow = { ben: "tai_san" | "nguon_von"; khoa: string; nhan: string; cap: 0 | 1 | 2; so: (number | null)[]; ty_trong: (number | null)[];
  thay_doi: (number | null)[]; thay_doi_pt: (number | null)[] };
type UseItem = { khoa: string; nhom: string; nhan: string; so: number; ty_trong: number | null };
export type UsesYear = { nam: string; so_voi: string; su_dung: UseItem[]; nguon: UseItem[]; tong_su_dung: number | null; tong_nguon: number | null;
  thieu: string[]; tong_hop: Record<string, number | null>; tong_hop_nhan?: [string, string, "dung" | "tai_tro"][];
  co_phieu_tu_von_chu?: { khop: boolean; ghi_chu: string } | null };
type View =
  | { ma: string; thieu: true; ly_do: string }
  | { ma: string; thieu: false; nguon?: string | null; nam: string[]; dong: BalanceRow[]; lech: { nam: string; so: number }[]; ghi_chu: string;
      nguon_su_dung?: UsesYear[]; ghi_chu_nguon_su_dung?: string };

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

const SUMMARY: [string, string, "dung" | "tai_tro"][] = [["von_luu_dong", "vốn lưu động", "dung"], ["cong_suat", "tài sản dài hạn", "dung"],
  ["no_vay", "nợ vay", "tai_tro"], ["chiem_dung", "chiếm dụng (phải trả người bán, người mua trả trước)", "tai_tro"],
  ["loi_nhuan_giu_lai", "lợi nhuận giữ lại", "tai_tro"], ["gop_von", "góp vốn và thặng dư", "tai_tro"]];
const signed = (v: number) => `${v > 0 ? "+" : ""}${billionText(v)}`;

/** The year's changes in a line: what the money went to, then where it came from (a part not read is left out, said as missing). */
export function summaryText(y: UsesYear): string {
  const names = y.tong_hop_nhan ?? SUMMARY;  // a bank's names come with its figures (21/12/2026)
  const part = (group: "dung" | "tai_tro") => names.filter(([k, , g]) => g === group && y.tong_hop[k] != null)
    .map(([k, n]) => `${n} ${signed(y.tong_hop[k] as number)} tỷ`).join(", ");
  const missing = names.filter(([k]) => y.tong_hop[k] == null).map(([, n]) => n);
  return `${y.nam} so với ${y.so_voi}: ${part("dung")}; tài trợ: ${part("tai_tro")}`
    + (missing.length ? `; thiếu số: ${missing.join(", ")}` : "") + ".";
}

/** Bảng cân đối rút gọn (21/12/2026): the four blocks of the lesson year by year, share of total assets and change on the year before. */
export function BalanceSummary({ symbol }: { symbol: string }) {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<View>(`balance-sheet/${symbol}`).then(setView, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, [symbol]);
  return (
    <section className="surface" aria-label="Bảng cân đối rút gọn">
      <h2>Bảng cân đối rút gọn</h2>
      <p className="caption">Doanh nghiệp thường: tài sản ngắn hạn (vốn lưu động, phục vụ vận hành) và tài sản dài hạn (công suất, do đầu tư CAPEX), được tài trợ bằng nợ phải trả và
        vốn chủ; số cuối năm VNDirect, tỷ đồng. Dưới mỗi số: tỷ trọng trên tổng tài sản và thay đổi so với cuối năm trước. Dòng “khác” là phần còn lại của
        khối, để trống khi thiếu một dòng con. Ngân hàng theo mẫu riêng (TT49): tài sản sinh lãi và tiền gửi, vốn liên ngân hàng phía sau; công ty chứng khoán theo mẫu TT334: tài sản
        tài chính FVTPL, HTM, AFS, cho vay ký quỹ và vay phía sau.</p>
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
          {(view.nguon_su_dung ?? []).length > 0 && <h3>Nguồn và sử dụng vốn</h3>}
          {(view.nguon_su_dung ?? []).slice().reverse().map((y) => (
            <div key={y.nam} data-testid="sources-uses">
              <p><strong>{summaryText(y)}</strong></p>
              <table>
                <thead><tr><th>Tiền đi đâu (sử dụng)</th><th>tỷ</th><th>Tiền từ đâu (nguồn)</th><th>tỷ</th></tr></thead>
                <tbody>{Array.from({ length: Math.max(y.su_dung.length, y.nguon.length) }, (_, i) => (
                  <tr key={i}>
                    <td>{y.su_dung[i]?.nhan ?? ""}</td><td>{y.su_dung[i] ? `${billionText(y.su_dung[i].so)} (${pctText(y.su_dung[i].ty_trong)})` : ""}</td>
                    <td>{y.nguon[i]?.nhan ?? ""}</td><td>{y.nguon[i] ? `${billionText(y.nguon[i].so)} (${pctText(y.nguon[i].ty_trong)})` : ""}</td>
                  </tr>
                ))}
                {y.tong_su_dung !== null && y.tong_nguon !== null && (
                  <tr><th scope="row">Tổng</th><td>{billionText(y.tong_su_dung)}</td><th scope="row">Tổng</th><td>{billionText(y.tong_nguon)}</td></tr>
                )}</tbody>
              </table>
              {y.thieu.length > 0 && <p className="caption">Thiếu số ở một trong hai năm, không tính tổng: {y.thieu.join(", ")}.</p>}
              {y.co_phieu_tu_von_chu && <p className="caption" data-testid="shares-from-equity">{y.co_phieu_tu_von_chu.ghi_chu}</p>}
            </div>
          ))}
          {view.ghi_chu_nguon_su_dung && (view.nguon_su_dung ?? []).length > 0 && <p className="caption">{view.ghi_chu_nguon_su_dung}</p>}
        </div>
      )}
    </section>
  );
}
