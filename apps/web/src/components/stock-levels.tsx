"use client";
import { type FormEvent, useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatVnd, groupDigitsInput, parseMoneyInput } from "../lib/format";

type Levels = { up: string | null; up_action: string; down: string | null; down_action: string };
type Card = { price: string | null; levels: Levels | null; hit: "up" | "down" | null };
type View = { version: number; stocks: Record<string, Card> };
type Alerts = { version: number; alerts: { symbol: string; op: "above" | "below"; price: string }[] };
type Form = { up: string; up_action: string; down: string; down_action: string };

export function hitText(symbol: string, c: Card): string | null {
  if (!c.hit || !c.levels) return null;
  const up = c.hit === "up", todo = up ? c.levels.up_action : c.levels.down_action;
  return `${symbol} đã ${up ? "lên tới" : "xuống tới"} mức ${formatVnd(up ? c.levels.up! : c.levels.down!)} bạn đặt${todo ? `. Bạn định: ${todo}` : ""}.`;
}

export function readLevels(f: Form): Levels | { error: string } {
  const read = (v: string) => (v.trim() ? parseMoneyInput(v) : null), up = read(f.up), down = read(f.down);
  if ((f.up.trim() && !Number(up)) || (f.down.trim() && !Number(down))) return { error: "Nhập giá bằng đồng, ví dụ 85.000." };
  if (up && down && Number(up) <= Number(down)) return { error: "Mức trên phải cao hơn mức dưới." };
  return { up, up_action: f.up_action.trim(), down, down_action: f.down_action.trim() };
}

const formOf = (l: Levels | null): Form => ({ up: l?.up ? groupDigitsInput(l.up.split(".")[0]) : "", up_action: l?.up_action ?? "", down: l?.down ? groupDigitsInput(l.down.split(".")[0]) : "", down_action: l?.down_action ?? "" });

/** Hai mức giá từng mã (My Portfolio buổi 5, bài tập 2): how high and how low, and what the owner means to do there. */
export function StockLevels() {
  const [view, setView] = useState<View | null>(null);
  const [symbol, setSymbol] = useState<string | null>(null);
  const [form, setForm] = useState<Form>(formOf(null));
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const fail = (e: unknown) => setNote({ ok: false, text: e instanceof ApiError ? e.failure.message : "Chưa lưu được." });
  useEffect(() => {
    let live = true;
    api<View>("portfolio-links/cards").then((v) => { if (live) setView(v); }, (e) => { if (live) fail(e); });
    return () => { live = false; };
  }, []);
  const open = (s: string) => { setSymbol(s); setForm(formOf(view!.stocks[s].levels)); setNote(null); };
  async function submit(e: FormEvent) {
    e.preventDefault();
    const read = readLevels(form);
    if ("error" in read) return setNote({ ok: false, text: read.error });
    setBusy(true);
    try {
      setView(await api<View>("portfolio-links/cards", { method: "PUT", body: { symbol, ...read, expected_version: view!.version, request_id: requestId() } }));
      setSymbol(null);
      setNote({ ok: true, text: `Đã lưu hai mức của ${symbol}.` });
    } catch (x) { fail(x); }
    setBusy(false);
  }
  /** The alerts of Xu hướng, in thousand đồng; one already there is left as it is. */
  async function alert(s: string, l: Levels) {
    setBusy(true);
    try {
      let book = await api<Alerts>("trend/alerts"), added = 0;
      for (const [op, v] of [["above", l.up], ["below", l.down]] as const) {
        if (!v) continue;
        const price = String(Number(v) / 1000);
        if (book.alerts.some((a) => a.symbol === s && a.op === op && Number(a.price) === Number(price))) continue;
        book = await api<Alerts>("trend/alerts", { method: "PUT", body: { action: "add", symbol: s, op, price, expected_version: book.version, request_id: requestId() } });
        added += 1;
      }
      setNote({ ok: true, text: added ? `Đã đặt ${added} cảnh báo giá cho ${s}; xem và xóa ở trang Xu hướng.` : `${s} đã có sẵn cảnh báo ở hai mức này.` });
    } catch (x) { fail(x); }
    setBusy(false);
  }
  const rows = Object.entries(view?.stocks ?? {});
  return (
    <>
      <h3>Hai mức giá của từng mã</h3>
      {rows.map(([s, c]) => hitText(s, c)).filter(Boolean).map((t) => <p key={t} className="notice">{t}</p>)}
      {rows.length > 0 && <table className="fv-table" aria-label="Hai mức giá của từng mã"><thead><tr><th>Mã</th><th className="num">Giá nay</th><th>Tăng tới</th><th>Giảm tới</th><th></th></tr></thead>
        <tbody>{rows.map(([s, c]) => <tr key={s}><td data-label="Mã">{s}</td><td data-label="Giá nay" className="num">{c.price ? formatVnd(c.price) : "chưa có"}</td>
          <td data-label="Tăng tới">{c.levels?.up ? `${formatVnd(c.levels.up)}${c.levels.up_action && `: ${c.levels.up_action}`}` : "chưa đặt"}</td><td data-label="Giảm tới">{c.levels?.down ? `${formatVnd(c.levels.down)}${c.levels.down_action && `: ${c.levels.down_action}`}` : "chưa đặt"}</td>
          <td><button type="button" className="btn" aria-label={`Đặt hai mức ${s}`} onClick={() => open(s)}>{c.levels ? "Sửa" : "Đặt"}</button>{c.levels && <>{" "}<button type="button" className="btn" disabled={busy} aria-label={`Bật cảnh báo ${s}`} onClick={() => void alert(s, c.levels!)}>Bật cảnh báo</button></>}</td></tr>)}</tbody></table>}
      {symbol && <form className="formgrid" aria-label={`Hai mức giá của ${symbol}`} onSubmit={(e) => void submit(e)}>
        <label className="field">{symbol} tăng tới (đồng)<input aria-label="Tăng tới (đồng)" inputMode="numeric" value={form.up} onChange={(e) => setForm({ ...form, up: groupDigitsInput(e.target.value) })} /></label>
        <label className="field">thì làm gì<input aria-label="Khi tăng tới thì làm gì" maxLength={300} value={form.up_action} onChange={(e) => setForm({ ...form, up_action: e.target.value })} /></label>
        <label className="field">{symbol} giảm tới (đồng)<input aria-label="Giảm tới (đồng)" inputMode="numeric" value={form.down} onChange={(e) => setForm({ ...form, down: groupDigitsInput(e.target.value) })} /></label>
        <label className="field">thì làm gì<input aria-label="Khi giảm tới thì làm gì" maxLength={300} value={form.down_action} onChange={(e) => setForm({ ...form, down_action: e.target.value })} /></label>
        <button type="submit" className="btn primary" disabled={busy}>Lưu hai mức</button><button type="button" className="btn" onClick={() => setSymbol(null)}>Đóng</button>
      </form>}
      {note && <p className={note.ok ? "caption" : "errors"} role={note.ok ? "status" : "alert"}>{note.text}</p>}
      <p className="caption">Hai mức do bạn đặt, để trống cả hai là bỏ. Bật cảnh báo thì Telegram nhắc trong phiên khi giá chạm; ứng dụng không đặt lệnh.</p>
    </>
  );
}
