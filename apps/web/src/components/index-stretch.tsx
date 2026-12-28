"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Spell = { from: string; to: string; open: boolean; months: number; change: number; after3: number | null; after12: number | null };
type Side = { n: number; median: number | null; rose: number | null };
export type Stretch = { since: string; month: string; now: number; line: number; spells: Spell[]; count: number; longest: number | null; hot: Side; usual: Side };
type View = { reason: "no_index" } | ({ reason: null } & Stretch);

const my = (month: string) => month.split("-").reverse().join("/");
const signed = (v: number) => (v > 0 ? `+${formatRatio(String(v), 1)}` : formatRatio(String(v), 1));
const tone = (v: number) => (v > 0 ? "positive" : v < 0 ? "negative" : "");

export function stretchNow(d: Stretch): string {
  const last = d.spells.at(-1), now = `Hết tháng ${my(d.month)}, Stochastic tháng của VN-Index là ${formatDecimal(String(d.now), 1)}`;
  return last?.open ? `${now}, trong vùng từ ${d.line} đã ${last.months} tháng.` : `${now}, ngoài vùng từ ${d.line}.`;
}
/** The lesson's "out of room", against what happened. */
export function stretchTexts(d: Stretch): string[] {
  if (!d.spells.length || d.longest === null) return ["Chưa có đợt nào."];
  const known = d.spells.filter((s) => s.after12 !== null), rose = known.filter((s) => s.after12! > 0).length;
  const out = [`Bài nói từ ${d.line} là hết dư địa tăng: thực tế ${d.count} đợt kéo dài đến ${d.longest} tháng, VN-Index cao hơn trong ${d.spells.filter((s) => s.change > 0).length} đợt.`];
  if (known.length) out.push(`12 tháng sau tháng đầu của đợt, VN-Index cao hơn ở ${rose}/${known.length} đợt.`);
  if (d.hot.median !== null && d.usual.median !== null) out.push(`3 tháng sau một tháng như vậy: mức đứng giữa ${signed(d.hot.median)}, ${formatRatio(String(d.hot.rose), 0)} số lần cao hơn (${d.hot.n} tháng); mọi tháng: ${signed(d.usual.median)}, ${formatRatio(String(d.usual.rose), 0)}.`);
  return out;
}
const Cell = ({ label, v }: { label: string; v: number | null }) => <td data-label={label} className={`num ${v === null ? "muted" : tone(v)}`}>{v === null ? "chưa tới" : signed(v)}</td>;

/** Các đợt Stochastic tháng của VN-Index từ 85 (DHE cao cấp, Bài 03, 28/12/2026): never a forecast. */
export function IndexStretch() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("history-stats/stretch").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const v = view && view.reason === null ? view : null;
  return (
    <section className="surface" aria-label="Các đợt Stochastic tháng cao của VN-Index">
      <h2>Các đợt Stochastic tháng cao của VN-Index</h2>
      <p className="caption">Stochastic cho biết giá đang ở đâu trong khoảng thấp nhất đến cao nhất của 14 tháng: 100 là ngay đỉnh, 0 là ngay đáy. Bài học coi vùng cao là đã hết dư địa tăng.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {view?.reason === "no_index" && <p className="notice">Chưa có đủ lịch sử VN-Index.</p>}
      {v && <>
        <p data-testid="is-now"><strong>{stretchNow(v)}</strong></p>
        <ul data-testid="is-texts">{stretchTexts(v).map((t) => <li key={t}>{t}</li>)}</ul>
        {v.spells.length > 0 && <details>
          <summary>Xem {v.spells.length} đợt</summary>
          <table className="fv-table" aria-label="Các đợt Stochastic tháng cao">
            <thead><tr><th>Đợt</th><th className="num">Số tháng</th><th className="num">Trong đợt</th><th className="num">3 tháng sau tháng đầu</th><th className="num">12 tháng sau tháng đầu</th></tr></thead>
            <tbody>{[...v.spells].reverse().map((s) => <tr key={s.from}><td data-label="Đợt">{my(s.from)} đến {s.open ? "nay" : my(s.to)}</td>
              <td data-label="Số tháng" className="num">{s.months}</td>
              <Cell label="Trong đợt" v={s.change} /><Cell label="3 tháng sau tháng đầu" v={s.after3} /><Cell label="12 tháng sau tháng đầu" v={s.after12} /></tr>)}</tbody>
          </table>
        </details>}
        <p className="caption">Từ tháng {my(v.since)}, tính trên giá đóng cửa ngày vì kho chưa có giá cao, thấp của VN-Index trước 2016; trung bình 3 tháng, chỉ tính tháng đã xong. &quot;Trong đợt&quot; là từ hết tháng đầu đến hết tháng cuối.
          Ít đợt nên đây là mô tả quá khứ, không phải dự báo. VN-Index chưa tính cổ tức.</p>
      </>}
    </section>
  );
}
