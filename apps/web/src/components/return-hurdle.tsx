"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatRatio, formatVnd, parseMoneyInput } from "../lib/format";

type Status = "above" | "between" | "below" | "early" | "opening" | "no_price" | "no_rate" | "blocked";
export type HurdleRow = { symbol: string; since: string; days: number; put_in: string; gain: string | null; ratio: string | null; deposit: string | null; needed: string | null;
  over: string | null; status: Status };
type Counts = { above: number; between: number; below: number };
type View = { version: number; premium: string | null; rate: string | null; rate_date: string | null; rows: HurdleRow[]; counts: Counts };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const pct = (v: string) => `${v.replace(".", ",")}%`;
const tone = (v: string | null) => (v === null || v === "0" ? "" : v.startsWith("-") ? "negative" : "positive");
const abs = (v: string) => v.replace("-", "");

export function readPremium(raw: string): { ok: string | null } | { error: string } {
  if (!raw.trim()) return { ok: null };
  const v = parseMoneyInput(raw);
  return v === null || Number(v) > 50 ? { error: "Phần bù rủi ro: nhập số từ 0 đến 50, hoặc để trống." } : { ok: v };
}

export function verdictText(r: HurdleRow): string {
  switch (r.status) {
    case "above": return r.needed === null ? `hơn tiền gửi ${formatVnd(r.over)}` : `đạt mức bạn đòi hỏi, dư ${formatVnd(r.over)}`;
    case "between": return `hơn tiền gửi, thiếu ${formatVnd(abs(r.over!))} so với mức bạn đòi hỏi`;
    case "below": return `kém tiền gửi ${formatVnd((BigInt(r.deposit!) - BigInt(r.gain!)).toString())}`;
    case "early": return `chưa kết luận: mới nắm ${r.days} ngày`;
    case "opening": return "chưa kết luận: có từ số dư đầu kỳ, không biết ngày mua";
    case "no_price": return "chưa tính được: chưa có giá";
    case "no_rate": return "chưa so được: chưa có lãi tiền gửi 12 tháng ở trang Vĩ mô";
    case "blocked": return "chưa tính được: có sự kiện doanh nghiệp sổ chưa hỗ trợ";
  }
}

export function countsText(c: Counts, premium: boolean): string {
  const all = c.above + c.between + c.below;
  if (all === 0) return "Chưa mã nào đủ điều kiện để kết luận.";
  return `Trong ${all} mã đã nắm từ 12 tháng: ${premium ? `${c.above} mã đạt mức bạn đòi hỏi, ${c.between} mã chỉ hơn tiền gửi` : `${c.above} mã hơn tiền gửi`}, ${c.below} mã kém tiền gửi.`;
}

/** Từng mã so với gửi tiết kiệm (26/12/2026): what each ticker held really made against the same money in a deposit on the same days. */
export function ReturnHurdle({ ledgerVersion }: { ledgerVersion?: number }) {
  const [view, setView] = useState<View | null>(null);
  const [premium, setPremium] = useState<string | null>(null);  // null until typed: the stored one shows
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let live = true;
    api<View>("return-hurdle").then((v) => { if (live) { setView(v); setMessage(null); } }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [ledgerVersion]);
  const shown = premium ?? view?.premium?.replace(".", ",") ?? "";
  async function save() {
    if (!view) return;
    const read = readPremium(shown);
    if ("error" in read) { setMessage(read.error); return; }
    setBusy(true);
    try {
      setView(await api<View>("return-hurdle", { method: "PUT", body: { premium: read.ok, expected_version: view.version, request_id: requestId() } }));
      setPremium(null); setMessage(null);
    } catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); } finally { setBusy(false); }
  }
  const asked = view?.premium != null;
  return (
    <section className="surface" aria-label="Từng mã so với gửi tiết kiệm">
      <h2>Từng mã so với gửi tiết kiệm</h2>
      <p className="caption">Mỗi mã đang nắm đã lãi thật bao nhiêu, gồm cả cổ tức, so với gửi đúng số tiền đó, đúng những ngày đó vào sổ tiết kiệm 12 tháng, và so với mức đó cộng phần bù rủi ro bạn đòi hỏi.</p>
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && <>
        <form className="eb-form" onSubmit={(e) => { e.preventDefault(); void save(); }}>
          <label className="field">Phần bù rủi ro bạn đòi hỏi (điểm %/năm)<input inputMode="decimal" value={shown} placeholder="trống = chỉ so với tiền gửi" onChange={(e) => setPremium(e.target.value)} /></label>
          <div className="actions"><button type="submit" className="btn" disabled={busy}>Lưu phần bù</button></div>
        </form>
        {view.rows.length === 0 ? <p className="muted">Chưa có cổ phiếu nào trong sổ.</p> : <>
          <p data-testid="rh-counts"><strong>{countsText(view.counts, asked)}</strong></p>
          <table className="fv-table" aria-label="Lãi từng mã so với gửi tiết kiệm">
            <thead><tr><th>Mã</th><th className="num">Tiền mua</th><th className="num">Lãi thật</th><th className="num">Nếu gửi tiết kiệm</th>{asked && <th className="num">Mức bạn đòi hỏi</th>}<th>Kết quả</th></tr></thead>
            <tbody>{view.rows.map((r) => <tr key={r.symbol}><td data-label="Mã"><strong>{r.symbol}</strong><div className="caption">từ {dmy(r.since)}</div></td><td data-label="Tiền mua" className="num">{formatVnd(r.put_in)}</td>
              <td data-label="Lãi thật" className={`num ${tone(r.gain)}`}>{formatVnd(r.gain)}{r.ratio && <div className="caption">{formatRatio(r.ratio, 1)} tiền mua</div>}</td>
              <td data-label="Nếu gửi tiết kiệm" className="num">{formatVnd(r.deposit)}</td>{asked && <td data-label="Mức bạn đòi hỏi" className="num">{formatVnd(r.needed)}</td>}<td data-label="Kết quả">{verdictText(r)}</td></tr>)}</tbody>
          </table>
        </>}
        <p className="caption">{view.rate && `Lãi tiền gửi 12 tháng ${pct(view.rate)}/năm (ngày ${dmy(view.rate_date!)}) được dùng cho cả kỳ, dù trước đây có thể khác. `}Chỉ tính đợt nắm hiện tại; mã mua trước khi có sổ thì tính
          từ ngày mở sổ. Lãi chưa trừ phí và thuế khi bán. Mã đã nắm dưới 12 tháng chưa kết luận. So sánh trên số đã xảy ra, không phải khuyến nghị mua bán.</p>
      </>}
      {message && <p className="errors" role="alert">{message}</p>}
    </section>
  );
}
