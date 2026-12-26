"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio, formatVnd } from "../lib/format";

export type TimingRow = { code: string; first: string; buys: number; later: number; cost: string | null; value: string | null; gain: string | null; ratio: string | null; nav: string | null; nav_on: string | null; stale: boolean;
  paid_first: string | null; average: string | null; fund: string | null; own: string | null; gap: string | null; status: "ok" | "trap" | "one_day" | "too_new" | "no_nav" };
type View = { rows: TimingRow[]; no_code: number; source: string | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const signed = (v: string) => (Number(v) > 0 ? `+${formatRatio(v, 1)}` : formatRatio(v, 1));
const tone = (v: string | null) => (v === null || Number(v) === 0 ? "" : Number(v) > 0 ? "positive" : "negative");
const points = (v: string) => formatRatio(v.replace("-", ""), 1).replace("%", " điểm %");

export function timingText(r: TimingRow): string {
  switch (r.status) {
    case "no_nav": return "chưa so được: chưa có NAV của quỹ này";
    case "too_new": return "chưa so được: chưa có NAV sau lần mua đầu";
    case "one_day": return "mới mua trong một ngày nên tiền của bạn đi đúng bằng quỹ";
    default: break;
  }
  if (r.status === "trap") return `quỹ tăng nhưng bạn đang lỗ: phần lớn tiền vào lúc NAV cao, kém quỹ ${points(r.gap!)}`;
  if (Math.abs(Number(r.gap)) < 0.001) return "đi ngang với quỹ";
  return Number(r.gap) > 0 ? `hơn quỹ ${points(r.gap!)}: phần tiền mua sau vào lúc NAV thấp` : `kém quỹ ${points(r.gap!)}: phần tiền mua sau vào lúc NAV cao`;
}

/** Bạn lãi bao nhiêu so với chính quỹ bạn mua (26/12/2026): the owner's purchases against the same fund over the same days. */
export function FundTiming() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("funds/timing").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const later = view?.rows.filter((r) => r.later > 0 && r.status !== "too_new") ?? [], stale = view?.rows.filter((r) => r.stale) ?? [];
  return (
    <section className="surface" aria-label="Bạn lãi bao nhiêu so với chính quỹ bạn mua">
      <h2>Bạn lãi bao nhiêu so với chính quỹ bạn mua?</h2>
      <p className="caption">Một quỹ có thể tăng mà người mua vẫn lỗ, khi phần lớn tiền vào lúc NAV đã cao. Bảng so mức sinh lời của chính số tiền bạn đã mua với mức tăng của quỹ trong cùng thời gian.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && (view.rows.length === 0 ? <p className="muted">Chưa có lần mua quỹ nào có mã quỹ trong Kế hoạch tích sản (Hồ sơ).</p> : <>
        <table className="fv-table" aria-label="Lãi của bạn so với quỹ">
          <thead><tr><th>Quỹ</th><th className="num">Tiền đã mua</th><th className="num">Lãi thật</th><th className="num">Quỹ tăng</th><th className="num">Tiền của bạn sinh lời</th><th>Kết quả</th></tr></thead>
          <tbody>{view.rows.map((r) => <tr key={r.code}><td data-label="Quỹ"><strong>{r.code}</strong><div className="caption">{r.buys} lần, từ {dmy(r.first)}</div></td>
            <td data-label="Tiền đã mua" className="num">{formatVnd(r.cost)}{r.average && <div className="caption">bình quân {formatDecimal(r.average, 0)} đ/đơn vị</div>}</td>
            <td data-label="Lãi thật" className={`num ${tone(r.gain)}`}>{formatVnd(r.gain)}{r.ratio && <div className="caption">{signed(r.ratio)} tiền mua</div>}</td>
            <td data-label="Quỹ tăng" className={`num ${tone(r.fund)}`}>{r.fund ? signed(r.fund) : "—"}{r.paid_first && <div className="caption">{formatDecimal(r.paid_first, 0)} → {formatDecimal(r.nav, 0)} đ</div>}</td>
            <td data-label="Tiền của bạn sinh lời" className={`num ${tone(r.own ?? r.fund)}`}>{r.own ?? r.fund ? signed((r.own ?? r.fund)!) : "—"}</td><td data-label="Kết quả">{timingText(r)}</td></tr>)}</tbody>
        </table>
        {later.length > 0 && <p className="notice">Chưa tính các lần mua từ ngày NAV mới nhất trở đi: {later.map((r) => `${r.code} ${r.later} lần`).join(", ")}.</p>}
        {stale.length > 0 && <p className="notice">NAV đã cũ: {stale.map((r) => `${r.code} ngày ${dmy(r.nav_on!)}`).join(", ")}.</p>}
      </>)}
      {view && view.no_code > 0 && <p className="notice">{view.no_code} kế hoạch quỹ chưa có mã quỹ nên chưa so được.</p>}
      <p className="caption">Quỹ tăng: từ giá bạn trả ở ngày mua đầu tiên (tiền bỏ ra chia số đơn vị, gồm cả phí mua) đến NAV mới nhất{view?.source ? ` trên ${view.source}` : ""}. Tiền của bạn sinh lời: mức tăng trong cùng thời gian, tính
        theo ngày và số tiền của từng lần mua. Cả hai là mức của cả kỳ, không quy ra năm. Chỉ gồm các lần mua đã ghi ở Kế hoạch tích sản, chưa trừ phí và thuế khi bán. Không phải khuyến nghị.</p>
    </section>
  );
}
