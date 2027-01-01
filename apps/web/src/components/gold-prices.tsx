"use client";
import { useEffect, useRef, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatRatio, formatVnd } from "../lib/format";

export type Day = [string, string, string | null];
type Before = { date: string; buy: string } | null;
type Row = { kind: string; shop: string; buy: string; sell: string | null; spread: string | null; spread_ratio: string | null; as_of: string; before: Before };
type Wait = { days: number; bought: number; recovered: number; apart: number; median: string | null };
type View = { rows: Row[]; series: { kind: string; days: Day[] }[]; break_even?: Wait[] };

const H = 220, LEFT = 44, RIGHT = 10, TOP = 10, BOTTOM = 22;
const GAP_DAYS = 7;  // longer without a price: the line breaks
const WINDOWS = [[7, "7 ngày"], [30, "30 ngày"], [365, "1 năm"], [null, "Tất cả"]] as const;
const dmy = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const at = (iso: string) => Date.parse(iso) / 86_400_000;
const million = (v: number) => (v / 1e6).toLocaleString("vi-VN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** The days no more than `span` days before the last one kept; null: all. */
export function inWindow(days: Day[], span: number | null): Day[] {
  if (span === null || !days.length) return days;
  const from = at(days[days.length - 1][0]) - span;
  return days.filter((d) => at(d[0]) >= from);
}

/** Runs of days with that price (1 buying, 2 selling), split where there is none or more than a week was not read. */
export function segments(days: Day[], side: 1 | 2): Day[][] {
  const out: Day[][] = [];
  let open: Day[] | null = null;
  for (const d of days) {
    if (d[side] === null) { open = null; continue; }
    if (!open || at(d[0]) - at(open[open.length - 1][0]) > GAP_DAYS) out.push(open = []);
    open.push(d);
  }
  return out;
}

/** The change of the buying price, always with the day it is compared with: the day kept before may not be yesterday. */
export function changeText(before: Before): string {
  if (!before) return "chưa có ngày trước để so";
  const v = Number(before.buy);
  return `${v === 0 ? "không đổi" : `${v > 0 ? "+" : "−"}${formatVnd(String(Math.abs(v)))}`} so với ${dmy(before.date)}`;
}

/** Buying and selling price by day, on real dates. */
export function GoldChart({ days }: { days: Day[] }) {
  const [W, setW] = useState(640);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const measure = () => setW(Math.max(240, Math.round(el.clientWidth)));
    measure();
    const seen = new ResizeObserver(measure);
    seen.observe(el);
    return () => seen.disconnect();
  }, []);
  return <div ref={box}><Lines days={days} W={W} /></div>;
}

function Lines({ days, W }: { days: Day[]; W: number }) {
  if (days.length < 2) return <p className="muted">{days.length ? `Mới có một ngày (${dmy(days[0][0])}): biểu đồ hiện từ ngày thứ hai.` : "Chưa có ngày nào."}</p>;
  const values = days.flatMap((d) => [d[1], d[2]]).filter((v): v is string => v !== null).map(Number);
  const lo = Math.min(...values), hi = Math.max(...values), room = (hi - lo || hi * 0.01) * 0.06;
  const first = at(days[0][0]), last = at(days[days.length - 1][0]);
  const x = (iso: string) => LEFT + ((at(iso) - first) / (last - first)) * (W - LEFT - RIGHT);
  const y = (v: number) => TOP + (1 - (v - lo + room) / (hi - lo + 2 * room)) * (H - TOP - BOTTOM);
  const path = (side: 1 | 2) => segments(days, side).map((s) => s.map((d, i) => `${i ? "L" : "M"}${x(d[0]).toFixed(1)},${y(Number(d[side])).toFixed(1)}`).join("")).join("");
  const dots = days.length <= 60;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="gold-chart" role="img" aria-label={`Giá mua vào và bán ra từ ${dmy(days[0][0])} đến ${dmy(days[days.length - 1][0])}`}>
      {[lo, (lo + hi) / 2, hi].map((v, i) => <g key={i}><line x1={LEFT} x2={W - RIGHT} y1={y(v)} y2={y(v)} className="gold-grid" />
        <text x={LEFT - 6} y={y(v) + 4} textAnchor="end" className="sg-axis">{million(v)}</text></g>)}
      {([[2, "gold-sell", "Bán ra"], [1, "gold-buy", "Mua vào"]] as const).map(([side, name, word]) => <g key={name} className={name}>
        <path d={path(side)} />
        {days.filter((d) => d[side] !== null && (dots || segments(days, side).some((s) => s.length === 1 && s[0] === d)))
          .map((d) => <circle key={d[0]} cx={x(d[0])} cy={y(Number(d[side]))} r={3}><title>{`${word} ${formatVnd(d[side]!)} ngày ${dmy(d[0])}`}</title></circle>)}
      </g>)}
      <text x={LEFT} y={H - 5} className="sg-axis">{dmy(days[0][0])}</text>
      <text x={W - RIGHT} y={H - 5} textAnchor="end" className="sg-axis">{dmy(days[days.length - 1][0])}</text>
    </svg>
  );
}

function Extremes({ days }: { days: Day[] }) {
  if (days.length < 2) return null;
  const by = [...days].sort((a, b) => Number(a[1]) - Number(b[1])), low = by[0], high = by[by.length - 1];
  return <p className="caption">Giá mua vào trong khoảng này: thấp nhất {formatVnd(low[1])} ({dmy(low[0])}), cao nhất {formatVnd(high[1])} ({dmy(high[0])}).
    {days.some((d) => d[2] === null) && " Ngày chưa lưu giá bán ra thì chỉ có đường mua vào."}</p>;
}

/** Giữ bao lâu thì hòa vốn: past purchases of SJC bars, at the shop's selling price and back at its buying price. */
export function BreakEven({ waits, since }: { waits: Wait[]; since: string }) {
  return <>
    <h3>Giữ bao lâu thì hòa vốn chênh lệch mua bán</h3>
    <p className="caption">Mua vàng miếng SJC ở giá bán ra mỗi ngày từ {dmy(since)}, rồi bán lại ở giá mua vào đúng chừng đó ngày sau. Ngày mua liền nhau có khoảng giữ
      gối lên nhau, nên cột cuối ghi số khoảng không chồng lấn; dưới 5 khoảng là rất ít bằng chứng. Mô tả quá khứ, không phải dự báo.</p>
    <table className="fv-table" aria-label="Giữ vàng bao lâu thì hòa vốn">
      <thead><tr><th>Giữ</th><th className="num">Số ngày mua</th><th className="num">Đã hòa vốn</th><th className="num">Lãi/lỗ trung vị</th><th className="num">Không chồng lấn</th></tr></thead>
      <tbody>{waits.map((w) => <tr key={w.days}>
        <td data-label="Giữ">{w.days} ngày</td><td className="num" data-label="Số ngày mua">{w.bought}</td>
        <td className="num" data-label="Đã hòa vốn">{w.bought ? formatRatio((w.recovered / w.bought).toFixed(2), 0) : "—"}</td>
        <td className="num" data-label="Lãi/lỗ trung vị">{w.median === null ? "—" : formatRatio(w.median)}</td>
        <td className="num" data-label="Không chồng lấn">{w.apart}{w.apart < 5 ? " (rất ít)" : ""}</td></tr>)}</tbody>
    </table>
  </>;
}

/** Giá vàng theo ngày: every kind's buying and selling price now, and one kind's days. */
export function GoldPrices() {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [picked, setPicked] = useState<string | null>(null);
  const [span, setSpan] = useState<number | null>(30);
  useEffect(() => {
    let live = true;
    api<View>("macro/gold-prices").then((v) => { if (live) setView(v); }, (e) => { if (live) setError(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const series = view?.series.find((s) => s.kind === picked) ?? view?.series[0];
  const days = series ? inWindow(series.days, span) : [];
  return (
    <section className="surface" aria-label="Giá vàng theo ngày">
      <h2>Giá vàng theo ngày</h2>
      <p className="caption">Mua vào là số tiền tiệm trả khi bạn bán, bán ra là số bạn trả khi mua, đồng/chỉ. Vừa mua xong bán lại ngay thì mất đúng phần chênh lệch.
        Giá đọc vài lượt mỗi ngày từ trang Phú Quý và Ngọc Thịnh, chỉ để tham khảo; tiệm giao dịch theo bảng giá tại cửa hàng.</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!view && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && !view.rows.length && !view.series.length && <p className="muted">Chưa có giá: lượt chạy theo lịch sẽ tải.</p>}
      {series && <>
        <div className="formgrid">
          <label className="field">Loại vàng<select value={series.kind} onChange={(e) => setPicked(e.target.value)}>
            {view!.series.map((s) => <option key={s.kind} value={s.kind}>{s.kind}</option>)}</select></label>
          <div className="field">Khoảng thời gian<div className="chips" role="radiogroup" aria-label="Khoảng thời gian của giá vàng">
            {WINDOWS.map(([n, word]) => <button key={word} type="button" role="radio" aria-checked={span === n} className={`chip${span === n ? " on" : ""}`} onClick={() => setSpan(n)}>{word}</button>)}
          </div></div>
        </div>
        <GoldChart days={days} />
        <p className="caption gp-legend"><span className="gold-buy">● Mua vào</span> <span className="gold-sell">● Bán ra</span> · triệu đồng/chỉ · có từ {dmy(series.days[0][0])}, {series.days.length} ngày</p>
        <Extremes days={days} />
      </>}
      {!!view?.rows.length && <table className="fv-table" aria-label="Giá vàng mới nhất theo loại">
        <thead><tr><th>Loại vàng</th><th className="num">Mua vào</th><th className="num">Bán ra</th><th className="num">Chênh lệch / mua vào</th><th>Mua vào thay đổi</th><th>Lúc</th></tr></thead>
        <tbody>{view.rows.map((r) => <tr key={r.kind}>
          <td data-label="Loại vàng">{r.kind}{r.kind.startsWith(r.shop) ? "" : <span className="caption"> · {r.shop}</span>}</td>
          <td className="num" data-label="Mua vào">{formatVnd(r.buy)}</td>
          <td className="num" data-label="Bán ra">{r.sell === null ? <span className="muted">không bán ra</span> : formatVnd(r.sell)}</td>
          <td className="num" data-label="Chênh lệch / mua vào">{r.spread === null ? "—" : `${formatVnd(r.spread)} (${formatRatio(r.spread_ratio)})`}</td>
          <td data-label="Mua vào thay đổi" className="caption">{changeText(r.before)}</td>
          <td data-label="Lúc" className="caption">{r.as_of.slice(11, 16)} {dmy(r.as_of)}</td>
        </tr>)}</tbody>
      </table>}
      {!!view?.break_even?.length && <BreakEven waits={view.break_even} since={view.series[0].days[0][0]} />}
    </section>
  );
}
