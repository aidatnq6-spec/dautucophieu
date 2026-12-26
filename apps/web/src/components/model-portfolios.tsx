"use client";
import { type FormEvent, useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDecimal, parseMoneyInput, percent } from "../lib/format";
import { LEVEL } from "./portfolio-links";

type Pick = { symbol: string; weight: string };
type Basket = { id: string; name: string; start: string; created_on: string | null; picks: Pick[] };
type Fall = { deepest: string; peak: string; trough: string; now: string } | null;
type Track = { reason: "no_price" | "too_new" | null; missing: string[]; from?: string; to?: string; return?: string; index?: string; fall?: Fall; index_fall?: Fall; picks?: (Pick & { return: string })[] };
export type Row = { basket: Basket; sample: boolean; track: Track; own: { from: string; to: string; own: string; basket: string; index: string } | null;
  now: { beta: string | null; level: keyof typeof LEVEL | null; volatility: string | null; twins: number; pairs: number } | null };
type View = { version: number; rows: Row[] };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const signed = (v: string) => `${Number(v) > 0 ? "+" : ""}${percent(v)}`;
const REASON = { no_price: "chưa có giá quanh ngày bắt đầu", too_new: "mới bắt đầu, chưa có phiên nào để tính" };

/** "FPT 50, SSI 50" to picks; without numbers the money is spread evenly. */
export function readPicks(raw: string): Pick[] | { error: string } {
  const parts = raw.split(/[,;\n]+/).map((p) => p.trim()).filter(Boolean).map((p) => p.split(/\s+/));
  if (parts.length === 0) return { error: "Nhập ít nhất một mã." };
  if (parts.length > 20) return { error: "Tối đa 20 mã." };
  const symbols = parts.map((p) => p[0].toUpperCase());
  const wrong = parts.find((p, i) => !/^[A-Z0-9]{3,10}$/.test(symbols[i]) || p.length > 2);
  if (wrong) return { error: `Không đọc được "${wrong.join(" ")}". Ghi mỗi mã kèm phần trăm, cách nhau bằng dấu chấm phẩy.` };
  if (new Set(symbols).size !== symbols.length) return { error: "Có mã bị nhập hai lần." };
  const typed = parts.filter((p) => p.length === 2).length;
  if (typed && typed < parts.length) return { error: "Ghi phần trăm cho mọi mã, hoặc không ghi mã nào để chia đều." };
  if (!typed) {
    const each = Math.floor(10000 / parts.length), extra = 10000 - each * parts.length;
    return symbols.map((symbol, i) => ({ symbol, weight: String((each + (i < extra ? 1 : 0)) / 100) }));
  }
  const weights = parts.map((p) => parseMoneyInput(p[1].replace("%", "")));
  if (weights.some((w) => !Number(w))) return { error: "Phần trăm là số lớn hơn 0." };
  const sum = weights.reduce((t, w) => t + Number(w), 0);
  if (Math.abs(sum - 100) > 0.05) return { error: `Phần trăm phải cộng thành 100, hiện là ${formatDecimal(sum.toFixed(2), 1)}.` };
  return symbols.map((symbol, i) => ({ symbol, weight: weights[i]! }));
}

/** A basket kept after its first day was picked knowing part of the answer. */
export function hindsight(b: Basket): string | null {
  return b.created_on && b.start < b.created_on ? `Lưu ngày ${dmy(b.created_on)} nhưng tính từ ${dmy(b.start)}: phần trước ngày lưu là chọn khi đã biết kết quả.` : null;
}

function Detail({ row, remove }: { row: Row; remove: (() => void) | null }) {
  const { track: t, now, own, basket } = row;
  if (t.reason) return <p className="notice">{REASON[t.reason]}{t.missing.length > 0 && `: ${t.missing.join(", ")}`}. {remove && <button type="button" className="btn" onClick={remove}>Xóa</button>}</p>;
  return (
    <>
      <p>Từng mã từ {dmy(t.from!)} đến {dmy(t.to!)}: {t.picks!.map((p) => `${p.symbol} ${signed(p.return)}`).join(", ")}.</p>
      {t.fall && <p>Có lúc giảm {percent(t.fall.deepest)} từ đỉnh ({dmy(t.fall.peak)} đến {dmy(t.fall.trough)}); VN-Index cùng thời gian giảm sâu nhất {percent(t.index_fall!.deepest)}.</p>}
      {now && <p>Hiện nay: beta {now.beta ? formatDecimal(now.beta, 2) : "chưa tính được"}{now.level && ` (${LEVEL[now.level].toLowerCase()})`}, dao động {now.volatility ? percent(now.volatility) : "chưa đủ giá"} một năm, {now.twins}/{now.pairs} cặp đi sát nhau.</p>}
      {own && <p>So với sổ của bạn, từ {dmy(own.from)} đến {dmy(own.to)}: danh mục này {signed(own.basket)}, sổ của bạn {signed(own.own)}, VN-Index {signed(own.index)}.</p>}
      {hindsight(basket) && <p className="caption">{hindsight(basket)}</p>}
      {remove && <button type="button" className="btn" aria-label={`Xóa danh mục mẫu ${basket.name}`} onClick={remove}>Xóa</button>}
    </>
  );
}

/** Danh mục mẫu để đối chiếu (My Portfolio buổi 5, mục 4). */
export function ModelPortfolios() {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState({ name: "", start: "", picks: "" });
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let live = true;
    api<View>("model-portfolios").then((v) => { if (live) setView(v); }, (e) => { if (live) setError(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  async function save(baskets: Basket[], done: string) {
    setBusy(true);
    try {
      setView(await api<View>("model-portfolios", { method: "PUT", body: { baskets, expected_version: view!.version, request_id: requestId() } }));
      setNote({ ok: true, text: done });
      setBusy(false);
      return true;
    } catch (e) { setNote({ ok: false, text: e instanceof ApiError ? e.failure.message : "Chưa lưu được." }); }
    setBusy(false);
    return false;
  }
  const mine = (view?.rows ?? []).filter((r) => !r.sample).map((r) => r.basket);
  async function submit(e: FormEvent) {
    e.preventDefault();
    const picks = readPicks(form.picks);
    if (!form.name.trim()) return setNote({ ok: false, text: "Đặt tên cho danh mục mẫu." });
    if (!form.start) return setNote({ ok: false, text: "Chọn ngày bắt đầu." });
    if ("error" in picks) return setNote({ ok: false, text: picks.error });
    if (await save([...mine, { id: requestId().replace(/[^A-Za-z0-9]/g, "").slice(0, 16), name: form.name.trim(), start: form.start, created_on: null, picks }], "Đã lưu danh mục mẫu.")) setForm({ name: "", start: "", picks: "" });
  }
  return (
    <section className="surface" aria-label="Danh mục mẫu để đối chiếu">
      <h2>Danh mục mẫu để đối chiếu</h2>
      <p className="caption">Ba danh mục mẫu của My Portfolio buổi 5 từ ngày học 19/08/2024, và danh mục bạn tự lập để theo dõi trước khi bỏ tiền thật.</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!view && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && <>
        <table className="fv-table" aria-label="Các danh mục mẫu"><thead><tr><th>Danh mục</th><th>Từ ngày</th><th className="num">Lời, lỗ</th><th className="num">VN-Index</th><th className="num">Giảm sâu nhất</th><th className="num">Beta hiện nay</th></tr></thead>
          <tbody>{view.rows.map(({ basket: b, track: t, now }) => <tr key={b.id}><td data-label="Danh mục"><strong>{b.name}</strong><br /><span className="muted">{b.picks.map((p) => p.symbol).join(", ")}</span></td><td data-label="Từ ngày">{dmy(t.from ?? b.start)}</td>
            <td data-label="Lời, lỗ" className="num">{t.return ? signed(t.return) : t.reason ? REASON[t.reason] : "—"}</td><td data-label="VN-Index" className="num">{t.index ? signed(t.index) : "—"}</td><td data-label="Giảm sâu nhất" className="num">{t.fall ? percent(t.fall.deepest) : "—"}</td>
            <td data-label="Beta hiện nay" className="num">{now?.beta ? formatDecimal(now.beta, 2) : "—"}</td></tr>)}</tbody></table>
        {view.rows.map((r) => <details key={r.basket.id}><summary>{r.basket.name}</summary><Detail row={r} remove={r.sample ? null : () => { if (window.confirm(`Xóa danh mục mẫu "${r.basket.name}"?`)) void save(mine.filter((b) => b.id !== r.basket.id), "Đã xóa."); }} /></details>)}
        <h3>Lập danh mục mẫu của bạn</h3>
        <form className="formgrid" aria-label="Lập danh mục mẫu" onSubmit={(e) => void submit(e)}>
          <label className="field">Tên<input aria-label="Tên danh mục mẫu" maxLength={60} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
          <label className="field">Bắt đầu từ ngày<input aria-label="Bắt đầu từ ngày" type="date" value={form.start} onChange={(e) => setForm({ ...form, start: e.target.value })} /></label>
          <label className="field">Các mã và phần trăm<input aria-label="Các mã và phần trăm" placeholder="FPT 40; MBB 30; REE 30" value={form.picks} onChange={(e) => setForm({ ...form, picks: e.target.value })} /></label>
          <button type="submit" className="btn primary" disabled={busy}>Lưu danh mục mẫu</button>
        </form>
        {note && <p className={note.ok ? "caption" : "errors"} role={note.ok ? "status" : "alert"}>{note.text}</p>}
        <p className="caption">Coi như mua một lần rồi để yên, chưa trừ phí và thuế. Bài không ghi tỷ trọng nên ba danh mục của bài chia đều. Giá cổ phiếu đã điều chỉnh cổ tức còn VN-Index thì chưa, nên so như vậy hơi có lợi cho danh mục. Không ghi phần trăm thì chia đều. Để nhìn lại, không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
