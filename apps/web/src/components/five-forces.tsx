"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";

// Chấm điểm 5 áp lực cạnh tranh (owner, 14/12/2026; CGBA buổi 1): the owner scores Porter's five forces once per ICB level-4 industry,
// +1 low pressure (good for margins), 0 middle, −1 high, each with its reason; every watched ticker of the industry reads the same sheet.
export type Force = { key: string; label: string; hint: string; score: -1 | 0 | 1 | null; reason: string };
export type Band = "thap" | "trung_binh" | "khoc_liet";
export type Sheet = { symbol: string; icb_code: string | null; icb_name: string | null; watched_peers: string[]; version: number; reason: string | null;
  forces: Force[]; total: number | null; band: Band | null; missing: string[] };

export const BAND: Record<Band, { text: string; tone: string }> = {
  thap: { text: "Áp lực cạnh tranh thấp: ngành tiềm năng đầu tư dài hạn", tone: "good" },
  trung_binh: { text: "Cạnh tranh trung bình", tone: "" },
  khoc_liet: { text: "Cạnh tranh khốc liệt: dễ bào mòn lợi nhuận", tone: "bad" },
};
const SCORES: { value: string; text: string }[] = [
  { value: "", text: "Chưa chấm" }, { value: "1", text: "+1 · áp lực thấp" }, { value: "0", text: "0 · trung bình" }, { value: "-1", text: "−1 · áp lực cao" }];

/** The total with its sign and band, or which forces are still to score. */
export function totalText(s: Pick<Sheet, "forces" | "total" | "band" | "missing">): string {
  if (s.total === null || s.band === null) {
    const left = s.forces.filter((f) => s.missing.includes(f.key)).map((f) => f.label.toLowerCase());
    return `Chưa đủ 5 áp lực nên chưa cộng điểm; còn thiếu: ${left.join(", ")}.`;
  }
  return `Tổng ${s.total > 0 ? "+" : s.total < 0 ? "−" : ""}${Math.abs(s.total)}/5 — ${BAND[s.band].text}.`;
}

/** The sheet to save from the rows being edited: a blank score saves as not scored. */
export function sheetOf(rows: { key: string; score: string; reason: string }[]): Record<string, { score: number | null; reason: string }> {
  return Object.fromEntries(rows.map((r) => [r.key, { score: r.score === "" ? null : Number(r.score), reason: r.reason.trim() }]));
}

export function FiveForces({ symbol }: { symbol: string }) {
  const [sheet, setSheet] = useState<Sheet | null>(null);
  const [rows, setRows] = useState<{ key: string; score: string; reason: string }[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const load = (s: Sheet) => { setSheet(s); setRows(s.forces.map((f) => ({ key: f.key, score: f.score === null ? "" : String(f.score), reason: f.reason }))); };
  useEffect(() => { api<Sheet>(`five-forces/${symbol}`).then(load, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, [symbol]);
  const title = "5 áp lực cạnh tranh của ngành";
  if (!sheet) return error ? <section className="surface" aria-label={title}><h2>{title}</h2><p className="muted">{error}</p></section> : null;

  async function save() {
    setBusy(true); setError(null); setSaved(false);
    try {
      load(await api<Sheet>(`five-forces/${symbol}`, { method: "PUT", body: { forces: sheetOf(rows), expected_version: sheet!.version, request_id: requestId() } }));
      setSaved(true);
    } catch (e) { setError(e instanceof ApiError ? e.failure.message : "Không lưu được."); } finally { setBusy(false); }
  }
  const set = (i: number, patch: Partial<{ score: string; reason: string }>) => { setSaved(false); setRows(rows.map((r, k) => (k === i ? { ...r, ...patch } : r))); };

  return (
    <section className="surface" aria-label={title}>
      <h2>{title}{sheet.icb_name ? `: ${sheet.icb_name}` : ""}</h2>
      {sheet.icb_code === null ? <p className="muted">{sheet.reason}</p> : <>
        <p className="caption">Bạn tự chấm từng áp lực theo mô hình 5 áp lực của Porter (CGBA buổi 1): +1 áp lực thấp, thuận lợi cho biên lợi nhuận; 0 trung bình;
          −1 áp lực cao. Đủ 5 áp lực mới cộng điểm: tổng trên +2 là ngành tiềm năng đầu tư dài hạn, từ −2 đến +2 cạnh tranh trung bình, dưới −2 cạnh tranh khốc
          liệt. Một phiếu cho cả ngành ICB cấp 4 (VNDirect){sheet.watched_peers.length > 0 ? `, dùng chung với ${sheet.watched_peers.join(", ")}` : ""}. Điểm và lý
          do là ý kiến của bạn; lưu trên máy, không gửi đi đâu.</p>
        <p role="status">{sheet.band && <span className={`pill ${BAND[sheet.band].tone}`}>{sheet.total! > 0 ? "+" : sheet.total! < 0 ? "−" : ""}{Math.abs(sheet.total!)}</span>}{" "}{totalText(sheet)}</p>
        <form className="formgrid" aria-label={`Chấm 5 áp lực cạnh tranh ngành ${sheet.icb_name}`} onSubmit={(ev) => { ev.preventDefault(); save(); }}>
          {sheet.forces.map((f, i) => (
            <fieldset key={f.key} className="field">
              <legend>{f.label}</legend>
              <span className="caption">{f.hint}</span>
              <label className="field">Điểm<select value={rows[i]?.score ?? ""} onChange={(e) => set(i, { score: e.target.value })}>
                {SCORES.map((s) => <option key={s.value} value={s.value}>{s.text}</option>)}</select></label>
              <label className="field">Lý do<input value={rows[i]?.reason ?? ""} maxLength={400} onChange={(e) => set(i, { reason: e.target.value })}
                placeholder="Ví dụ: ba doanh nghiệp chiếm phần lớn thị phần" /></label>
            </fieldset>))}
          <div><button type="submit" className="btn primary" disabled={busy}>Lưu phiếu chấm</button>{saved && <span className="caption"> Đã lưu.</span>}</div>
        </form>
      </>}
      {error && <p className="notice" role="alert">{error}</p>}
    </section>
  );
}
