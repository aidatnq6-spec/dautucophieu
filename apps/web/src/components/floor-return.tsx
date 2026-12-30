"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatRatio, parseMoneyInput } from "../lib/format";

const LAYERS = [["deposit", "Tiền gửi"], ["bond", "Trái phiếu (quỹ)"], ["gold", "Vàng"], ["stocks", "Cổ phiếu"]] as const;
type Layer = (typeof LAYERS)[number][0];
type Typed = Record<Layer, string>;
type Weights = Record<Layer, number>;
export type FloorYear = Record<Layer, string> & { year: number; funds: number; cpi: string | null; dividend: string; gold_keep: string };
export type OwnSpan = { year: number; from: string; to: string; own: string; whole: boolean; layers: Record<Layer, string | null> & { funds: number; dividend: string | null } };
type View = { years: FloorYear[]; missing: { year: number; layers: Layer[] }[] };
type Targets = { phase: "up" | "down" | "flat" | null; targets: Record<"up" | "down" | "flat", (Typed & { crypto: string }) | null> };

const LESSON: Typed = { deposit: "30", bond: "10", gold: "10", stocks: "50" };
/** My Portfolio buổi 2's four standard mixes, with the "least" yearly return the lesson writes for each. */
export const PROFILES: { name: string; mix: Weights; lesson: string }[] = [{ name: "Thận trọng", mix: { deposit: 80, bond: 10, gold: 10, stocks: 0 }, lesson: "8,8%" }, { name: "Thận trọng vừa phải", mix: { deposit: 50, bond: 15, gold: 15, stocks: 20 }, lesson: "9,0%" },
  { name: "Cân bằng", mix: { deposit: 30, bond: 20, gold: 10, stocks: 40 }, lesson: "9,5%" }, { name: "Tăng trưởng mạnh", mix: { deposit: 25, bond: 10, gold: 5, stocks: 60 }, lesson: "9,57%" }];
const NAME = Object.fromEntries(LAYERS) as Record<Layer, string>;
const WINDOWS = [1, 3, 5];
const pct = (v: number, signed = false) => { const t = formatRatio(String(Math.abs(v))).slice(0, -1); return `${v < 0 && t !== "0,0" ? "−" : signed && v > 0 ? "+" : ""}${t}%`; };
const tone = (v: number) => (v < 0 ? "negative" : "");

const dmy = (iso: string) => iso.split("-").reverse().join("/");

/** 1 đồng split by the weights: left alone, each part grows by itself; rebalanced, the weights are set back at every year end.
 * net: what is in hand once the gold is sold at the shop's buying price. */
export function run(years: FloorYear[], weights: Weights, rebalanced: boolean): { end: number; net: number; years: number[]; shares: Weights } {
  let parts = Object.fromEntries(LAYERS.map(([l]) => [l, weights[l] / 100])) as Weights, total = 1;
  const out: number[] = [];
  for (const y of years) {
    if (rebalanced) parts = Object.fromEntries(LAYERS.map(([l]) => [l, total * weights[l] / 100])) as Weights;
    parts = Object.fromEntries(LAYERS.map(([l]) => [l, parts[l] * (1 + Number(y[l]))])) as Weights;
    const next = LAYERS.reduce((sum, [l]) => sum + parts[l], 0);
    out.push(next / total - 1);
    total = next;
  }
  const lost = years.length ? parts.gold * (1 - Number(years[years.length - 1].gold_keep)) : 0;
  return { end: total, net: total - lost, years: out, shares: Object.fromEntries(LAYERS.map(([l]) => [l, parts[l] / total])) as Weights };
}

export const annual = (end: number, years: number) => end ** (1 / years) - 1;

/** The stretch of n whole years, started afresh and left alone, that did worst; null when there are not n years. */
export function worstWindow(years: FloorYear[], weights: Weights, n: number): { from: number; to: number; rate: number; count: number; lost: number } | null {
  if (years.length < n) return null;
  const all = years.slice(0, years.length - n + 1).map((first, i) => ({ from: first.year, to: years[i + n - 1].year, rate: annual(run(years.slice(i, i + n), weights, false).net, n) }));
  return { ...all.reduce((a, b) => (b.rate < a.rate ? b : a)), count: all.length, lost: all.filter((w) => w.rate < 0).length };
}

/** The mix over one span from its first day; null when a layer that has a weight has no figure. */
export function mixed(layers: OwnSpan["layers"], weights: Weights): number | null {
  const used = LAYERS.filter(([l]) => weights[l] > 0);
  return used.some(([l]) => layers[l] === null) ? null : used.reduce((sum, [l]) => sum + weights[l] / 100 * Number(layers[l]), 0);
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
  const rows: [string, { net: number; years: number[] }][] = [["Chia rồi để yên", hold], ["Chia lại mỗi cuối năm", back], ...LAYERS.map(([l, name]) => [`Chỉ ${name.toLowerCase()}`, alone(l)] as [string, { net: number; years: number[] }])];
  const cpi = years.every((y) => y.cpi !== null) ? annual(years.reduce((v, y) => v * (1 + Number(y.cpi)), 1), n) : null;
  const gold = alone("gold"), paper = annual(gold.end, n), kept = annual(gold.net, n), pay = 1 - Number(years[n - 1].gold_keep);
  const windows = WINDOWS.map((w) => [w, worstWindow(years, weights, w)] as const).filter(([, w]) => w !== null);
  return (
    <>
      <p data-testid="fr-lead"><strong>Chia rồi để yên từ cuối {years[0].year - 1} đến cuối {years[n - 1].year}: {pct(annual(hold.net, n), true)} mỗi năm.</strong> Chỉ gửi tiết kiệm: {pct(annual(alone("deposit").net, n), true)}{cpi !== null ? `; lạm phát: ${pct(cpi)}` : ""}.</p>
      <table className="fv-table" aria-label="Các cách giữ tiền"><thead><tr><th>Cách giữ</th><th className="num">Bình quân một năm</th><th className="num">Năm tệ nhất</th><th className="num">Số năm lỗ</th></tr></thead>
        <tbody>{rows.map(([name, r]) => { const worst = Math.min(...r.years); return <tr key={name}><td data-label="Cách giữ">{name}</td><td data-label="Bình quân một năm" className={`num ${tone(r.net - 1)}`}>{pct(annual(r.net, n), true)}</td>
          <td data-label="Năm tệ nhất" className={`num ${tone(worst)}`}>{pct(worst, true)} ({years[r.years.indexOf(worst)].year})</td><td data-label="Số năm lỗ" className="num">{r.years.filter((v) => v < 0).length}/{n}</td></tr>; })}</tbody></table>
      <p className="caption">Bình quân đã tính bán hết vàng vào cuối kỳ: cuối {years[n - 1].year} tiệm mua vào thấp hơn giá bán ra {pct(pay)}, nên riêng vàng còn {pct(kept, true)} mỗi năm thay vì {pct(paper, true)}. Lãi từng năm chưa trừ vì khi đó chưa bán.</p>
      <h3>Mức thấp nhất đã từng xảy ra khi để yên</h3>
      <ul className="bm-list" aria-label="Mức thấp nhất đã từng xảy ra">{windows.map(([w, r]) => <li key={w}>Giữ {w} năm: thấp nhất {pct(r!.rate, true)} mỗi năm ({r!.from === r!.to ? r!.from : `${r!.from}–${r!.to}`}), lỗ {r!.lost}/{r!.count} lần thử.</li>)}</ul>
      <p className="caption">Sau {n} năm để yên, tỷ trọng tự trôi thành: {LAYERS.filter(([l]) => weights[l] > 0).map(([l, name]) => `${name.toLowerCase()} ${pct(hold.shares[l])}`).join(", ")}.</p>
      <details><summary>Số từng năm của mỗi lớp</summary><table className="fv-table" aria-label="Lãi từng năm của mỗi lớp"><thead><tr><th>Năm</th>{LAYERS.map(([l, name]) => <th key={l} className="num">{name}</th>)}<th className="num">Để yên</th></tr></thead>
        <tbody>{years.map((y, i) => <tr key={y.year}><td data-label="Năm">{y.year}</td>{LAYERS.map(([l, name]) => <td key={l} data-label={name} className={`num ${tone(Number(y[l]))}`}>{pct(Number(y[l]), true)}{l === "bond" && <span className="caption"> ({y.funds} quỹ)</span>}{l === "stocks" && <span className="caption"> (cổ tức {pct(Number(y.dividend))})</span>}</td>)}
          <td data-label="Để yên" className={`num ${tone(hold.years[i])}`}>{pct(hold.years[i], true)}</td></tr>)}</tbody></table></details>
    </>
  );
}

/** The standard mix whose stocks are nearest the share of the owner's risk group; the lower one when two are as near. */
export function nearestProfile(ratio: number): string {
  return PROFILES.reduce((a, b) => (Math.abs(b.mix.stocks - ratio * 100) < Math.abs(a.mix.stocks - ratio * 100) ? b : a)).name;
}

function Profiles({ years, ratio, use }: { years: FloorYear[]; ratio: number | null; use: (mix: Weights) => void }) {
  const near = ratio === null ? null : nearestProfile(ratio);
  return (
    <>
      <h3>Bốn hồ sơ mẫu của bài</h3>
      <table className="fv-table" aria-label="Bốn hồ sơ mẫu của bài"><thead><tr><th>Hồ sơ</th><th>Tiền gửi, trái phiếu, vàng, cổ phiếu</th><th className="num">Bài ghi tối thiểu</th><th className="num">Bình quân thật</th><th className="num">Năm tệ nhất</th><th></th></tr></thead>
        <tbody>{PROFILES.map((p) => { const r = run(years, p.mix, true), worst = Math.min(...r.years); return <tr key={p.name}><td data-label="Hồ sơ">{p.name}{near === p.name && <>{" "}<span className="pill good">gần nhóm rủi ro của bạn</span></>}</td>
          <td data-label="Tỷ trọng">{LAYERS.map(([l]) => p.mix[l]).join(", ")}%</td><td data-label="Bài ghi tối thiểu" className="num">{p.lesson}</td><td data-label="Bình quân thật" className="num">{pct(annual(r.net, years.length), true)}</td>
          <td data-label="Năm tệ nhất" className={`num ${tone(worst)}`}>{pct(worst, true)} ({years[r.years.indexOf(worst)].year})</td><td><button type="button" className="btn" aria-label={`Dùng tỷ trọng ${p.name}`} onClick={() => use(p.mix)}>Dùng</button></td></tr>; })}</tbody></table>
      <p className="caption">My Portfolio buổi 2, chia lại mỗi cuối năm. &quot;Tối thiểu&quot; là số của bài, không phải mức sàn: năm tệ nhất bên cạnh là số thật.{near && ` Nhóm rủi ro của bạn để cổ phiếu ${pct(ratio!)}, gần hồ sơ ${near} nhất.`} Bấm Dùng chỉ thử ở mục này, không đổi mục tiêu của bạn.</p>
    </>
  );
}

function Against({ rows, weights }: { rows: OwnSpan[]; weights: Weights }) {
  const short = rows.filter((r) => !r.whole);
  return (
    <>
      <h3>Sổ của bạn so với để yên</h3>
      {rows.length === 0 ? <p className="notice">Sổ giao dịch chưa có hai phiên đủ giá để so.</p> : <>
        <table className="fv-table" aria-label="Sổ của bạn so với để yên"><thead><tr><th>Năm</th><th className="num">Sổ của bạn</th><th className="num">Chia rồi để yên</th><th className="num">Hơn, kém để yên</th><th className="num">Chỉ VN-Index</th></tr></thead>
          <tbody>{rows.map((r) => {
            const own = Number(r.own), mix = mixed(r.layers, weights), lacking = LAYERS.filter(([l]) => weights[l] > 0 && r.layers[l] === null).map(([, name]) => name.toLowerCase()), gap = mix === null ? null : (own - mix) * 100;
            return <tr key={r.year}><td data-label="Năm">{r.year}{!r.whole && <span className="caption"> ({dmy(r.from)} đến {dmy(r.to)})</span>}</td><td data-label="Sổ của bạn" className={`num ${tone(own)}`}>{pct(own, true)}</td>
              <td data-label="Chia rồi để yên" className={`num ${tone(mix ?? 0)}`}>{mix === null ? `thiếu giá ${lacking.join(", ")}` : pct(mix, true)}</td>
              <td data-label="Hơn, kém để yên" className={`num ${tone(gap ?? 0)}`}>{gap === null ? "chưa tính được" : `${pct(gap / 100, true).replace("%", "")} điểm`}</td>
              <td data-label="Chỉ VN-Index" className={`num ${tone(Number(r.layers.stocks ?? 0))}`}>{r.layers.stocks === null ? "thiếu giá" : pct(Number(r.layers.stocks), true)}</td></tr>;
          })}</tbody></table>
        <p className="caption">Mỗi năm chia lại theo tỷ trọng ở trên. Sổ chỉ gồm tài khoản chứng khoán, còn cách để yên gồm cả tiền gửi, trái phiếu và vàng; muốn xem riêng công chọn mã thì so với cột VN-Index.
          {short.length > 0 && " Năm chưa trọn chỉ so đúng những ngày ghi trong ngoặc, không quy đổi ra cả năm; VN-Index khi đó chưa có cổ tức vì số cổ tức chỉ có theo năm. Vài tháng chưa đủ để kết luận."}</p></>}
    </>
  );
}

/** Mức lời khi chỉ chia tài sản rồi để yên (26/12/2026): the lesson's floor return, on what each layer really earned. */
export function FloorReturn({ against }: { against: OwnSpan[] }) {
  const [view, setView] = useState<View | null>(null);
  const [mine, setMine] = useState<Typed | null>(null);
  const [ratio, setRatio] = useState<number | null>(null);
  const [typed, setTyped] = useState<Typed>(LESSON);
  const [from, setFrom] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("history-stats/floor").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    api<Targets>("cycle-targets").then((t) => { if (live && t.phase) setMine(fromTargets(t.targets[t.phase])); }, () => {});  // only the shortcut is lost
    api<{ effective?: { equity_ratio: string } }>("risk").then((r) => { if (live && r.effective) setRatio(Number(r.effective.equity_ratio)); }, () => {});  // only the mark is lost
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
        {"error" in weights ? <p className="errors" role="alert">{weights.error}</p> : <><Result years={years} weights={weights.ok} /><Against rows={against} weights={weights.ok} /></>}
        <Profiles years={years} ratio={ratio} use={(mix) => setTyped(Object.fromEntries(LAYERS.map(([l]) => [l, String(mix[l])])) as Typed)} />
      </>}
      <p className="caption">Tiền gửi: lãi 12 tháng cuối năm trước (Ngân hàng Nhà nước, qua Ngân hàng Phát triển châu Á). Trái phiếu: mức giữa của các quỹ trái phiếu còn bán trên Fmarket, đã trừ phí quản lý; hai, ba năm đầu chỉ có 2 quỹ, và quỹ đã đóng
        không có trong số này. Vàng: mua ở giá bán ra SJC, bán ở giá mua vào cuối kỳ; phần vàng chia lại giữa kỳ chưa trừ chênh lệch. Cổ phiếu: VN-Index cộng cổ tức tiền mặt cả năm chia vốn hóa cuối năm (VNDirect; 2014–2016 ứng dụng tính cùng cách từ báo cáo của các mã còn niêm yết),
        coi như nhận vào cuối năm. Chưa trừ phí mua bán và thuế. Quá khứ, không phải dự báo hay cam kết. Bài học ghi 10,71%/năm cho
        2021–2024 bằng số giả định của bài; ở đây dùng số thật. Tỷ trọng bạn nhập không được lưu.</p>
    </section>
  );
}
