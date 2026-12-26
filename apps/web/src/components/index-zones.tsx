"use client";
import { type FormEvent, useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDecimal, formatVnd, parseMoneyInput, percent } from "../lib/format";

type Reach = { level: string; change: string; effect: string | null };
export type ZoneRow = { floor: string | null; ceiling: string | null; stocks: number; reason: string; sessions: number; reach: Reach | null };
export type View = { version: number; plan: { zones: { floor: string | null; stocks: number; reason: string }[] } | null;
  view: { now: { date: string; value: string; zone: number; since: string; sessions: number } | null; rows: ZoneRow[] } | null;
  position: { percent: number; allowed: string; room: string | null; over: string | null } | null; budget_status: string; cap: string | null; beta: string | null; beta_missing: string[]; held: string; unpriced: string[];
  index: { date: string; value: string; peak: string } | null };
type After = { date: string; index_level: string; low: string; high: string; index: string; count: number };
export type Falls = { after: number; stocks: number; rows: (After & { bottom: After | null })[] };
type Line = { floor: string; stocks: string; reason: string };

const MIN = 2, MAX = 6;
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const points = (v: string) => formatDecimal(v, 0);
const signed = (v: string) => `${Number(v) > 0 ? "+" : ""}${percent(v)}`;

export function edges(r: { floor: string | null; ceiling: string | null }): string {
  if (r.ceiling === null) return `Từ ${points(r.floor!)} trở lên`;
  return r.floor === null ? `Dưới ${points(r.ceiling)}` : `${points(r.floor)} đến dưới ${points(r.ceiling)}`;
}

/** What is typed to the API's shape, the last line having no floor; a refusal names the line. */
export function readLines(lines: Line[]): { zones: { floor: string | null; stocks: number; reason: string }[] } | { error: string } {
  const zones: { floor: string | null; stocks: number; reason: string }[] = [];
  for (const [i, l] of lines.entries()) {
    const last = i === lines.length - 1, floor = last ? null : parseMoneyInput(l.floor), before = zones[i - 1]?.floor;
    if (!last && (floor === null || Number(floor) <= 0)) return { error: `Vùng ${i + 1}: nhập mức điểm thấp nhất.` };
    if (!last && before && Number(floor) >= Number(before)) return { error: `Vùng ${i + 1}: mức điểm phải thấp hơn vùng trên.` };
    if (!/^\d{1,3}$/.test(l.stocks.trim()) || Number(l.stocks) > 100) return { error: `Vùng ${i + 1}: tỷ lệ là số nguyên từ 0 đến 100.` };
    zones.push({ floor, stocks: Number(l.stocks), reason: l.reason.trim() });
  }
  return { zones };
}

/** Bands every tenth under the year's highest close, rounded to ten points; the shares stay the owner's to fill. */
export const fromPeak = (peak: string): Line[] => [...[0.9, 0.8, 0.7].map((k) => ({ floor: points(String(Math.round(Number(peak) * k / 10) * 10)), stocks: "", reason: "" })), { floor: "", stocks: "", reason: "" }];

/** Counted from the rows, so a new fall changes the sentence by itself. */
export function fallsText(f: Falls): string {
  const behind = f.rows.filter((r) => Number(r.high) < Number(r.low)).length, fromLow = f.rows.filter((r) => r.bottom), ahead = fromLow.filter((r) => Number(r.bottom!.high) > Number(r.bottom!.low)).length;
  return `Mua ngay phiên VN-Index vừa giảm 20%: nhóm beta cao thua nhóm beta thấp ${behind}/${f.rows.length} lần. Mua đúng đáy: nhóm beta cao hơn ${ahead}/${fromLow.length} lần, nhưng ngày đó không ai biết là đáy.`;
}

function FallsTable() {
  const [falls, setFalls] = useState<Falls | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<Falls>("index-zones/falls").then((v) => { if (live) setFalls(v); }, (e) => { if (live) setError(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  if (error) return <p className="errors" role="alert">{error}</p>;
  if (!falls) return <p className="muted fx-loading" role="status">Đang tải các đợt giảm…</p>;
  return (
    <>
      <h3>Thị trường rơi sâu thì dồn vào mã beta cao?</h3>
      {falls.rows.length === 0 ? <p className="muted">Kho chưa đủ giá để tính các đợt giảm từ 20%.</p> : <>
        <p data-testid="iz-falls">{fallsText(falls)}</p>
        <table className="fv-table" aria-label="Beta cao và beta thấp sau mỗi đợt giảm"><thead><tr><th>Mua ngày</th><th className="num">VN-Index</th><th className="num">Beta thấp</th><th className="num">Beta cao</th><th className="num">VN-Index sau đó</th></tr></thead>
          <tbody>{falls.rows.flatMap((r) => [{ ...r, name: "vừa giảm 20%" }, ...(r.bottom ? [{ ...r.bottom, name: "đúng đáy" }] : [])]).map((r) => <tr key={`${r.name}${r.date}`}><td data-label="Mua ngày">{dmy(r.date)}, {r.name}</td><td data-label="VN-Index" className="num">{points(r.index_level)}</td>
            <td data-label="Beta thấp" className="num">{signed(r.low)}</td><td data-label="Beta cao" className="num">{signed(r.high)}</td><td data-label="VN-Index sau đó" className="num">{signed(r.index)}</td></tr>)}</tbody></table>
        <p className="caption">Mức tăng bình quân sau {falls.after} phiên của một phần ba số mã có beta thấp nhất và cao nhất, beta đo trên 250 phiên trước đó, giá đã điều chỉnh. Lấy {falls.stocks} mã VN100 hiện nay nên thiếu các mã đã bị loại. Vài đợt chưa đủ để thành quy tắc.</p>
      </>}
    </>
  );
}

function PlanForm({ view, save }: { view: View; save: (zones: object) => Promise<string | null> }) {
  const [lines, setLines] = useState<Line[]>(() => view.plan ? view.plan.zones.map((z) => ({ floor: z.floor ? points(z.floor) : "", stocks: String(z.stocks), reason: z.reason })) : view.index ? fromPeak(view.index.peak) : [{ floor: "", stocks: "", reason: "" }, { floor: "", stocks: "", reason: "" }]);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const edit = (i: number, c: Partial<Line>) => { setLines(lines.map((l, k) => (k === i ? { ...l, ...c } : l))); setNote(null); };
  async function submit(e: FormEvent) {
    e.preventDefault();
    const read = readLines(lines);
    if ("error" in read) return setNote({ ok: false, text: read.error });
    setBusy(true);
    const failed = await save(read);
    setBusy(false);
    setNote(failed ? { ok: false, text: failed } : { ok: true, text: "Đã lưu." });
  }
  return (
    <form aria-label="Đặt vùng VN-Index" onSubmit={(e) => void submit(e)}>
      <table className="fv-table ap-in" aria-label="Các vùng bạn đặt"><thead><tr><th>Vùng</th><th>Từ mức điểm</th><th>Dùng bao nhiêu hạn mức cổ phiếu (%)</th><th>Vì sao</th><th></th></tr></thead>
        <tbody>{lines.map((l, i) => { const last = i === lines.length - 1; return <tr key={i}><td data-label="Vùng">{i + 1}</td>
          <td data-label="Từ mức điểm">{last ? <span className="muted">thấp hơn các vùng trên</span> : <input inputMode="decimal" aria-label={`Vùng ${i + 1}: từ mức điểm`} value={l.floor} onChange={(e) => edit(i, { floor: e.target.value })} />}</td>
          <td data-label="Dùng bao nhiêu hạn mức (%)"><input inputMode="numeric" aria-label={`Vùng ${i + 1}: tỷ lệ cổ phiếu (%)`} value={l.stocks} onChange={(e) => edit(i, { stocks: e.target.value })} /></td>
          <td data-label="Vì sao"><input aria-label={`Vùng ${i + 1}: vì sao`} maxLength={300} value={l.reason} onChange={(e) => edit(i, { reason: e.target.value })} /></td>
          <td>{!last && lines.length > MIN && <button type="button" className="btn" aria-label={`Bỏ vùng ${i + 1}`} onClick={() => { setLines(lines.filter((_, k) => k !== i)); setNote(null); }}>Bỏ</button>}</td></tr>; })}</tbody></table>
      <div className="actions"><button type="submit" className="btn primary" disabled={busy}>Lưu các vùng</button>
        {lines.length < MAX && <button type="button" className="btn" onClick={() => setLines([...lines.slice(0, -1), { floor: "", stocks: "", reason: "" }, lines[lines.length - 1]])}>Thêm vùng</button>}
        {view.index && <button type="button" className="btn" onClick={() => { setLines(fromPeak(view.index!.peak)); setNote(null); }}>Điền mức điểm theo đỉnh một năm</button>}</div>
      {note && <p className={note.ok ? "caption" : "errors"} role={note.ok ? "status" : "alert"}>{note.text}</p>}
    </form>
  );
}

/** Kịch bản VN-Index (My Portfolio buổi 5, bài tập 1): the owner's bands of the index with the share of the stock budget for each. */
export function IndexZones() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("index-zones").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  async function save(body: object): Promise<string | null> {
    try { setView(await api<View>("index-zones", { method: "PUT", body: { ...body, expected_version: view!.version, request_id: requestId() } })); return null; } catch (e) { return e instanceof ApiError ? e.failure.message : "Lỗi lưu."; }
  }
  const now = view?.view?.now, here = now ? view!.view!.rows[now.zone] : null, spot = view?.position;
  return (
    <section className="surface" aria-label="Kịch bản VN-Index của bạn">
      <h2>Kịch bản VN-Index của bạn</h2>
      <p className="caption">Bài tập My Portfolio buổi 5: đặt trước các vùng điểm và mức cổ phiếu cho từng vùng, để khi thị trường tới đó bạn làm theo kế hoạch thay vì theo cảm xúc.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && <>
        {view.index ? <p>VN-Index {formatDecimal(view.index.value, 2)} điểm ({dmy(view.index.date)}), đỉnh một năm {formatDecimal(view.index.peak, 2)}.</p> : <p className="notice">Chưa có giá VN-Index trong kho.</p>}
        {now && here && <p data-testid="iz-now"><strong>Đang ở vùng {now.zone + 1}: {edges(here).toLowerCase()}</strong>, {now.sessions} phiên từ {dmy(now.since)}. Bạn đặt dùng {here.stocks}% hạn mức cổ phiếu{here.reason && `, vì: ${here.reason}`}.</p>}
        {now && (spot ? <p data-testid="iz-position">{here!.stocks}% của hạn mức {formatVnd(view.cap!)} là {formatVnd(spot.allowed)}; {spot.room !== null ? `bạn còn ${formatVnd(spot.room)} trong mức của vùng` : `bạn đang giữ nhiều hơn mức của vùng ${formatVnd(spot.over!)}`}.</p>
          : <p className="notice">{view.budget_status === "no_risk" ? "Chưa có nhóm rủi ro nên chưa có hạn mức cổ phiếu để so." : "Chưa có Tháp tài sản nên chưa có hạn mức cổ phiếu để so."}</p>)}
        {now && <><h3>Nếu VN-Index tới các vùng khác</h3>
          <table className="fv-table" aria-label="Nếu VN-Index tới các vùng khác"><thead><tr><th>Vùng</th><th className="num">Dùng hạn mức</th><th className="num">VN-Index phải đổi</th><th className="num">Cổ phiếu của bạn đổi khoảng</th><th className="num">Số phiên trong một năm qua</th></tr></thead>
            <tbody>{view.view!.rows.map((r, i) => <tr key={i}><td data-label="Vùng">{i + 1}. {edges(r)}{i === now.zone && <>{" "}<span className="pill good">đang ở đây</span></>}</td><td data-label="Dùng hạn mức" className="num">{r.stocks}%</td>
              <td data-label="VN-Index phải đổi" className="num">{r.reach ? signed(r.reach.change) : "—"}</td><td data-label="Cổ phiếu của bạn đổi khoảng" className="num">{!r.reach ? "—" : r.reach.effect === null ? "chưa tính được" : formatVnd(r.reach.effect)}</td>
              <td data-label="Số phiên trong một năm qua" className="num">{r.sessions}</td></tr>)}</tbody></table>
          <p className="caption">{view.beta ? `Ước tính = cổ phiếu đang nắm × beta danh mục (${formatDecimal(view.beta, 2)}) × phần VN-Index phải đổi để chạm mép gần nhất của vùng. Thực tế có thể khác nhiều, nhất là khi thị trường rơi nhanh.` : `Chưa ước tính được vì ${view.beta_missing.length ? `thiếu beta của ${view.beta_missing.join(", ")}` : "chưa có cổ phiếu nào có giá"}.`}
            {view.unpriced.length > 0 && ` Chưa có giá: ${view.unpriced.join(", ")}.`}</p></>}
        <PlanForm view={view} save={save} />
        <p className="caption">Khi đã lưu, bạn được nhắc qua Telegram lúc VN-Index đóng cửa ở vùng khác đủ 3 phiên. Hạn mức lấy từ Vốn dành cho cổ phiếu ở Hồ sơ &amp; rủi ro. Khác với Kịch bản giải ngân P × Q: phần đó xét định giá và dòng tiền, phần này theo mức điểm. Hai phần có thể ra hai tỷ lệ khác nhau.</p>
        <FallsTable />
      </>}
    </section>
  );
}
