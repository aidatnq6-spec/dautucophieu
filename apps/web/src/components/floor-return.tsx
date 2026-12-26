"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { parseMoneyInput } from "../lib/format";

const LAYERS = [["deposit", "Tiền gửi"], ["bond", "Trái phiếu (quỹ)"], ["gold", "Vàng"], ["stocks", "Cổ phiếu"]] as const;
type Layer = (typeof LAYERS)[number][0];
type Typed = Record<Layer, string>;
type Weights = Record<Layer, number>;
export type FloorYear = Record<Layer, string> & { year: number; funds: number; cpi: string | null };
type View = { years: FloorYear[]; missing: { year: number; layers: Layer[] }[] };
type Targets = { phase: "up" | "down" | "flat" | null; targets: Record<"up" | "down" | "flat", (Typed & { crypto: string }) | null> };

const LESSON: Typed = { deposit: "30", bond: "10", gold: "10", stocks: "50" };
const NAME = Object.fromEntries(LAYERS) as Record<Layer, string>;
const WINDOWS = [1, 3, 5];
const pct = (v: number, signed = false) => { const t = (Math.abs(v) * 100).toFixed(1).replace(".", ","); return `${v < 0 && t !== "0,0" ? "−" : signed && v > 0 ? "+" : ""}${t}%`; };
const tone = (v: number) => (v < 0 ? "negative" : "");

/** 1 đồng split by the weights: left alone, each part grows by itself; rebalanced, the weights are set back at every year end. */
export function run(years: FloorYear[], weights: Weights, rebalanced: boolean): { end: number; years: number[]; shares: Weights } {
  let parts = Object.fromEntries(LAYERS.map(([l]) => [l, weights[l] / 100])) as Weights, total = 1;
  const out: number[] = [];
  for (const y of years) {
    if (rebalanced) parts = Object.fromEntries(LAYERS.map(([l]) => [l, total * weights[l] / 100])) as Weights;
    parts = Object.fromEntries(LAYERS.map(([l]) => [l, parts[l] * (1 + Number(y[l]))])) as Weights;
    const next = LAYERS.reduce((sum, [l]) => sum + parts[l], 0);
    out.push(next / total - 1);
    total = next;
  }
  return { end: total, years: out, shares: Object.fromEntries(LAYERS.map(([l]) => [l, parts[l] / total])) as Weights };
}

export const annual = (end: number, years: number) => end ** (1 / years) - 1;

/** The stretch of n whole years, started afresh and left alone, that did worst; null when there are not n years. */
export function worstWindow(years: FloorYear[], weights: Weights, n: number): { from: number; to: number; rate: number; count: number; lost: number } | null {
  if (years.length < n) return null;
  const all = years.slice(0, years.length - n + 1).map((first, i) => ({ from: first.year, to: years[i + n - 1].year, rate: annual(run(years.slice(i, i + n), weights, false).end, n) }));
  return { ...all.reduce((a, b) => (b.rate < a.rate ? b : a)), count: all.length, lost: all.filter((w) => w.rate < 0).length };
}

export function readWeights(typed: Typed): { ok: Weights } | { error: string } {
  const values = LAYERS.map(([l]) => parseMoneyInput(typed[l]));
  if (values.some((v) => v === null)) return { error: "Nhập đủ 4 lớp bằng số, lớp không có thì ghi 0." };
  const hundredths = values.reduce((sum, v) => sum + Math.round(Number(v) * 100), 0);
  return hundredths === 10000 ? { ok: Object.fromEntries(LAYERS.map(([l], i) => [l, Number(values[i])])) as Weights } : { error: `Tổng đang là ${String(hundredths / 100).replace(".", ",")}%, cần đúng 100%.` };
}

export function fromTargets(mix: (Typed & { crypto: string }) | null): Typed | null {
  return mix && Number(mix.crypto) === 0 ? (Object.fromEntries(LAYERS.map(([l]) => [l, mix[l].replace(".", ",")])) as Typed) : null;
}

function Result({ years, weights }: { years: FloorYear[]; weights: Weights }) {
  const hold = run(years, weights, false), back = run(years, weights, true), n = years.length;
  const alone = (l: Layer) => run(years, { deposit: 0, bond: 0, gold: 0, stocks: 0, [l]: 100 }, false);
  const rows: [string, { end: number; years: number[] }][] = [["Chia rồi để yên", hold], ["Chia lại mỗi cuối năm", back], ...LAYERS.map(([l, name]) => [`Chỉ ${name.toLowerCase()}`, alone(l)] as [string, { end: number; years: number[] }])];
  const cpi = years.every((y) => y.cpi !== null) ? annual(years.reduce((v, y) => v * (1 + Number(y.cpi)), 1), n) : null;
  const windows = WINDOWS.map((w) => [w, worstWindow(years, weights, w)] as const).filter(([, w]) => w !== null);
  return (
    <>
      <p data-testid="fr-lead"><strong>Chia rồi để yên từ cuối {years[0].year - 1} đến cuối {years[n - 1].year}: {pct(annual(hold.end, n), true)} mỗi năm.</strong> Chỉ gửi tiết kiệm: {pct(annual(alone("deposit").end, n), true)}{cpi !== null ? `; lạm phát: ${pct(cpi)}` : ""}.</p>
      <table className="fv-table" aria-label="Các cách giữ tiền"><thead><tr><th>Cách giữ</th><th className="num">Bình quân một năm</th><th className="num">Năm tệ nhất</th><th className="num">Số năm lỗ</th></tr></thead>
        <tbody>{rows.map(([name, r]) => { const worst = Math.min(...r.years); return <tr key={name}><td data-label="Cách giữ">{name}</td><td data-label="Bình quân một năm" className={`num ${tone(r.end - 1)}`}>{pct(annual(r.end, n), true)}</td>
          <td data-label="Năm tệ nhất" className={`num ${tone(worst)}`}>{pct(worst, true)} ({years[r.years.indexOf(worst)].year})</td><td data-label="Số năm lỗ" className="num">{r.years.filter((v) => v < 0).length}/{n}</td></tr>; })}</tbody></table>
      <h3>Mức thấp nhất đã từng xảy ra khi để yên</h3>
      <ul className="bm-list" aria-label="Mức thấp nhất đã từng xảy ra">{windows.map(([w, r]) => <li key={w}>Giữ {w} năm: thấp nhất {pct(r!.rate, true)} mỗi năm ({r!.from === r!.to ? r!.from : `${r!.from}–${r!.to}`}), lỗ {r!.lost}/{r!.count} lần thử.</li>)}</ul>
      <p className="caption">Sau {n} năm để yên, tỷ trọng tự trôi thành: {LAYERS.filter(([l]) => weights[l] > 0).map(([l, name]) => `${name.toLowerCase()} ${pct(hold.shares[l])}`).join(", ")}.</p>
      <details><summary>Số từng năm của mỗi lớp</summary><table className="fv-table" aria-label="Lãi từng năm của mỗi lớp"><thead><tr><th>Năm</th>{LAYERS.map(([l, name]) => <th key={l} className="num">{name}</th>)}<th className="num">Để yên</th></tr></thead>
        <tbody>{years.map((y, i) => <tr key={y.year}><td data-label="Năm">{y.year}</td>{LAYERS.map(([l, name]) => <td key={l} data-label={name} className={`num ${tone(Number(y[l]))}`}>{pct(Number(y[l]), true)}{l === "bond" && <span className="caption"> ({y.funds} quỹ)</span>}</td>)}
          <td data-label="Để yên" className={`num ${tone(hold.years[i])}`}>{pct(hold.years[i], true)}</td></tr>)}</tbody></table></details>
    </>
  );
}

/** Mức lời khi chỉ chia tài sản rồi để yên (26/12/2026): the lesson's floor return, on what each layer really earned. */
export function FloorReturn() {
  const [view, setView] = useState<View | null>(null);
  const [mine, setMine] = useState<Typed | null>(null);
  const [typed, setTyped] = useState<Typed>(LESSON);
  const [from, setFrom] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("history-stats/floor").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    api<Targets>("cycle-targets").then((t) => { if (live && t.phase) setMine(fromTargets(t.targets[t.phase])); }, () => {});  // only the shortcut is lost
    return () => { live = false; };
  }, []);
  const weights = readWeights(typed);
  const years = view ? view.years.filter((y) => from === null || y.year > from) : [];
  return (
    <section className="surface" aria-label="Mức lời khi chỉ chia tài sản rồi để yên">
      <h2>Mức lời khi chỉ chia tài sản rồi để yên</h2>
      <p className="caption">Nếu chia tiền theo tỷ trọng dưới đây rồi không làm gì, bạn đã được bao nhiêu? Mọi công sức mua bán nên hơn mức này.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && view.missing.length > 0 && <p className="notice">Chưa tính được {view.missing.map((m) => `năm ${m.year} (thiếu ${m.layers.map((l) => NAME[l].toLowerCase()).join(", ")})`).join("; ")}.</p>}
      {view && view.years.length > 0 && <>
        <div className="formgrid">{LAYERS.map(([l, name]) => <label key={l} className="field">{name} (%)<input inputMode="decimal" value={typed[l]} onChange={(e) => setTyped({ ...typed, [l]: e.target.value })} /></label>)}
          <label className="field">Bắt đầu từ<select aria-label="Bắt đầu từ" value={from ?? view.years[0].year - 1} onChange={(e) => setFrom(Number(e.target.value))}>
            {view.years.map((y) => <option key={y.year} value={y.year - 1}>cuối năm {y.year - 1}</option>)}</select></label></div>
        <div className="actions"><button type="button" className="btn" onClick={() => setTyped(LESSON)}>Tỷ trọng của bài</button>
          {mine && <button type="button" className="btn" onClick={() => setTyped(mine)}>Mục tiêu của tôi</button>}</div>
        {"error" in weights ? <p className="errors" role="alert">{weights.error}</p> : <Result years={years} weights={weights.ok} />}
      </>}
      <p className="caption">Tiền gửi: lãi 12 tháng cuối năm trước (Ngân hàng Nhà nước, qua Ngân hàng Phát triển châu Á). Trái phiếu: mức giữa của các quỹ trái phiếu còn bán trên Fmarket, đã trừ phí quản lý; hai, ba năm đầu chỉ có 2 quỹ, và quỹ đã đóng
        không có trong số này. Vàng: giá bán ra SJC cuối năm; khi bán thật bạn nhận giá mua vào, thấp hơn. Cổ phiếu: VN-Index, chưa gồm cổ tức. Chưa trừ phí mua bán và thuế. Quá khứ, không phải dự báo hay cam kết. Bài học ghi 10,71%/năm cho
        2021–2024 bằng số giả định của bài; ở đây dùng số thật. Tỷ trọng bạn nhập không được lưu.</p>
    </section>
  );
}
