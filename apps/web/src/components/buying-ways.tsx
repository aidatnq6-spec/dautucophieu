"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio, parseMoneyInput } from "../lib/format";

type WayId = "lump" | "monthly" | "dip";
export type Way = { way: WayId; median: string; worst: string; worst_from: string; best: string; best_from: string; lost: number; lowest: string; won: number };
export type BuyingWaysView = { years: number; drop: number; from: string | null; to: string | null; reason: string | null; missing: string | null; periods: number; separate?: number; with_dip?: number;
  first?: string; last?: string; ways: Way[]; left_out: number; rate: string | null; rates: { from: number; to: number; low: string; high: string } | null; today_rate: string | null };

const my = (key: string) => `${key.slice(5, 7)}/${key.slice(0, 4)}`;
const signed = (v: string) => (Number(v) > 0 ? `+${formatRatio(v, 1)}` : formatRatio(v, 1));
const tone = (v: string) => (Number(v) > 0 ? "positive" : Number(v) < 0 ? "negative" : "");
export const wayName = (id: WayId, drop: number) => ({ lump: "Mua một lần", monthly: "Mua đều", dip: `Mua đều, gấp đôi khi giảm ${drop}%` })[id];

export function reasonText(v: BuyingWaysView): string | null {
  switch (v.reason) {
    case null: return null;
    case "no_rates": return `Chưa có kỳ ${v.years} năm nào đủ lãi tiền gửi từng năm; hãy nhập lãi của tiền chưa mua.`;
    case "index_gap": return `Kho VN-Index thiếu tháng ${my(v.missing!)} nên chưa tính.`;
    case "too_short": return `Kho VN-Index từ ${my(v.from!)} đến ${my(v.to!)} chưa đủ cho kỳ ${v.years} năm.`;
    default: return "Chưa có lịch sử VN-Index.";
  }
}

/** Where the waiting money's interest came from, and what that left out. */
export function rateText(v: BuyingWaysView): string {
  const n = (x: string) => formatDecimal(x, 2);
  if (v.rate !== null) return `Tiền chưa mua hưởng ${v.rate.replace(".", ",")}%/năm (bạn nhập) cho mọi thời kỳ; lãi thời đó có thể khác nhiều.`;
  const r = v.rates!;
  const gone = v.left_out ? ` Nguồn chưa có đủ lãi cho ${v.left_out} kỳ nên không tính các kỳ đó${v.today_rate ? `; nhập ${v.today_rate.replace(".", ",")} (lãi 12 tháng hiện tại) hoặc mức khác nếu muốn gồm cả` : ""}.` : "";
  return `Tiền chưa mua hưởng lãi tiền gửi 12 tháng của chính năm đó, từ ${n(r.low)}% đến ${n(r.high)}%/năm (${r.from}–${r.to}, số của Ngân hàng Nhà nước do Ngân hàng Phát triển châu Á công bố; mức cuối năm, riêng 2000–2010 là ước tính của nguồn).${gone}`;
}

/** The way with the best middle result and the way whose worst case was mildest: two different questions, both answered. */
export function leadText(v: BuyingWaysView): string {
  const by = (key: "median" | "worst") => [...v.ways].sort((a, b) => Number(b[key]) - Number(a[key]))[0];
  const usual = by("median"), safe = by("worst");
  const name = (w: Way) => wayName(w.way, v.drop);
  return usual.way === safe.way
    ? `${name(usual)} có mức lãi giữa cao nhất (${signed(usual.median)} sau ${v.years} năm) và lần tệ nhất cũng nhẹ nhất (${signed(safe.worst)}).`
    : `${name(usual)} có mức lãi giữa cao nhất (${signed(usual.median)} sau ${v.years} năm), nhưng lần tệ nhất là ${signed(usual.worst)}; ${name(safe).replace(/^M/, "m")} có lần tệ nhất nhẹ nhất (${signed(safe.worst)}).`;
}

export function readWaitingRate(raw: string): { ok: string } | { error: string } {
  if (!raw.trim()) return { ok: "years" };
  const v = parseMoneyInput(raw);
  return v === null || Number(v) > 30 || (v.split(".")[1] ?? "").length > 2 ? { error: "Lãi của tiền chưa mua: nhập số từ 0 đến 30, tối đa 2 chữ số thập phân, hoặc để trống." } : { ok: v };
}

/** Mua một lần, mua đều hay mua thêm khi giảm sâu (26/12/2026): the same money into VN-Index in three ways, from every past month. */
export function BuyingWays() {
  const [years, setYears] = useState(5);
  const [drop, setDrop] = useState(20);
  const [typed, setTyped] = useState("");
  const [rate, setRate] = useState("years");
  const [loaded, setLoaded] = useState<{ key: string; view: BuyingWaysView } | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const key = `${years}/${drop}/${rate}`;
  useEffect(() => {
    let live = true;
    api<BuyingWaysView>(`history-stats/buying/${key}`).then((view) => { if (live) { setLoaded({ key, view }); setMessage(null); } },
      (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [key]);
  const v = loaded?.key === key ? loaded.view : null;  // figures of another choice are never shown under this one
  const why = v && reasonText(v);
  return (
    <section className="surface" aria-label="Mua một lần, mua đều hay mua thêm khi giảm sâu">
      <h2>Mua một lần, mua đều hay mua thêm khi giảm sâu?</h2>
      <p className="caption">Cùng một số tiền bỏ vào VN-Index theo ba cách, thử từ mọi tháng trong quá khứ: mua hết ngay tháng đầu; chia đều mỗi tháng một phần cho đến hết kỳ; hoặc chia
        đều nhưng tháng nào VN-Index thấp hơn mức cao nhất 12 tháng ít nhất {drop}% thì mua hai phần. Tiền chưa mua nằm ở tiền gửi và có lãi.</p>
      <div className="chips" role="radiogroup" aria-label="Số năm của mỗi kỳ">
        {[3, 5, 10].map((y) => <button key={y} type="button" role="radio" aria-checked={years === y} className={`chip${years === y ? " on" : ""}`} onClick={() => setYears(y)}>{y} năm</button>)}
      </div>
      <div className="chips" role="radiogroup" aria-label="Mức giảm để mua thêm">
        {[10, 20, 30].map((d) => <button key={d} type="button" role="radio" aria-checked={drop === d} className={`chip${drop === d ? " on" : ""}`} onClick={() => setDrop(d)}>Giảm {d}%</button>)}
      </div>
      <form className="eb-form" onSubmit={(e) => { e.preventDefault(); const r = readWaitingRate(typed); if ("error" in r) setMessage(r.error); else { setMessage(null); setRate(r.ok); } }}>
        <label className="field">Lãi của tiền chưa mua (%/năm)<input inputMode="decimal" value={typed} placeholder="trống = lãi thật của từng năm" onChange={(e) => setTyped(e.target.value)} /></label>
        <div className="actions"><button type="submit" className="btn">Tính lại</button></div>
      </form>
      {message && <p className="errors" role="alert">{message}</p>}
      {!v && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {why && <p className="notice">{why}</p>}
      {v && !why && <>
        <p data-testid="bw-lead"><strong>{leadText(v)}</strong></p>
        <table className="fv-table" aria-label="Kết quả ba cách mua VN-Index">
          <thead><tr><th>Cách mua</th><th className="num">Lãi giữa</th><th className="num">Lần tệ nhất</th><th className="num">Lần tốt nhất</th><th className="num">Số kỳ lỗ</th>
            <th className="num">Thấp nhất trên đường</th><th className="num">Số kỳ đứng đầu</th></tr></thead>
          <tbody>{v.ways.map((w) => <tr key={w.way}><td data-label="Cách mua">{wayName(w.way, v.drop)}</td>
            <td data-label="Lãi giữa" className={`num ${tone(w.median)}`}>{signed(w.median)}</td>
            <td data-label="Lần tệ nhất" className={`num ${tone(w.worst)}`}>{signed(w.worst)}<div className="caption">từ {my(w.worst_from)}</div></td>
            <td data-label="Lần tốt nhất" className={`num ${tone(w.best)}`}>{signed(w.best)}<div className="caption">từ {my(w.best_from)}</div></td>
            <td data-label="Số kỳ lỗ" className="num">{w.lost}/{v.periods}</td><td data-label="Thấp nhất trên đường" className={`num ${tone(w.lowest)}`}>{signed(w.lowest)}</td>
            <td data-label="Số kỳ đứng đầu" className="num">{w.won}/{v.periods}</td></tr>)}</tbody>
        </table>
        <p className="caption">{v.periods} kỳ {v.years} năm, bắt đầu từ {my(v.first!)} đến {my(v.last!)}; các kỳ gối lên nhau nên chỉ có khoảng {v.separate} kỳ thật sự tách rời.
          {" "}{v.with_dip} kỳ có ít nhất một tháng mua hai phần. Lãi giữa: một nửa số kỳ tốt hơn, một nửa kém hơn. Kỳ có hai cách bằng nhau thì cả hai cùng được tính đứng đầu.</p>
        <p className="caption">{rateText(v)} Mọi mức lãi tính trên tổng số tiền, theo giá VN-Index cuối tháng, chưa gồm cổ tức, phí và thuế. Những năm đầu VN-Index chỉ có vài mã. Kết quả quá khứ, không
          phải dự báo hay khuyến nghị.</p>
      </>}
    </section>
  );
}
