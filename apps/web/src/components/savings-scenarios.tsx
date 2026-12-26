"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatVnd, parseMoneyInput } from "../lib/format";

type CashflowAnswer = { average: { income: string; months: string[] } | null };
type WealthAnswer = { inputs: { income: string } | null };
const SHARES = [20, 30, 40, 50], STEP = 1;
const money = (v: number) => formatVnd(String(Math.round(v)));

/** The monthly income the scenarios stand on, and where it was entered; null when neither place has one above 0. */
export function incomeFrom(cash: CashflowAnswer, typed: WealthAnswer): { income: string; source: string } | null {
  if (cash.average && Number(cash.average.income) > 0) return { income: cash.average.income, source: `trung bình ${cash.average.months.length} tháng gần nhất ở Thu chi hằng tháng` };
  return typed.inputs && Number(typed.inputs.income) > 0 ? { income: typed.inputs.income, source: "Sức khỏe tài chính" } : null;
}

/** Capital after some years when a share of the income is added at each month's end, the share raised by `step` points a year from the second; as Đường tăng trưởng. */
export function savingsValue({ capital, income, share, step, rate, years }: { capital: number; income: number; share: number; step: number; rate: number; years: number }): number {
  let v = capital;
  for (let y = 0; y < years; y++) {
    const amount = (income * Math.min(share + step * y, 100)) / 100;
    for (let m = 0; m < 12; m++) v = v * (1 + rate / 100 / 12) + amount;
  }
  return v;
}

/** How long money left alone takes to double, compounded monthly; null at 0%. */
export function doublingText(rate: number): string | null {
  if (rate <= 0) return null;
  const months = Math.ceil(Math.log(2) / Math.log(1 + rate / 100 / 12)), y = Math.floor(months / 12), m = months % 12;
  return `khoảng ${[y ? `${y} năm` : "", m ? `${m} tháng` : ""].filter(Boolean).join(" ")}`;
}

/** Nếu trích thêm thì sao (26/12/2026): what putting 20, 30, 40 or 50% of the owner's own income into investing would come to. Nothing is saved. */
export function SavingsScenarios({ capital, rate, refresh }: { capital: number; rate: number; refresh?: string }) {
  const [found, setFound] = useState<ReturnType<typeof incomeFrom> | undefined>(undefined);
  const [message, setMessage] = useState<string | null>(null);
  const [years, setYears] = useState("20");
  const [yearly, setYearly] = useState(String(rate).replace(".", ","));
  useEffect(() => {
    let live = true;
    Promise.all([api<CashflowAnswer>("cashflow"), api<WealthAnswer>("wealth-check")]).then(([c, w]) => { if (live) { setFound(incomeFrom(c, w)); setMessage(null); } },
      (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [refresh]);
  const n = Math.min(Math.max(Math.round(Number(years) || 0), 1), 50), typed = parseMoneyInput(yearly);
  const bad = typed === null || Number(typed) > 100, r = Number(typed);
  const income = found ? Number(found.income) : 0, twice = bad ? null : doublingText(r);
  const at = (share: number, step: number) => savingsValue({ capital, income, share, step, rate: r, years: n });
  return (
    <section aria-label="Nếu trích thêm thì sao">
      <h3>Nếu trích thêm thì sao</h3>
      {message && <p className="errors" role="alert">{message}</p>}
      {found === undefined && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {found === null && <p className="notice">Cần thu nhập: nhập Thu chi hằng tháng hoặc Sức khỏe tài chính.</p>}
      {found && <>
        <p className="caption">Thu nhập {formatVnd(found.income)}/tháng ({found.source}), vốn hiện có {money(capital)}.</p>
        <div className="gp-inputs">
          <label className="field">Sau số năm<input type="number" min={1} max={50} value={years} onChange={(e) => setYears(e.target.value)} /></label>
          <label className="field">Lợi suất giả định (%/năm)<input inputMode="decimal" value={yearly} onChange={(e) => setYearly(e.target.value)} /></label>
        </div>
        {bad ? <p className="errors" role="alert">Lợi suất phải là số từ 0 đến 100.</p> : <>
          <table className="fv-table" aria-label="Vốn theo tỷ lệ trích">
            <thead><tr><th>Trích</th><th className="num">Mỗi tháng</th><th className="num">Giữ nguyên, sau {n} năm</th><th className="num">Hơn mức {SHARES[0]}%</th><th className="num">Tăng {STEP} điểm mỗi năm</th></tr></thead>
            <tbody>{SHARES.map((s) => <tr key={s}><td data-label="Trích">{s}% thu nhập</td><td data-label="Mỗi tháng" className="num">{money((income * s) / 100)}</td><td data-label={`Giữ nguyên, sau ${n} năm`} className="num">{money(at(s, 0))}</td>
              <td data-label={`Hơn mức ${SHARES[0]}%`} className="num">{s === SHARES[0] ? "—" : money(at(s, 0) - at(SHARES[0], 0))}</td><td data-label={`Tăng ${STEP} điểm mỗi năm`} className="num">{money(at(s, STEP))}</td></tr>)}</tbody>
          </table>
          {twice && <p data-testid="ss-double">Với {yearly.trim()}%/năm, tiền để yên không góp thêm tăng gấp đôi sau <strong>{twice}</strong>.</p>}
          <p className="caption">Lợi suất và thu nhập là <strong>giả định</strong>, giữ nguyên suốt thời gian; chưa trừ lạm phát. Cùng công thức với Đường tăng trưởng tài sản. Không phải dự báo.</p>
        </>}
      </>}
    </section>
  );
}
