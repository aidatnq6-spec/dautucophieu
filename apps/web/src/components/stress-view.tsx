"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatVnd } from "../lib/format";
import { ruleLabel, type Rule } from "./basket-rules";

type Row = { symbol: string; shares: number; price: string | null; value: string | null; cost: string | null; beta: string | null; beta_note?: string | null;
  oil: string | null; usd: string | null; oil_note: string | null; usd_note: string | null; rule?: Rule };
type Preset = { id: string; label: string; market: string; oil: string; usd: string };
type Tolerance = { answer: string; limit: string | null; label: string };
type Data = { rows: Row[]; presets: Preset[]; worst: { depth: string; peak: string; trough: string } | null; tolerance: Tolerance | null; threshold: string };
type Shock = { market: number; oil: number; usd: number };
type Priced = { symbol: string; value: number; move: number; change: number; notes: string[]; crossesThreshold: boolean; threshold: number | null };

const round = (x: number) => Math.round(x * 1e6) / 1e6;

/** A shock applied to each holding: beta × the VN-Index move, plus the oil and US-dollar relations where they are clear. Holdings
 * without a price, or without a beta when the VN-Index moves, are left out and named; an unclear factor is noted as not counted. */
export function applyScenario(inputs: { rows: Row[]; threshold: string; tolerance: Tolerance | null }, shock: Shock) {
  const rows: Priced[] = [];
  const excluded: { symbol: string; reason: string }[] = [];
  for (const r of inputs.rows) {
    if (r.value === null || r.price === null) { excluded.push({ symbol: r.symbol, reason: "Chưa có giá" }); continue; }
    if (shock.market !== 0 && r.beta === null) { excluded.push({ symbol: r.symbol, reason: `Thiếu beta (${r.beta_note ?? "VNDirect"})` }); continue; }
    const notes: string[] = [];
    let move = shock.market !== 0 ? Number(r.beta) * shock.market : 0;
    for (const [key, label, coeff, why] of [["oil", "Dầu", r.oil, r.oil_note], ["usd", "Đồng USD", r.usd, r.usd_note]] as const) {
      const size = shock[key];
      if (size === 0) continue;
      if (coeff === null) notes.push(`${label}: chưa tính (${why ?? "không có số"})`);
      else move += Number(coeff) * size;
    }
    move = round(move);
    if (move < -1) { move = -1; notes.push("Ước tính vượt −100%, đã chặn ở −100%"); }  // a holding cannot lose more than it is worth
    const value = Number(r.value), price = Number(r.price), cost = r.cost === null ? null : Number(r.cost);
    // Each holding is held to its basket's level; a basket that does not remind gives none.
    const own = r.rule ? r.rule.threshold ?? null : inputs.threshold;
    const threshold = own === null ? null : Number(own);
    const after = price * (1 + move);
    const pastAlready = threshold !== null && cost !== null && cost > 0 && price / cost - 1 <= -threshold;
    if (pastAlready) notes.push("Đã thấp hơn giá vốn quá ngưỡng từ trước");
    if (threshold === null && r.rule) notes.push(`Không có ngưỡng (${ruleLabel(r.rule)})`);
    const crossesThreshold = threshold !== null && cost !== null && cost > 0 && !pastAlready && after / cost - 1 <= -threshold;
    rows.push({ symbol: r.symbol, value, move, change: Math.round(value * move), notes, crossesThreshold, threshold });
  }
  const counted = rows.reduce((a, r) => a + r.value, 0);
  const uncounted = inputs.rows.filter((r) => excluded.some((e) => e.symbol === r.symbol) && r.value !== null).reduce((a, r) => a + Number(r.value), 0);
  const total = rows.reduce((a, r) => a + r.change, 0);
  const pct = counted > 0 ? total / counted : null;
  const limit = inputs.tolerance?.limit;
  // "Đến 5 triệu" includes 5 million: only a fall beyond the stated limit is over it.
  return { rows, excluded, total, pct, counted, uncounted, overTolerance: limit && pct !== null ? pct < -Number(limit) - 1e-9 : null };
}

/** Beta danh mục (CGBA buổi 6, owner 19/12/2026): each priced holding's VNDirect beta weighted by its value, and the value shares with
 * β < 1 (phòng thủ) and β > 1 (tấn công); holdings without a price or a beta are named, not filled. Null when none can be counted.
 * Shown on this page only (personal data, never sent to AI). */
export function portfolioBeta(rows: Row[]): { beta: number; defensive: number; aggressive: number; missing: string[] } | null {
  const counted = rows.filter((r) => r.value !== null && r.beta !== null);
  const total = counted.reduce((a, r) => a + Number(r.value), 0);
  if (total <= 0) return null;
  const share = (f: (b: number) => boolean) => counted.filter((r) => f(Number(r.beta))).reduce((a, r) => a + Number(r.value), 0) / total;
  return { beta: counted.reduce((a, r) => a + Number(r.value) * Number(r.beta), 0) / total, defensive: share((b) => b < 1), aggressive: share((b) => b > 1),
    missing: rows.filter((r) => !counted.includes(r)).map((r) => r.symbol) };
}

/** The portfolio beta as one sentence with what a 10% VN-Index fall means for the counted part, or null. */
export function portfolioBetaLine(b: ReturnType<typeof portfolioBeta>): string | null {
  if (!b) return null;
  const n = (x: number, d: number) => x.toLocaleString("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d });
  return `Beta danh mục ${n(b.beta, 2)} (bình quân theo giá trị, beta VNDirect): phòng thủ (β < 1) ${n(b.defensive * 100, 0)}% giá trị, `
    + `tấn công (β > 1) ${n(b.aggressive * 100, 0)}%. VN-Index giảm 10% thì phần đã tính ước giảm ${n(b.beta * 10, 1)}%.`
    + (b.missing.length ? ` Chưa tính: ${b.missing.join(", ")} (thiếu beta hoặc giá).` : "");
}

/** A percentage as typed (Vietnamese comma, a unicode or en-dash minus) as a ratio; null when empty or not a number. */
export function parsePct(raw: string): number | null {
  const text = raw.trim().replace(/[−–]/g, "-").replace(",", ".");
  if (!text) return null;
  const v = Number(text);
  return Number.isFinite(v) ? v / 100 : null;
}

/** A preset's ratio shown in the field as a percentage, without floating-point tails. */
export function percentField(ratio: string): string {
  return String(Math.round(Number(ratio) * 10000) / 100);
}

const pctText = (x: number) => `${x > 0 ? "+" : x < 0 ? "−" : ""}${Math.abs(x * 100).toLocaleString("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`;
const vnd = (x: number) => (x < 0 ? "−" : "") + formatVnd(String(Math.abs(x)));

/** Kiểm tra sức chịu đựng: a shock on the VN-Index, oil or the US dollar priced on the holdings — a linear estimate from past relations. */
export function StressView({ ledgerVersion }: { ledgerVersion?: number }) {
  const [data, setData] = useState<Data | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [fields, setFields] = useState({ market: "-20", oil: "0", usd: "0" });
  useEffect(() => { api<Data>("stress").then(setData, (e) => setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, [ledgerVersion]);
  const shock = { market: parsePct(fields.market), oil: parsePct(fields.oil), usd: parsePct(fields.usd) };
  const ready = shock.market !== null && shock.oil !== null && shock.usd !== null;
  const out = data && ready ? applyScenario(data, shock as Shock) : null;
  const pick = (p: Preset) => setFields({ market: percentField(p.market), oil: percentField(p.oil), usd: percentField(p.usd) });
  return (
    <section className="surface" aria-label="Kiểm tra sức chịu đựng">
      <h2>Kiểm tra sức chịu đựng</h2>
      <p className="caption">Ước tính tuyến tính từ quan hệ trong quá khứ, không phải dự báo: mỗi mã thay đổi = beta (VNDirect) × thay đổi VN-Index, cộng hệ số
        dầu và đồng USD (chỉ số rộng, không phải tỷ giá USD/VND) khi quan hệ 3 năm qua là rõ (trang Vĩ mô). Không có kịch bản lãi suất vì chưa đo
        được quan hệ giữa lãi suất và giá từng mã. Hệ số dầu và USD được đo riêng rẽ, nên khi cả hai cùng đổi có thể tính trùng một phần.
        Không phải khuyến nghị.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!data && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {data && (data.rows.length === 0 ? <p className="muted">Chưa có cổ phiếu trong sổ.</p> : <>
        {portfolioBetaLine(portfolioBeta(data.rows)) && <p data-testid="portfolio-beta">{portfolioBetaLine(portfolioBeta(data.rows))}</p>}
        <div className="sc-saved" role="group" aria-label="Kịch bản có sẵn">
          {data.presets.map((p) => <button key={p.id} type="button" className="btn" onClick={() => pick(p)}>{p.label}</button>)}
        </div>
        <div className="st-inputs">
          {([["market", "VN-Index (%)"], ["oil", "Giá dầu (%)"], ["usd", "Đồng USD (%)"]] as const).map(([k, label]) => <label key={k} className="field">{label}
            <input inputMode="decimal" value={fields[k]} onChange={(e) => setFields({ ...fields, [k]: e.target.value })} /></label>)}
        </div>
        {!ready && <p className="notice">Nhập số phần trăm vào cả ba ô (0 nếu không đổi), ví dụ −20 hoặc 30.</p>}
        {out && <>
          <p data-testid="stress-total"><strong>Danh mục cổ phiếu: {vnd(out.total)}{out.pct !== null && ` (${pctText(out.pct)})`}</strong>
            {" "}trên {formatVnd(String(out.counted))} được tính{out.uncounted > 0 && `; ${formatVnd(String(out.uncounted))} không tính được (xem dưới)`}.</p>
          {data.tolerance ? <p className={out.overTolerance ? "notice" : "caption"} data-testid="stress-tolerance">{data.tolerance.limit === null
            ? `Bạn khai chịu được ${data.tolerance.label.toLowerCase()} (câu 10 khảo sát rủi ro): không có giới hạn trên để so.`
            : `${out.overTolerance ? "Vượt" : "Chưa vượt"} mức bạn khai chịu được (${data.tolerance.label.toLowerCase()}, câu 10 khảo sát rủi ro)${
              out.excluded.length ? " — chỉ trên phần được tính" : ""}.`}</p>
            : <p className="caption">Chưa có khảo sát rủi ro để so mức chịu đựng.</p>}
          <div className="tablewrap"><table aria-label="Kịch bản theo mã">
            <thead><tr><th>Mã</th><th className="num">Giá trị hiện tại</th><th className="num">Thay đổi ước tính</th><th className="num">Số tiền</th><th>Ghi chú</th></tr></thead>
            <tbody>{out.rows.map((r) => <tr key={r.symbol}><td><strong>{r.symbol}</strong></td><td className="num">{formatVnd(String(r.value))}</td>
              <td className="num">{pctText(r.move)}</td><td className="num">{vnd(r.change)}</td>
              <td className="wrap">{[r.crossesThreshold && r.threshold !== null ? `Sẽ thấp hơn giá vốn quá ${pctText(-r.threshold).replace("−", "")} (Kế hoạch sụt giảm)` : "",
                ...r.notes].filter(Boolean).join("; ")}</td></tr>)}</tbody>
          </table></div>
          {out.excluded.length > 0 && <p className="caption" data-testid="stress-excluded">Không tính: {out.excluded.map((e) => `${e.symbol} (${e.reason})`).join(", ")}.</p>}
        </>}
      </>)}
    </section>
  );
}
