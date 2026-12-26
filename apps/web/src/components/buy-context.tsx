"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatVnd, percent } from "../lib/format";
import { BAND } from "./market-phase";

type Rates = { basis: "vietnam" | "us_reference" | null; phase: "up" | "down" | "flat" | null };
export type Context = { symbol: string;
  market: { phase: { now: string; date: string; band: keyof typeof BAND; peak: { date: string }; deepest: { depth: string }; rates: Rates } | null; pe: { date: string; value: string; lower: string; since: string } | null;
    fx: { value: string; date: string; from: string; change: string } | null };
  stock: { price: string | null; fair: string | null; low: string | null; high: string | null; gap: string | null; verdict: "cheap" | "fair" | "expensive" | "insufficient"; reason: string | null;
    own_history: { pe: Multiple | null; pb: Multiple | null } | null } | null };
type Multiple = { now: string | null; median_5y: string | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const DIRECTION = { up: "đang tăng", down: "đang giảm", flat: "đi ngang" };

export function marketLines({ phase, pe, fx }: Context["market"]): string[] {
  const lines = [phase ? Number(phase.now) === 0 ? `VN-Index đang ở đỉnh một năm (${dmy(phase.date)}).` : `VN-Index thấp hơn đỉnh một năm ${percent(phase.now.replace("-", ""))} (đỉnh ${dmy(phase.peak.date)}); đợt giảm này sâu nhất ${percent(phase.deepest.depth.replace("-", ""))}, thuộc ${BAND[phase.band]}.`
    : "Chưa có giá VN-Index trong kho."];
  lines.push(pe ? `P/E của VN-Index ${formatDecimal(pe.value, 1)} lần, cao hơn ${percent(pe.lower)} số phiên từ ${dmy(pe.since)}.` : "Chưa có P/E của VN-Index trong kho.");
  lines.push(phase?.rates.phase ? `Lãi suất ${phase.rates.basis === "us_reference" ? "Mỹ (tham chiếu, trong nước chưa đủ 6 tháng số liệu)" : "Việt Nam"} ${DIRECTION[phase.rates.phase]} trong 6 tháng qua.` : "Chưa đủ 6 tháng số liệu lãi suất.");
  lines.push(fx ? `Đô la Mỹ ${formatDecimal(fx.value, 0)} đồng, ${Number(fx.change) === 0 ? "không đổi" : `${Number(fx.change) > 0 ? "tăng" : "giảm"} ${percent(fx.change.replace("-", ""))}`} từ ${dmy(fx.from)}.` : "Chưa đủ số liệu tỷ giá.");
  return lines;
}

export function priceLines(symbol: string, stock: Context["stock"]): string[] {
  if (!stock) return [`${symbol} không có trong danh sách theo dõi nên ứng dụng chưa định giá.`];
  const lines = [stock.gap !== null && stock.fair ? `Giá ${formatVnd(stock.price)} ${Number(stock.gap) < 0 ? `thấp hơn ${percent(stock.gap.replace("-", ""))} so với` : Number(stock.gap) > 0 ? `cao hơn ${percent(stock.gap)} so với` : "đúng bằng"} mức định giá tham khảo ${formatVnd(stock.fair)} (các cách tính cho từ ${formatVnd(stock.low)} đến ${formatVnd(stock.high)}).`
    : `Chưa định giá được: ${(stock.reason ?? "thiếu số liệu").toLowerCase()}.`];
  for (const [name, m] of [["P/E", stock.own_history?.pe], ["P/B", stock.own_history?.pb]] as const)
    if (m?.now && m.median_5y) lines.push(`${name} ${formatDecimal(m.now, 1)} lần, trung vị 5 năm của chính mã là ${formatDecimal(m.median_5y, 1)} lần.`);
  return lines;
}

/** Hai câu hỏi trước khi mua (My Portfolio buổi 4), answered with figures the app already holds; it draws no conclusion. */
export function BuyContext({ symbol }: { symbol: string }) {
  const [view, setView] = useState<Context | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    const timer = window.setTimeout(() => { api<Context>(`buy-context/stock/${symbol}`).then((v) => { if (live) setView(v); }, (e) => { if (live) setError(e instanceof ApiError ? e.failure.message : "Chưa tải được."); }); }, 400);
    return () => { live = false; window.clearTimeout(timer); };
  }, [symbol]);
  return (
    <div role="group" aria-label="Hai câu hỏi trước khi mua">
      {error ? <p className="caption">{error}</p> : !view ? <p className="caption fx-loading">Đang gom số liệu thị trường và định giá…</p> : <>
        <p><strong>1. Thị trường chung đang ở đâu?</strong></p><ul>{marketLines(view.market).map((l) => <li key={l}>{l}</li>)}</ul>
        <p><strong>2. Giá đã đủ chiết khấu chưa?</strong></p><ul>{priceLines(view.symbol, view.stock).map((l) => <li key={l}>{l}</li>)}</ul>
        <p className="caption">Số liệu để bạn tự trả lời hai câu của bài; ứng dụng không kết luận nên mua hay không.</p>
      </>}
    </div>
  );
}
