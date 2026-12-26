"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatRatio, formatVnd, parseMoneyInput } from "../lib/format";

type Cover = { state: "runs_out" | "lasts" | "no_need"; months: number | null } | null;
type Flow = { income: string; payment: string; peak: string; left: string; cover: Cover };
export type Layer = { id: string; before: string; after: string; share_before: string | null; share_after: string | null; target_min: string | null; target_max: string | null;
  status_before: string; status_after: string; gap_after: string | null };
type View = { net_worth: { before: string; after: string; change: string; ratio: string | null } | null; layers: Layer[] | null;
  flow: { before: Flow; after: Flow; spending: string; quick: string | null } | null; left_out: { symbol: string; reason: "no_price" | "no_beta" }[]; loans_unread: string[]; loans_apart: boolean;
  worst: { depth: string; peak: string; trough: string } | null; spending_from: { source: "cashflow" | "wealth_check"; months: string[] } | null;
  reasons: Record<"net_worth" | "layers" | "flow" | "cover" | "loans", string | null>; property_missing: string[]; unpriced: string[] };
type Key = "market" | "gold" | "crypto" | "property" | "income" | "rate_add";
type Fields = Partial<Record<Key, string>>;

const FIELDS: [Key, string, string][] = [["market", "VN-Index", "VN-Index (%)"], ["gold", "Vàng", "Giá vàng (%)"], ["crypto", "Tiền số", "Tiền số (%)"], ["property", "Bất động sản", "Bất động sản (%)"],
  ["income", "Thu nhập", "Thu nhập (%)"], ["rate_add", "Lãi vay", "Lãi vay cộng thêm (điểm %)"]];
const NAME: Record<string, string> = { reserve: "Quỹ dự phòng", cash: "Tiền", deposit: "Tiền gửi", bond: "Quỹ và trái phiếu", gold: "Vàng", stocks: "Cổ phiếu", crypto: "Tiền số" };
const REASON: Record<string, string> = { no_property_book: "chưa lưu sổ nhà đất và khoản vay", no_tower: "chưa có Tháp tài sản", property_incomplete: "sổ nhà đất và khoản vay còn dòng thiếu số",
  no_cashflow: "chưa có Thu chi hằng tháng hay Sức khỏe tài chính" };
const STATUS: Record<string, string> = { ok: "trong khung", short: "thiếu", over: "vượt" };

/** The form as the request's body; a blank is no change. */
export function readShock(fields: Fields, loansApart: boolean): { ok: Record<Key, string | null> & { loans_apart: boolean } } | { error: string } {
  const out = { loans_apart: loansApart } as Record<Key, string | null> & { loans_apart: boolean };
  for (const [key, name] of FIELDS) {
    const raw = (fields[key] ?? "").trim().replace(/[−–]/g, "-");
    if (!raw) { out[key] = null; continue; }
    const size = parseMoneyInput(raw.replace(/^[-+]/, "")), v = size === null ? null : raw.startsWith("-") ? `-${size}` : size;
    if (key === "rate_add") { if (v === null || Number(v) < 0 || Number(v) > 30) return { error: `${name}: nhập số điểm phần trăm cộng thêm từ 0 đến 30, hoặc để trống.` }; }
    else if (v === null || Number(v) < -100 || Number(v) > 1000) return { error: `${name}: nhập số phần trăm từ −100, ví dụ −20, hoặc để trống.` };
    out[key] = v;
  }
  return { ok: out };
}

export function coverText(c: Cover): string {
  if (c === null) return "chưa tính được: chưa có Sổ tài sản";
  if (c.state === "no_need") return "không phải dùng tới";
  if (c.state === "lasts") return "đủ ít nhất 10 năm";
  return c.months ? `đủ ${c.months} tháng` : "không đủ một tháng";
}

/** Each layer whose place against its target moved, in one line. */
export function layerChanges(layers: Layer[]): string[] {
  return layers.filter((l) => l.target_max !== null && l.status_before !== l.status_after)
    .map((l) => `${NAME[l.id] ?? l.id}: từ ${STATUS[l.status_before]} thành ${STATUS[l.status_after]}${l.gap_after ? ` ${formatVnd(l.gap_after)}` : ""}`);
}

const month = (iso: string) => `${iso.slice(5, 7)}/${iso.slice(0, 4)}`;

/** Thử sức chịu đựng cả nhà (26/12/2026): one shock on all that is owned and owed. Nothing is saved. */
export function HouseholdStress({ refresh }: { refresh?: string } = {}) {
  const [view, setView] = useState<View | null>(null);
  const [fields, setFields] = useState<Fields>({});
  const [apart, setApart] = useState<boolean | null>(null);  // null until the owner touches it: as Trục thời gian các mục tiêu lớn has it
  const [ran, setRan] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("household-stress").then((v) => { if (live) { setView(v); setRan(false); setMessage(null); } }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [refresh]);
  const loansApart = apart ?? view?.loans_apart ?? false;
  async function run() {
    const shock = readShock(fields, loansApart);
    if ("error" in shock) { setMessage(shock.error); return; }
    setBusy(true); setMessage(null);
    try { setView(await api<View>("household-stress", { method: "POST", body: shock.ok })); setRan(true); }
    catch (e) { setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tính."); } finally { setBusy(false); }
  }
  const v = view, w = v?.net_worth, f = v?.flow;
  const moved = v?.layers ? layerChanges(v.layers) : [];
  const change = (key: Key, value: string) => { setFields((old) => ({ ...old, [key]: value })); setRan(false); };
  return (
    <section className="surface" aria-label="Thử sức chịu đựng cả nhà">
      <h2>Thử sức chịu đựng cả nhà</h2>
      <p className="caption">Một cú sốc lên mọi thứ bạn có và nợ cùng lúc: tài sản ròng còn bao nhiêu, tiền rút được đủ bù mấy tháng hụt, lớp nào của Tháp tài sản lệch khung. Ô trống là không đổi.
        Phép thử trên số bạn đã nhập, không lưu, không phải dự báo hay khuyến nghị.</p>
      {v && <form onSubmit={(e) => { e.preventDefault(); void run(); }}>
        <div className="sc-saved" role="group" aria-label="Mức giảm VN-Index có sẵn">
          <button type="button" className="btn" onClick={() => change("market", "-20")}>VN-Index −20%</button>
          {v.worst && <button type="button" className="btn" onClick={() => change("market", String(Math.round(Number(v.worst!.depth) * 1000) / 10).replace(".", ","))}>
            Đợt giảm sâu nhất {formatRatio(v.worst.depth, 1)} ({month(v.worst.peak)}–{month(v.worst.trough)})</button>}
        </div>
        <div className="st-inputs">{FIELDS.map(([key, , label]) => <label key={key} className="field">{label}
          <input inputMode="text" value={fields[key] ?? ""} placeholder="không đổi" onChange={(e) => change(key, e.target.value)} /></label>)}</div>
        <label className="db-check"><input type="checkbox" checked={loansApart} onChange={(e) => { setApart(e.target.checked); setRan(false); }} /> Chi tiêu hằng tháng chưa gồm tiền trả nợ</label>
        <div className="actions"><button type="submit" className="btn primary" disabled={busy}>Thử cú sốc</button></div>
      </form>}
      {message && <p className="errors" role="alert">{message}</p>}
      {!v && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {v && <div data-testid="hs-result">
        {!ran && <p className="caption">Đang hiện số hiện tại. Nhập cú sốc rồi bấm Thử cú sốc.</p>}
        <table className="fv-table" aria-label="Trước và sau cú sốc">
          <thead><tr><th>Chỉ tiêu</th><th className="num">Hiện tại</th><th className="num">Sau cú sốc</th></tr></thead>
          <tbody>
            <tr><td data-label="Chỉ tiêu">Tài sản ròng</td>{w ? <><td data-label="Hiện tại" className="num">{formatVnd(w.before)}</td>
              <td data-label="Sau cú sốc" className="num" data-testid="hs-net">{formatVnd(w.after)}{w.change !== "0" && <div className="caption">{formatVnd(w.change)}{w.ratio && ` (${formatRatio(w.ratio, 1)})`}</div>}</td></>
              : <td data-label="Kết quả" colSpan={2}>Chưa tính được: {REASON[v.reasons.net_worth ?? ""] ?? "thiếu số liệu"}{v.property_missing.length > 0 && ` (${v.property_missing.join(", ")})`}</td>}</tr>
            {f ? <>
              <tr><td data-label="Chỉ tiêu">Trả nợ tháng này</td><td data-label="Hiện tại" className="num">{v.reasons.loans ? "chưa có sổ khoản vay" : formatVnd(f.before.payment)}</td><td data-label="Sau cú sốc" className="num">{v.reasons.loans ? "chưa có sổ khoản vay" : formatVnd(f.after.payment)}</td></tr>
              {!v.reasons.loans && <tr><td data-label="Chỉ tiêu">Trả nợ cao nhất 12 tháng tới</td><td data-label="Hiện tại" className="num">{formatVnd(f.before.peak)}</td><td data-label="Sau cú sốc" className="num">{formatVnd(f.after.peak)}</td></tr>}
              <tr><td data-label="Chỉ tiêu">Dư (+) hoặc hụt (−) tháng này</td><td data-label="Hiện tại" className="num">{formatVnd(f.before.left)}</td><td data-label="Sau cú sốc" className="num" data-testid="hs-left">{formatVnd(f.after.left)}</td></tr>
              <tr><td data-label="Chỉ tiêu">Tiền rút được trong 3 tháng{f.quick !== null && ` (${formatVnd(f.quick)})`} bù phần hụt</td><td data-label="Hiện tại" className="num">{coverText(f.before.cover)}</td>
                <td data-label="Sau cú sốc" className="num" data-testid="hs-cover">{coverText(f.after.cover)}</td></tr>
            </> : <tr><td data-label="Chỉ tiêu">Dòng tiền hằng tháng</td><td data-label="Kết quả" colSpan={2}>Chưa tính được: {REASON[v.reasons.flow ?? ""] ?? "thiếu số liệu"}</td></tr>}
          </tbody>
        </table>
        {ran && (v.layers ? <p data-testid="hs-layers">{moved.length ? `Tháp tài sản đổi trạng thái: ${moved.join("; ")}.` : "Không lớp nào của Tháp tài sản đổi trạng thái so với khung."}</p>
          : <p className="caption">Chưa so được với Tháp tài sản: {REASON[v.reasons.layers ?? ""] ?? "thiếu số liệu"}.</p>)}
        {v.layers && <details className="mc-table"><summary>Xem từng lớp của Tháp tài sản</summary><table className="fv-table" aria-label="Các lớp trước và sau cú sốc">
          <thead><tr><th>Lớp</th><th className="num">Hiện tại</th><th className="num">Sau cú sốc</th><th className="num">Khung</th></tr></thead>
          <tbody>{v.layers.map((l) => <tr key={l.id}><td data-label="Lớp">{NAME[l.id] ?? l.id}</td><td data-label="Hiện tại" className="num">{formatVnd(l.before)}{l.share_before && <div className="caption">{formatRatio(l.share_before, 1)}</div>}</td>
            <td data-label="Sau cú sốc" className="num">{formatVnd(l.after)}{l.share_after && <div className="caption">{formatRatio(l.share_after, 1)}</div>}</td>
            <td data-label="Khung" className="num">{l.target_max === null ? "—" : `${formatRatio(l.target_min, 0)}–${formatRatio(l.target_max, 0)}`}</td></tr>)}</tbody></table></details>}
        {v.left_out.length > 0 && <p className="notice">Giữ nguyên vì thiếu số: {v.left_out.map((x) => `${x.symbol} (${x.reason === "no_beta" ? "chưa có beta" : "chưa có giá"})`).join(", ")}.</p>}
        {v.unpriced.length > 0 && <p className="notice">Chưa có giá nên chưa tính vào tài sản ròng: {v.unpriced.join(", ")}.</p>}
        {v.loans_unread.length > 0 && <p className="notice">Chưa tính được khoản trả, cần dư nợ, lãi và số tháng còn lại: {v.loans_unread.join(", ")}.</p>}
        <p className="caption">Mỗi mã đổi theo beta VNDirect × mức đổi VN-Index. Tiền gửi, quỹ và trái phiếu (kể cả quỹ cổ phiếu), bảo hiểm và góp vốn riêng giữ nguyên. Khoản vay còn ưu đãi chỉ chịu lãi cộng thêm từ khi hết ưu đãi.
          Tháng dư không cộng lại vào tiền rút được. {v.spending_from && (v.spending_from.source === "cashflow" ? `Thu, chi là trung bình các tháng ${v.spending_from.months.map(month).join(", ")} ở Thu chi hằng tháng.` : "Thu, chi lấy từ Sức khỏe tài chính.")}</p>
      </div>}
    </section>
  );
}
