"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDecimal, hanoiDate, parseMoneyInput } from "../lib/format";

type Kind = "at" | "touch" | "bottom" | "top";
type Point = { date: string; value: string };
type Fields = { who: string; text: string; metric: string; kind: Kind; made_on: string; due: string; low: string | null; high: string | null; level: string | null;
  direction: "up" | "down" | null; window_from: string | null; window_to: string | null };
export type Forecast = Fields & { id: string; entered_on: string; metric_name: { label: string; unit: string };
  result: { status: "right" | "wrong" | "waiting" | "unknown"; leaning: boolean | null; reason: string | null; decided_by: Point | null; latest: Point | null } };
type Person = { who: string; right: number; wrong: number; waiting: number; unknown: number };
type View = { version: number; forecasts: Forecast[]; people: Person[]; metrics: { id: string; label: string; unit: string; latest: Point }[] };

const STATUS = { right: ["Đúng", "good"], wrong: ["Sai", "bad"], waiting: ["Đang chờ", ""], unknown: ["Chưa chấm được", ""] } as const;
const REASON: Record<string, string> = { no_figures: "Kho chưa có số của chỉ số này.", gap_at_due: "Kho không có số nào trong 45 ngày trước ngày chấm.",
  late_start: "Kho chỉ có số từ sau ngày dự báo quá 45 ngày, nên không biết trọn khoảng thời gian." };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
/** A stored figure without its needless zeros, at most two decimals, with its unit. */
const figure = (v: string, unit: string) => { const s = formatDecimal(v, 2).replace(/,?0+$/, (z) => (z.startsWith(",") ? "" : z)).replace(/(,\d)0$/, "$1"); return unit.startsWith("%") ? `${s}${unit}` : `${s}${unit ? ` ${unit}` : ""}`; };

/** What would make the forecast right, in words. */
export function ruleText(f: Pick<Forecast, "kind" | "low" | "high" | "level" | "direction" | "window_from" | "window_to" | "due" | "metric_name">): string {
  const { label, unit } = f.metric_name, n = (v: string) => figure(v, unit);
  switch (f.kind) {
    case "at": return `${label} vào ngày ${dmy(f.due)} ${f.low !== null && f.high !== null ? `từ ${n(f.low)} đến ${n(f.high)}` : f.low !== null ? `từ ${n(f.low)} trở lên` : `từ ${n(f.high!)} trở xuống`}`;
    case "touch": return `${label} ${f.direction === "up" ? "lên tới" : "xuống tới"} ${n(f.level!)} trước hết ngày ${dmy(f.due)}`;
    default: return `${label} có mức ${f.kind === "bottom" ? "thấp" : "cao"} nhất (tính đến ${dmy(f.due)}) rơi vào ${dmy(f.window_from!)}–${dmy(f.window_to!)}`;
  }
}

/** What the figures say so far, or what settled it. */
export function resultText(f: Forecast): string {
  const { result: r, metric_name: m } = f, at = (p: Point) => `${figure(p.value, m.unit)} (${dmy(p.date)})`;
  if (r.status === "unknown") return REASON[r.reason ?? ""] ?? "Chưa chấm được.";
  const extreme = f.kind === "bottom" ? "Mức thấp nhất" : "Mức cao nhất";
  if (r.status !== "waiting") return f.kind === "at" ? `Số để chấm: ${at(r.decided_by!)}.` : f.kind === "touch" ? (r.decided_by ? `Chạm mức này: ${at(r.decided_by)}.` : "Không lần nào chạm mức này.") : `${extreme}: ${at(r.decided_by!)}.`;
  if (f.kind === "touch") return `Chưa chạm. Mới nhất: ${r.latest ? at(r.latest) : "chưa có"}.`;
  if (f.kind === "at") return `Mới nhất: ${r.latest ? at(r.latest) : "chưa có"}${r.leaning === null ? "" : r.leaning ? ", đang nằm trong mức dự báo" : ", đang nằm ngoài mức dự báo"}.`;
  return r.decided_by ? `${extreme} đến nay: ${at(r.decided_by)}${r.leaning === null ? "; khoảng dự báo chưa bắt đầu" : r.leaning ? ", đang nằm trong khoảng dự báo" : ", đang nằm ngoài khoảng dự báo"}.` : "Chưa có số nào từ ngày dự báo.";
}

export type Form = { who: string; text: string; metric: string; symbol: string; kind: Kind; made_on: string; due: string; low: string; high: string; level: string; direction: "up" | "down"; window_from: string; window_to: string };
/** "4,5", "1.800" or "-1,5"; "4.5" is read as 4,5, never as 45. */
const signedInput = (raw: string) => {
  const t = raw.trim(), neg = /^[-−]/.test(t), bare = (neg ? t.slice(1) : t).replace(/^(\d+)\.(\d{1,2})$/, "$1,$2"), v = parseMoneyInput(bare);
  return v === null ? null : neg ? `-${v}` : v;
};

export function readForecast(f: Form, today: string): { ok: Fields } | { error: string } {
  if (!f.who.trim() || !f.text.trim()) return { error: "Nhập người dự báo và nội dung dự báo." };
  const symbol = f.symbol.trim().toUpperCase();
  if (f.metric === "S" && !/^[A-Z0-9]{1,10}$/.test(symbol)) return { error: "Nhập mã HOSE, ví dụ FPT." };
  if (!f.made_on || !f.due) return { error: "Chọn ngày dự báo và ngày chấm." };
  if (f.made_on > today) return { error: "Ngày dự báo không được sau hôm nay." };
  if (f.due <= today) return { error: "Ngày chấm phải sau hôm nay." };
  const base: Fields = { who: f.who.trim(), text: f.text.trim(), metric: f.metric === "S" ? `S:${symbol}` : f.metric, kind: f.kind, made_on: f.made_on, due: f.due, low: null, high: null, level: null, direction: null,
    window_from: null, window_to: null };
  if (f.kind === "at") {
    const low = f.low.trim() ? signedInput(f.low) : null, high = f.high.trim() ? signedInput(f.high) : null;
    if ((f.low.trim() && low === null) || (f.high.trim() && high === null) || (low === null && high === null)) return { error: "Nhập ít nhất một mức số: từ, đến, hoặc cả hai." };
    if (low !== null && high !== null && Number(low) > Number(high)) return { error: "Mức \"từ\" phải nhỏ hơn hoặc bằng mức \"đến\"." };
    return { ok: { ...base, low, high } };
  }
  if (f.kind === "touch") {
    const level = signedInput(f.level);
    return level === null ? { error: "Nhập mức sẽ chạm." } : { ok: { ...base, level, direction: f.direction } };
  }
  if (!f.window_from || !f.window_to || f.window_from > f.window_to || f.window_from < f.made_on || f.window_to > f.due) return { error: "Khoảng ngày phải nằm giữa ngày dự báo và ngày chấm." };
  return { ok: { ...base, window_from: f.window_from, window_to: f.window_to } };
}

const EMPTY: Form = { who: "", text: "", metric: "VNINDEX", symbol: "", kind: "at", made_on: "", due: "", low: "", high: "", level: "", direction: "up", window_from: "", window_to: "" };

/** Sổ dự báo (26/12/2026): what someone said would happen, settled later by the stored figures. */
export function ForecastBook() {
  const [view, setView] = useState<View | null>(null);
  const [form, setForm] = useState<Form>(() => ({ ...EMPTY, made_on: hanoiDate() }));
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const fail = (e: unknown, fallback: string) => setMessage(e instanceof ApiError ? e.failure.message : fallback);
  useEffect(() => {
    let live = true;
    api<View>("journal/forecasts").then((v) => { if (live) setView(v); }, (e) => { if (live) fail(e, "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const edit = (change: Partial<Form>) => setForm((f) => ({ ...f, ...change }));
  async function send(path: string, body: object, then?: () => void) {
    if (!view) return;
    setBusy(true);
    try { setView(await api<View>(path, { method: "POST", body: { ...body, expected_version: view.version, request_id: requestId() } })); setMessage(null); then?.(); }
    catch (e) { fail(e, "Lỗi lưu."); } finally { setBusy(false); }
  }
  function add() {
    const read = readForecast(form, hanoiDate());
    if ("error" in read) { setMessage(read.error); return; }
    void send("journal/forecasts", { forecast: read.ok }, () => setForm((f) => ({ ...EMPTY, who: f.who, made_on: f.made_on })));  // the next one is often the same person's
  }
  const chosen = view?.metrics.find((m) => m.id === form.metric);
  const input = (label: string, key: "low" | "high" | "level", placeholder: string) => <label className="field">{label}<input inputMode="decimal" value={form[key]} placeholder={placeholder} onChange={(e) => edit({ [key]: e.target.value })} /></label>;
  const day = (label: string, key: "made_on" | "due" | "window_from" | "window_to") => <label className="field">{label}<input type="date" value={form[key]} onChange={(e) => edit({ [key]: e.target.value })} /></label>;
  return (
    <section className="surface" aria-label="Sổ dự báo">
      <h2>Sổ dự báo</h2>
      <p className="caption">Ghi lại dự báo của chuyên gia, podcast hoặc của chính bạn theo cách chấm được. Đến hạn, ứng dụng tự chấm đúng hay sai bằng số trong kho và nhắn Telegram (khi bật gửi theo lịch). Đã ghi thì không sửa được, chỉ xóa.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && <>
        {view.people.length > 0 && <table className="fv-table" aria-label="Kết quả từng người">
          <thead><tr><th>Người dự báo</th><th className="num">Đúng / đã chấm</th><th className="num">Đang chờ</th><th className="num">Chưa chấm được</th></tr></thead>
          <tbody>{view.people.map((p) => <tr key={p.who}><td data-label="Người dự báo">{p.who}</td><td data-label="Đúng / đã chấm" className="num">{p.right}/{p.right + p.wrong}</td>
            <td data-label="Đang chờ" className="num">{p.waiting}</td><td data-label="Chưa chấm được" className="num">{p.unknown}</td></tr>)}</tbody>
        </table>}
        {view.forecasts.length === 0 && <p className="muted">Chưa có dự báo nào.</p>}
        <ul className="co-list" aria-label="Các dự báo">{view.forecasts.map((f) => <li key={f.id} aria-label={f.text}>
          <div className="row"><span className={`pill ${STATUS[f.result.status][1]}`}>{STATUS[f.result.status][0]}</span><strong>{f.text}</strong>
            <button type="button" className="btn" disabled={busy} aria-label={`Xóa dự báo ${f.text}`} onClick={() => { if (window.confirm("Xóa dự báo này? Không khôi phục được.")) void send("journal/forecasts/remove", { id: f.id }); }}>Xóa</button></div>
          <div>{f.who}, {dmy(f.made_on)}{f.entered_on !== f.made_on && <span className="muted"> (ghi vào sổ {dmy(f.entered_on)})</span>}. Đúng nếu {ruleText(f)}.</div>
          <div className="caption">{resultText(f)}</div></li>)}</ul>
        <details><summary>Ghi một dự báo</summary>
          <form onSubmit={(e) => { e.preventDefault(); add(); }}>
            <div className="formgrid">
              <label className="field">Ai dự báo<input value={form.who} maxLength={80} placeholder="ví dụ: tên podcast, hoặc Tôi" onChange={(e) => edit({ who: e.target.value })} /></label>
              <label className="field">Nội dung<input value={form.text} maxLength={500} placeholder="ví dụ: VN-Index tạo đáy nửa đầu 2027" onChange={(e) => edit({ text: e.target.value })} /></label>
              <label className="field">Chỉ số để chấm<select value={form.metric} onChange={(e) => edit({ metric: e.target.value })}>
                {view.metrics.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}{!view.metrics.some((m) => m.id === "VNINDEX") && <option value="VNINDEX">VN-Index</option>}<option value="S">Giá một mã HOSE</option></select></label>
              {form.metric === "S" && <label className="field">Mã<input value={form.symbol} maxLength={10} placeholder="FPT" onChange={(e) => edit({ symbol: e.target.value })} /></label>}
              <label className="field">Cách chấm<select value={form.kind} onChange={(e) => edit({ kind: e.target.value as Kind })}>
                <option value="at">Mức vào đúng ngày chấm</option><option value="touch">Chạm một mức trước ngày chấm</option><option value="bottom">Đáy rơi vào một khoảng ngày</option><option value="top">Đỉnh rơi vào một khoảng ngày</option></select></label>
              {day("Ngày dự báo", "made_on")}
              {form.kind === "at" && <>{input("Từ (bỏ trống nếu không có)", "low", "ví dụ 1.800")}{input("Đến (bỏ trống nếu không có)", "high", "ví dụ 2.000")}</>}
              {form.kind === "touch" && <><label className="field">Hướng<select value={form.direction} onChange={(e) => edit({ direction: e.target.value as "up" | "down" })}><option value="up">lên tới</option><option value="down">xuống tới</option></select></label>
                {input("Mức", "level", "ví dụ 2.000")}</>}
              {(form.kind === "bottom" || form.kind === "top") && <>{day("Khoảng ngày, từ", "window_from")}{day("Khoảng ngày, đến", "window_to")}</>}
              {day("Ngày chấm", "due")}
            </div>
            {form.metric === "S" ? <p className="caption">Giá tính bằng nghìn đồng, đã điều chỉnh cổ tức và chia tách; khi có cổ tức, nguồn tính lại cả giá các ngày trước đó.</p>
              : chosen && <p className="caption">Mới nhất: {figure(chosen.latest.value, chosen.unit)} ({dmy(chosen.latest.date)}).</p>}
            {(form.kind === "bottom" || form.kind === "top") && <p className="caption">Ngày chấm nên muộn hơn khoảng ngày ít nhất vài tháng: chỉ biết đó là {form.kind === "bottom" ? "đáy" : "đỉnh"} khi đã thấy phần sau.</p>}
            <div className="actions"><button type="submit" className="btn" disabled={busy}>Ghi vào sổ</button></div>
          </form>
        </details>
        <p className="caption">Dự báo được chấm khi kho có số của ngày sau ngày chấm. Vài dự báo đúng hay sai chưa nói lên tài dự báo của một người. Không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
