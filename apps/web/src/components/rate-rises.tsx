"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type When = "before" | "same" | "after";
export type Spell = { start: number; peak: number; years: number; low: string; high: string; rise: string; open: boolean;
  index: { date: string; close: string; high_date: string; fall: string; when: When | null } | null };
type Moved = { date: string; value: string; since: string; then: string; change: string } | null;
export type RateRisesView = { spells: Spell[]; from: number | null; to: number | null; now: Record<"deposit_12m" | "vn_interbank_1m" | "vn10y", Moved>; refinancing: { value: string; applied: string } | null };

const NOW = { deposit_12m: "Lãi tiền gửi 12 tháng (bảng lãi suất ngân hàng)", vn_interbank_1m: "Lãi suất liên ngân hàng 1 tháng", vn10y: "Lợi suất trái phiếu Chính phủ 10 năm" } as const;
const WHEN: Record<When, string> = { before: "trước năm lãi cao nhất", same: "trong năm lãi cao nhất", after: "sau năm lãi cao nhất" };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const pct = (v: string) => `${formatDecimal(v, 2)}%`;

/** How long rates rose and where the bottoms fell, counted from the finished rises only. */
export function risesLead(spells: Spell[]): string | null {
  const done = spells.filter((s) => !s.open);
  if (!done.length) return null;
  const longest = done.reduce((a, b) => (b.years > a.years ? b : a));
  const long = `Trong ${done.length} đợt tăng đã xong, đợt dài nhất kéo ${longest.years} năm (cuối ${longest.start} đến cuối ${longest.peak}).`;
  const timed = done.filter((s) => s.index), n = (w: When) => timed.filter((s) => s.index!.when === w).length;
  if (!timed.length) return long;
  const parts = ([["before", "đến trước"], ["same", "rơi vào"], ["after", "đến sau"]] as [When, string][]).filter(([w]) => n(w)).map(([w, verb]) => `${n(w)} lần ${verb}`);
  return `${long} Đáy của VN-Index ${parts.join(", ")} năm lãi suất cao nhất.`;
}

/** Lãi suất đạt đỉnh và chứng khoán tạo đáy (26/12/2026): past runs of rising deposit rates beside VN-Index's bottoms, and today's rates. */
export function RateRises() {
  const [v, setV] = useState<RateRisesView | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<RateRisesView>("macro/rate-rises").then((r) => { if (live) setV(r); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const lead = v && risesLead(v.spells);
  return (
    <section className="surface" aria-label="Lãi suất đạt đỉnh và chứng khoán tạo đáy">
      <h2>Lãi suất đạt đỉnh và chứng khoán tạo đáy</h2>
      <p className="caption">Các đợt lãi tiền gửi 12 tháng tăng trong quá khứ kéo dài bao lâu, và lần giảm sâu nhất của VN-Index quanh mỗi đợt chạm đáy khi nào.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!v && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {v && v.spells.length === 0 && <p className="notice">Kho chưa có đợt tăng lãi suất nào để xem.</p>}
      {v && v.spells.length > 0 && <>
        {lead && <p data-testid="rr-lead"><strong>{lead}</strong></p>}
        <table className="fv-table" aria-label="Các đợt lãi suất tăng">
          <thead><tr><th>Đợt tăng (cuối năm)</th><th className="num">Lãi suất</th><th className="num">Kéo dài</th><th className="num">Đáy VN-Index</th><th className="num">Giảm từ đỉnh</th><th>Đáy so với lãi suất</th></tr></thead>
          <tbody>{v.spells.map((s) => <tr key={s.start}><td data-label="Đợt tăng (cuối năm)">{s.start}–{s.peak}{s.open && <div className="caption">số mới nhất, chưa biết đã xong chưa</div>}</td>
            <td data-label="Lãi suất" className="num">{pct(s.low)} → {pct(s.high)}<div className="caption">+{formatDecimal(s.rise, 2)} điểm %</div></td><td data-label="Kéo dài" className="num">{s.years} năm</td>
            <td data-label="Đáy VN-Index" className="num">{s.index ? <>{dmy(s.index.date)}<div className="caption">{formatDecimal(s.index.close, 0)} điểm</div></> : "thiếu"}</td>
            <td data-label="Giảm từ đỉnh" className="num negative">{s.index ? <>{formatRatio(s.index.fall, 1)}<div className="caption">đỉnh {dmy(s.index.high_date)}</div></> : ""}</td>
            <td data-label="Đáy so với lãi suất">{s.index ? (s.index.when ? WHEN[s.index.when] : "chưa biết") : ""}</td></tr>)}</tbody>
        </table>
        <p className="caption">Lãi tiền gửi 12 tháng của Ngân hàng Nhà nước, do Ngân hàng Phát triển châu Á công bố, {v.from}–{v.to}; riêng 2000–2010 là ước tính của nguồn. Đáy tìm từ cuối năm bắt đầu tăng đến hết năm sau năm lãi
          cao nhất. <strong>Chỉ có số cuối năm và rất ít đợt</strong>, nên không đo được chứng khoán đi trước lãi suất mấy quý; đáy còn có lý do khác, như dịch năm 2020.</p>
      </>}
      {v && <>
        <h3>Lãi suất hiện nay</h3>
        <ul className="perf-bench">
          {(Object.keys(NOW) as (keyof typeof NOW)[]).map((k) => { const m = v.now[k]; return <li key={k}>{NOW[k]}: {m ? <><strong>{pct(m.value)}</strong> ({dmy(m.date)}{m.since !== m.date && <>; {Number(m.change) === 0 ? "bằng"
            : `${Number(m.change) > 0 ? "cao hơn" : "thấp hơn"} ${formatDecimal(m.change.replace("-", ""), 2)} điểm % so với`} {dmy(m.since)}</>})</> : "chưa có số"}</li>; })}
          <li>Lãi suất tái cấp vốn của Ngân hàng Nhà nước: {v.refinancing ? <><strong>{pct(v.refinancing.value)}</strong> (áp dụng từ {dmy(v.refinancing.applied)})</> : "chưa có số"}</li>
        </ul>
        <p className="caption">Các số này đo khác với chuỗi cuối năm ở trên nên không nối vào nhau. Ngày so sánh là ngày đầu tiên có trong kho. Không phải dự báo hay khuyến nghị.</p>
      </>}
    </section>
  );
}
