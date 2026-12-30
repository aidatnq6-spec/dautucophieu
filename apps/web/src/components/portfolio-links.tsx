"use client";
import { type FormEvent, useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { Restructure } from "./restructure";
import { StockLevels } from "./stock-levels";
import { formatDecimal, formatVnd, groupDigitsInput, parseMoneyInput, percent } from "../lib/format";

type Level = "attack" | "market" | "low" | "defend";
type Pair = { a: string; b: string; correlation: string; twin: boolean; same_sector: boolean | null };
export type Twin = { symbol: string; correlation: string };
export type Look = { count: number; size: "few" | "near" | "ok" | "many" | null; effective: string | null; short: { symbol: string; sessions: number }[]; pairs: Pair[];
  volatility: { portfolio: string; alone: string; sessions: number; from: string; to: string } | null; sectors: { name: string; weight: string }[]; market_volatility: string | null; kinds: Record<string, string[]>;
  beta: { portfolio: string | null; level: Level | null; rows: { symbol: string; weight: string; beta: string | null; measured: boolean; part: string | null; level: Level | null; volatility: string | null; index_correlation: string | null }[]; missing: string[] }; groups: { groups: Record<string, string | null> } };
type View = Look & { unpriced: string[] };
type WhatIf = { before: Look; after: Look; twins: Twin[] };
export type Risk = { sessions: number; needed: number; reason: "short" | "no_rate" | "still" | null; from?: string; to?: string; beta?: string; volatility?: string; market_volatility?: string; alpha?: string;
  sharpe?: string | null; sortino?: string | null; rf?: string };
type Reached = { rows: { symbol: string; price: string; fair: string; gap: string; weight: string; beta: string | null; dividend: string | null; over_deposit: string | null; twins: Twin[] }[]; judged: number; unjudged: string[] };

const GROUP: Record<string, string> = { profit_growth: "tăng trưởng lợi nhuận", sales_growth: "tăng trưởng doanh thu", efficiency: "tăng trưởng hiệu quả", cyclical: "chu kỳ và ngân hàng", defensive: "phòng thủ", mature: "hết đà tăng trưởng", recovery: "cơ hội phục hồi" };
/** The lesson's four marks of beta (buổi 5). */
export const LEVEL: Record<Level, string> = { attack: "Tấn công", market: "Ngang thị trường", low: "Beta thấp", defend: "Phòng thủ" };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const two = (v: string) => formatDecimal(v, 2);
const signed = (v: string) => `${Number(v) > 0 ? "+" : ""}${percent(v)}`;
export const twinText = (t: Twin[]) => t.map((x) => `${x.symbol} (${two(x.correlation)})`).join(", ");

export function sizeText(v: Look): string {
  const said = `Bạn đang nắm ${v.count} mã có giá`;
  const mark = { few: "dưới 4 mã, bài coi là chưa đủ để chia rủi ro", near: "gần mức 5 đến 8 mã của bài", ok: "trong mức 5 đến 8 mã của bài", many: "trên 8 mã, bài coi là dễ pha loãng lợi nhuận và quá sức theo dõi" }[v.size!];
  const even = v.effective && Number(v.effective) < v.count - 0.5 ? ` Vì tiền dồn vào vài mã, mức chia chỉ như ${formatDecimal(v.effective, 1)} mã đều nhau.` : "";
  return `${said}: ${mark}.${even}`;
}

// Measured 30/12/2026 (spec 2026-12-26-cau-truc-danh-muc-design.md): random equal-weight portfolios of today's VN100 since 2016, held 250 sessions. behind: points
// under the mean of all tickers in the worst 5%; lost: % that lost money. Fixed records, not worked out on the page.
export const SIZE_RECORD = [[1, 63, 41], [3, 38, 35], [5, 29, 33], [8, 24, 31], [10, 21, 30], [15, 17, 30], [20, 14, 29], [30, 11, 29]].map(([count, behind, lost]) => ({ count, behind, lost }));
export const SIZE_NOTE = "Hai bài khuyên khác nhau: My Portfolio buổi 4 nêu 5 đến 8 mã, Elliott, Bài 15 nêu chỉ giao dịch 3 đến 5 mã; mức so ở trên vẫn theo 5 đến 8 mã. Bảng là danh mục chọn ngẫu nhiên trong VN100 từ 2016, chia đều, giữ 250 phiên: phần thua kém do may rủi giảm nhanh tới khoảng 8 mã, sau đó giảm chậm. "
  + "Vì chọn ngẫu nhiên nên bảng không nói gì về khả năng chọn mã của bạn. VN100 là danh sách hôm nay nên bỏ sót mã đã rời rổ, số lỗ thật có thể cao hơn; chưa trừ phí, thuế.";

function SizeRecord() {
  return <details><summary>Số mã và rủi ro: đã đo</summary>
    <table className="fv-table" aria-label="Số mã và rủi ro"><thead><tr><th className="num">Số mã</th><th className="num">5% lần xấu nhất: kém bình quân VN100 từ</th><th className="num">Tỷ lệ lỗ</th></tr></thead>
      <tbody>{SIZE_RECORD.map((r) => <tr key={r.count}><td data-label="Số mã" className="num">{r.count}</td><td data-label="5% lần xấu nhất: kém bình quân VN100 từ" className="num">{r.behind} điểm %</td><td data-label="Tỷ lệ lỗ" className="num">{r.lost}%</td></tr>)}</tbody></table>
    <p className="caption">{SIZE_NOTE}</p></details>;
}

export function pairText(v: Look): string | null {
  if (v.pairs.length === 0) return null;
  const twins = v.pairs.filter((p) => p.twin), apart = twins.filter((p) => p.same_sector === false).length;
  if (twins.length === 0) return `Không cặp nào đi sát nhau (từ 0,60 trở lên). Cao nhất là ${v.pairs[0].a} và ${v.pairs[0].b}: ${two(v.pairs[0].correlation)}.`;
  return `${twins.length}/${v.pairs.length} cặp đi sát nhau (từ 0,60 trở lên)${apart ? `, trong đó ${apart} cặp khác ngành` : ""}.`;
}

export function riskText(r: Risk): string | null {
  if (r.reason === "short") return `Sổ mới có ${r.sessions} phiên có thể tính, cần ${r.needed} phiên (khoảng một năm) mới tính alpha, Sharpe và Sortino; quãng ngắn hơn thì kết quả chủ yếu do may rủi.`;
  if (r.reason === "no_rate") return "Chưa có lãi suất tiền gửi 12 tháng trong kho nên chưa tính được alpha, Sharpe và Sortino.";
  return r.reason === "still" ? "Danh mục không đổi giá trị trong khung này nên chưa tính được." : null;
}

/** The figures a change moves, before and after; a figure that cannot be worked out on either side is said, not left out. */
export function changeRows(w: WhatIf): [string, string, string][] {
  const beta = (l: Look) => l.beta.portfolio ? two(l.beta.portfolio) : l.count ? `thiếu beta ${l.beta.missing.join(", ")}` : "không còn cổ phiếu";
  const swing = (l: Look) => l.volatility ? percent(l.volatility.portfolio) : l.count ? "chưa đủ giá" : "không còn cổ phiếu";
  const top = (l: Look) => l.sectors[0] ? `${l.sectors[0].name} ${percent(l.sectors[0].weight)}` : "—";
  const rows: [string, string, string][] = [["Số mã", String(w.before.count), String(w.after.count)], ["Beta danh mục", beta(w.before), beta(w.after)], ["Dao động một năm", swing(w.before), swing(w.after)],
    ["Số cặp đi sát nhau", String(w.before.pairs.filter((p) => p.twin).length), String(w.after.pairs.filter((p) => p.twin).length)], ["Ngành lớn nhất", top(w.before), top(w.after)]];
  for (const id of Object.keys(GROUP)) {
    const a = w.before.groups.groups[id] ?? "0", b = w.after.groups.groups[id] ?? "0";
    if (percent(a) !== percent(b)) rows.push([`Nhóm ${GROUP[id]}`, percent(a), percent(b)]);
  }
  return rows;
}

function TryChange({ held }: { held: string[] }) {
  const [form, setForm] = useState({ out: "CASH", into: "", amount: "" });
  const [result, setResult] = useState<WhatIf | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const edit = (c: Partial<typeof form>) => { setForm({ ...form, ...c }); setResult(null); };
  async function submit(e: FormEvent) {
    e.preventDefault();
    const amount = parseMoneyInput(form.amount), into = form.into.trim().toUpperCase() || "CASH";
    setResult(null);
    if (amount === null || Number(amount) <= 0) return setError("Nhập số tiền (đồng) lớn hơn 0.");
    if (form.out === into) return setError("Chọn mã bán hoặc nhập mã mua, hai bên phải khác nhau.");
    setBusy(true); setError(null);
    try { setResult(await api<WhatIf>(`portfolio-links/whatif/${form.out}/${encodeURIComponent(into)}/${amount}`)); } catch (x) { setError(x instanceof ApiError ? x.failure.message : "Chưa thử được."); }
    setBusy(false);
  }
  return (
    <>
      <h3>Thử thay đổi</h3>
      <form className="formgrid" aria-label="Thử thay đổi danh mục" onSubmit={(e) => void submit(e)}>
        <label className="field">Lấy tiền từ<select aria-label="Lấy tiền từ" value={form.out} onChange={(e) => edit({ out: e.target.value })}><option value="CASH">Tiền mặt</option>{held.map((s) => <option key={s} value={s}>Bán {s}</option>)}</select></label>
        <label className="field">Mua mã<input aria-label="Mua mã" value={form.into} maxLength={10} placeholder="để trống: giữ tiền mặt" onChange={(e) => edit({ into: e.target.value })} /></label>
        <label className="field">Số tiền (đồng)<input aria-label="Số tiền thử" inputMode="numeric" value={form.amount} onChange={(e) => edit({ amount: groupDigitsInput(e.target.value) })} /></label>
        <button type="submit" className="btn" disabled={busy}>Thử</button>
      </form>
      {error && <p className="errors" role="alert">{error}</p>}
      {result && <>
        <table className="fv-table" aria-label="Trước và sau khi thử"><thead><tr><th>Chỉ số</th><th>Hiện nay</th><th>Sau khi thử</th></tr></thead>
          <tbody>{changeRows(result).map(([k, a, b]) => <tr key={k}><td data-label="Chỉ số">{k}</td><td data-label="Hiện nay">{a}</td><td data-label="Sau khi thử"><strong>{b}</strong></td></tr>)}</tbody></table>
        {result.twins.length > 0 && <p className="notice">{form.into.trim().toUpperCase()} đi sát với mã bạn đang giữ: {twinText(result.twins)}.</p>}
        <p className="caption">Chỉ là thử, không ghi vào sổ và không đặt lệnh; chưa trừ phí và thuế.</p>
      </>}
    </>
  );
}

/** Cấu trúc danh mục (My Portfolio buổi 4): whether the stocks held really differ, how hard the whole moves with VN-Index, and what a change would do. */
export function PortfolioLinks() {
  const [view, setView] = useState<View | null>(null);
  const [risk, setRisk] = useState<Risk | null>(null);
  const [reached, setReached] = useState<Reached | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [late, setLate] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    const text = (e: unknown) => e instanceof ApiError ? e.failure.message : "Lỗi tải.";
    api<View>("portfolio-links").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(text(e)); });
    api<Risk>("portfolio-links/risk").then((v) => { if (live) setRisk(v); }, (e) => { if (live) setLate(text(e)); });
    api<Reached>("buy-context/reached").then((v) => { if (live) setReached(v); }, (e) => { if (live) setLate(text(e)); });
    return () => { live = false; };
  }, []);
  const swing = view?.volatility;
  return (
    <section className="surface" aria-label="Cấu trúc danh mục">
      <h2>Cấu trúc danh mục</h2>
      <p className="caption">Theo My Portfolio buổi 4: nhìn cả danh mục thay vì từng mã. Các mã có thật sự khác nhau không, cả danh mục nhạy với thị trường đến đâu.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && view.count === 0 && <p className="notice">Chưa có cổ phiếu nào có giá để tính.</p>}
      {view && view.count > 0 && <>
        <p data-testid="pl-size"><strong>{sizeText(view)}</strong></p>
        <SizeRecord />
        {swing && <p data-testid="pl-swing">Danh mục dao động {percent(swing.portfolio)} một năm; nếu các mã luôn lên xuống cùng nhau thì là {percent(swing.alone)}. Chia ra nhiều mã đã bớt {percent(String(Number(swing.alone) - Number(swing.portfolio))).replace("%", " điểm phần trăm")}.</p>}
        {pairText(view) && <p data-testid="pl-pairs">{pairText(view)}</p>}
        {view.pairs.length > 0 && <details open={view.pairs.some((p) => p.twin)}><summary>Tương quan từng cặp</summary>
          <table className="fv-table" aria-label="Tương quan từng cặp mã"><thead><tr><th>Cặp</th><th className="num">Tương quan</th><th>Ngành</th><th></th></tr></thead>
            <tbody>{view.pairs.map((p) => <tr key={`${p.a}-${p.b}`}><td data-label="Cặp">{p.a} và {p.b}</td><td data-label="Tương quan" className="num">{two(p.correlation)}</td>
              <td data-label="Ngành">{p.same_sector === null ? "chưa rõ ngành" : p.same_sector ? "cùng ngành" : "khác ngành"}</td><td>{p.twin && <span className="pill warn">Đi sát nhau</span>}</td></tr>)}</tbody></table></details>}
        <h3>Beta danh mục: {view.beta.portfolio ? two(view.beta.portfolio) : "chưa tính được"}{view.beta.level && <>{" "}<span className={`pill ${view.beta.level === "attack" ? "warn" : ""}`}>{LEVEL[view.beta.level]}</span></>}</h3>
        {view.beta.portfolio && <p>Khi VN-Index đổi 1%, phần cổ phiếu của bạn thường đổi khoảng {two(view.beta.portfolio)}% cùng chiều.</p>}
        <table className="fv-table" aria-label="Hồ sơ rủi ro từng mã"><thead><tr><th>Mã</th><th className="num">Tỷ trọng</th><th className="num">Beta</th><th className="num">Góp vào beta chung</th><th>Mức của bài</th><th className="num">Dao động một năm</th><th className="num">Tương quan với VN-Index</th><th>Nhóm cổ phiếu</th></tr></thead>
          <tbody>{view.beta.rows.map((r) => <tr key={r.symbol}><td data-label="Mã">{r.symbol}</td><td data-label="Tỷ trọng" className="num">{percent(r.weight)}</td>
            <td data-label="Beta" className="num">{r.beta ? two(r.beta) : "chưa có"}{r.measured && " (tự đo)"}</td><td data-label="Góp vào beta chung" className="num">{r.part ? two(r.part) : "—"}</td>
            <td data-label="Mức của bài">{r.level ? LEVEL[r.level] : "chưa có"}</td><td data-label="Dao động một năm" className="num">{r.volatility ? percent(r.volatility) : "chưa đủ giá"}</td><td data-label="Tương quan với VN-Index" className="num">{r.index_correlation ? two(r.index_correlation) : "chưa đủ giá"}</td>
            <td data-label="Nhóm cổ phiếu">{(view.kinds[r.symbol] ?? []).map((k) => GROUP[k]).join(", ") || "chưa rơi vào nhóm nào"}</td></tr>)}</tbody></table>
        <p className="caption">Bốn mức của buổi 5: trên 1,20 là tấn công, từ 1,00 đến 1,20 ngang thị trường, từ 0,80 đến dưới 1,00 beta thấp, dưới 0,80 phòng thủ.{view.market_volatility && ` VN-Index dao động ${percent(view.market_volatility)} một năm trong cùng thời gian.`}</p>
        <StockLevels />
        {risk && (riskText(risk) ? <p className="notice" data-testid="pl-risk">{riskText(risk)}</p> : <p data-testid="pl-risk">Sổ của bạn từ {dmy(risk.from!)} đến {dmy(risk.to!)}, quy ra một năm: alpha {signed(risk.alpha!)}, Sharpe {risk.sharpe ? two(risk.sharpe) : "—"},
          Sortino {risk.sortino ? two(risk.sortino) : "—"}; dao động {percent(risk.volatility!)} so với {percent(risk.market_volatility!)} của VN-Index.</p>)}
        <TryChange key={view.beta.rows.map((r) => r.symbol).join()} held={view.beta.rows.map((r) => r.symbol)} />
        <Restructure />
        {reached && <><h3>Mã đã chạm mức định giá</h3>
          {reached.rows.length === 0 ? <p className="muted">{reached.judged ? `Chưa mã nào trong ${reached.judged} mã định giá được chạm mức định giá của ứng dụng.` : "Chưa mã nào đang nắm có đủ số để định giá."}</p> : <>
            <p>Chạm định giá chưa phải lý do đủ để bán: bài khuyên xét cả vai trò của mã trong danh mục.</p>
            <table className="fv-table" aria-label="Vai trò của mã đã chạm định giá"><thead><tr><th>Mã</th><th className="num">Giá so với định giá</th><th className="num">Tỷ trọng</th><th className="num">Beta</th><th className="num">Cổ tức sau thuế</th><th>Đi sát với</th></tr></thead>
              <tbody>{reached.rows.map((r) => <tr key={r.symbol}><td data-label="Mã">{r.symbol}</td><td data-label="Giá so với định giá" className="num">{signed(r.gap)} ({formatVnd(r.fair)})</td><td data-label="Tỷ trọng" className="num">{percent(r.weight)}</td>
                <td data-label="Beta" className="num">{r.beta ? two(r.beta) : "chưa có"}</td><td data-label="Cổ tức sau thuế" className="num">{r.dividend ? percent(r.dividend) : "chưa rõ"}{r.over_deposit && ` (${Number(r.over_deposit) >= 0 ? "hơn" : "kém"} tiền gửi)`}</td>
                <td data-label="Đi sát với">{r.twins.length ? twinText(r.twins) : "không mã nào"}</td></tr>)}</tbody></table></>}
          {reached.unjudged.length > 0 && <p className="caption">Chưa định giá được: {reached.unjudged.join(", ")}.</p>}</>}
        {late && <p className="errors" role="alert">{late}</p>}
        {view.short.length > 0 && <p className="notice">Chưa đủ 120 phiên có giá: {view.short.map((s) => `${s.symbol} (${s.sessions})`).join(", ")}; tương quan bỏ các mã này và độ dao động chung chưa tính.</p>}
        {view.unpriced.length > 0 && <p className="notice">Chưa có giá: {view.unpriced.join(", ")}.</p>}
        <p className="caption">Tính trên tối đa 250 phiên gần nhất, giá đã điều chỉnh, theo tỷ trọng hôm nay trong riêng phần cổ phiếu. Tương quan 1 là luôn đi cùng nhau, 0 là không liên quan; mốc 0,60 do bạn đặt. Beta từ
          VNDirect, mã không có thì tự đo từ giá. Alpha là phần lời sau khi trừ lãi tiền gửi 12 tháng và phần do thị trường; VN-Index chưa gồm cổ tức nên alpha hơi cao hơn thật. Lúc thị trường hoảng loạn các mã thường
          đi sát nhau hơn bình thường. Mô tả quá khứ, không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
