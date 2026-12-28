"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio, formatVnd } from "../lib/format";
import { BuyContext } from "./buy-context";
import { BuySigns, flagParts, moreTitle } from "./buy-signs";
import { useHingeView } from "./hinge-candle";
import { type Twin, twinText } from "./portfolio-links";
import { NARROW_RECORD, narrowText, NEAR_LOW_RECORD, nearLowText, PriceRoom, type Room } from "./price-room";
import { type Held, RiskSize } from "./risk-size";
import { StepsCard, useSteps } from "./six-steps";
import { type Stop, StopLevels } from "./stop-levels";
import { type Top, TopBeforeBuy } from "./top-depth";
import type { PlanPick } from "./trade-plan";

export type ThesisState = { state: "none" | "held" | "broken"; label: string | null; on: string | null };
type Flag = { kind: "average_down" | "twins" | "ticker" | "sector" | "stocks_layer" | "bottom_up" | "fomo" | "burst" | "far_week" | "narrow_room" | "near_low"; symbol?: string; sector?: string; weight?: string; limit?: string;
  short?: string; over?: string[]; change?: string; from?: string; loss?: string; nth?: number; thesis?: ThesisState; twins?: Twin[]; average?: string; away?: string } & Partial<Burst>;
/** A session up 6% or more on twice the usual volume, in the last 15 (DHE Bài 01, 27/12/2026). Prices are adjusted, in đồng. */
export type Burst = { on: string; sessions_ago: number; change: string; volume_ratio: string; close: string; half: string; base: string; last: string; last_on: string;
  place: "above" | "upper" | "lower" | "under" };
type Check = { symbol: string; burst?: "seen" | "none" | "missing"; flags: Flag[]; stop?: Stop; room?: Room | null; top?: Top | null; held?: Held | null; basis: "equity_budget" | "investable_capital" | null };

const LAYER: Record<string, string> = { cash: "Tiền mặt", deposit: "Tiền gửi", bond: "Trái phiếu", gold: "Vàng", stocks: "Cổ phiếu", crypto: "Tiền số" };
const pct = (r: string) => formatRatio(r, 1).replace(",0%", "%");
const day = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;

/** What the owner's thesis said on the day of the buy. */
export const thesisText = (t: ThesisState) => (t.state === "none" ? "chưa ghi luận điểm" : t.state === "held" ? "luận điểm chưa bị phá" : `luận điểm đã bị phá từ ${day(t.on!)} (${t.label!.toLowerCase()})`);

const PLACE: Record<Burst["place"], string> = { above: "vẫn từ giá đóng cửa phiên đó trở lên", upper: "đã lùi vào nửa trên cây nến", lower: "đã về nửa dưới cây nến", under: "đã xuống dưới chân nến" };
export function burstText(symbol: string, b: Burst): string {
  const vnd = (v: string) => formatVnd(v, { unit: false });
  return `${symbol} vừa có phiên bùng nổ ${day(b.on)}: tăng ${formatRatio(b.change, 1)}, khối lượng gấp ${formatDecimal(b.volume_ratio, 1)} lần trung bình 20 phiên. `
    + `Đóng cửa phiên đó ${vnd(b.close)}, nửa nến ${vnd(b.half)}, chân nến ${vnd(b.base)}. Giá đóng cửa ${day(b.last_on)} là ${vnd(b.last)}, ${PLACE[b.place]}.`;
}
// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-phien-bung-no-design.md); a fixed record, not worked out on the page.
export const BURST_RECORD = "Đã đo 1.235 phiên như vậy của các mã VN100 từ 2016 đến 9/2026: một nửa có đóng cửa về tới nửa nến trong 15 phiên sau. So với VN-Index sau 60 phiên (mức đứng giữa): "
  + "mua ngay phiên đó thì ngang bằng; chờ về nửa nến rồi mua thì kém 1,3%; những mã không quay về thì hơn 5,9%, người chờ bị lỡ. Chờ được giá thấp hơn, nhưng số liệu không cho thấy chờ là lợi hơn.";

export const farText = (symbol: string, f: { on: string; close: string; average: string; away: string }) =>
  `${symbol} đang xa đường trung bình 10 tuần: giá đóng cửa tuần đến ${day(f.on)} là ${formatDecimal(f.close, 2)}, cao hơn ${formatRatio(f.away, 1)} so với MA10 tuần ${formatDecimal(f.average, 2)} (nghìn đồng).`;
// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-xa-ma10-tuan-design.md); a fixed record, not worked out on the page.
export const FAR_RECORD = "Đã đo 928 lần như vậy của các mã VN100 từ 2016 đến 12/2026: 738 lần (80%) giá về lại MA10 trong 13 tuần, lúc đó giá thấp hơn 4,9% (mức đứng giữa); 190 lần (20%) không về, "
  + "và sau 13 tuần giá cao hơn 41% (mức đứng giữa). Chờ thường mua được rẻ hơn một chút, nhưng lỡ đúng những mã tăng mạnh nhất.";

function text(f: Flag, c: Check) {
  const capital = c.basis === "equity_budget" ? "vốn dành cho cổ phiếu" : "vốn có thể đầu tư";
  switch (f.kind) {
    case "average_down": return `${c.symbol} đang lỗ ${formatRatio(f.loss!.replace("-", ""), 1)} so với giá vốn: đây là mua bình quân giá xuống, lần thứ ${f.nth} trong đợt nắm này; ${thesisText(f.thesis!)}. Có điều gì mới ngoài việc giá rẻ hơn không?`;
    case "twins": return `${c.symbol} đi sát với mã bạn đang giữ: ${twinText(f.twins!)}. Mua thêm thì số mã tăng nhưng rủi ro ít được chia ra.`;
    case "ticker": return `${f.symbol} sẽ chiếm ${formatRatio(f.weight!, 1)} ${capital} (ngưỡng ${pct(f.limit!)}).`;
    case "sector": return `Ngành ${f.sector} sẽ chiếm ${formatRatio(f.weight!, 1)} ${capital} (ngưỡng ${pct(f.limit!)}).`;
    case "stocks_layer": return "Lớp Cổ phiếu trong tháp tài sản sẽ vượt mục tiêu theo khẩu vị rủi ro.";
    case "bottom_up": return `${LAYER[f.short!]} đang thiếu trong khi ${f.over!.map((o) => LAYER[o]).join(", ")} vượt mục tiêu: theo nguyên tắc tháp tài sản, lớp dưới nên được bổ sung trước.`;
    case "fomo": return `${c.symbol} đã tăng ${formatRatio(f.change!, 1)} từ ${day(f.from!)} (khoảng 3 tháng).`;
    case "burst": return burstText(c.symbol, f as Burst);
    case "far_week": return farText(c.symbol, f as Parameters<typeof farText>[1]);
    case "narrow_room": return narrowText(c.symbol, c.room!);
    case "near_low": return nearLowText(c.symbol, c.room!);
  }
}

const RECORD: Partial<Record<Flag["kind"], string>> = { burst: BURST_RECORD, far_week: FAR_RECORD, narrow_room: NARROW_RECORD, near_low: NEAR_LOW_RECORD };

const Told = ({ flags, check }: { flags: Flag[]; check: Check }) => flags.length === 0 ? null :
  <ul>{flags.map((f, i) => <li key={i}>{text(f, check)}{RECORD[f.kind] && <span className="caption"> {RECORD[f.kind]}</span>}</li>)}</ul>;

/** Before a buy is saved: concentration, the asset pyramid and a three-month run-up; the measured signs; then where a stop could stand (layout: spec 2026-12-28-bo-cuc-xu-huong-design.md). A prompt to look again; never a block. */
export function BuyCheck({ symbol, amount, order, onPlan }: { symbol: string; amount: number | null; order?: { quantity: number; price: number }; onPlan?: (plan: PlanPick) => void }) {
  const ready = /^[A-Z0-9]{3,10}$/.test(symbol) && amount !== null && amount > 0;
  const key = ready ? `${symbol}/${Math.round(amount!)}` : null;
  // Results are kept with the inputs they answer, so a stale answer is never shown for new inputs.
  const [result, setResult] = useState<{ key: string; check?: Check; error?: string } | null>(null);
  useEffect(() => {
    if (!key) return;
    const timer = window.setTimeout(() => {
      api<Check>(`buy-check/${key}`).then((check) => setResult({ key, check }),
        (e) => setResult({ key, error: e instanceof ApiError ? e.failure.message : "Chưa kiểm tra được." }));
    }, 400);
    return () => window.clearTimeout(timer);
  }, [key]);
  const read = result?.key === key ? result?.check?.symbol ?? null : null;
  const steps = useSteps(read), hinge = useHingeView(read);
  if (!key) return null;
  const check = result?.key === key ? result.check ?? null : null;
  const error = result?.key === key ? result.error ?? null : null;
  const parts = flagParts(check?.flags ?? []);
  return (
    <section className={`buy-check${parts.warnings.length ? " warn" : ""}`} aria-label="Kiểm tra trước khi mua">
      <strong>Kiểm tra trước khi mua</strong>
      {error && <p className="caption">{error}</p>}
      {!check && !error && <p className="caption fx-loading">Đang kiểm tra…</p>}
      {check && <div role="group" aria-label="Cảnh báo">
        {parts.warnings.length === 0 ? <p className="caption">Không có cảnh báo về tỷ trọng, tháp tài sản hay mã vừa tăng nhanh.</p> : <>
          <Told flags={parts.warnings} check={check} />
          <p><strong>Đây là quyết định đầu tư theo kế hoạch, hay mua vì sợ lỡ cơ hội?</strong> Bạn vẫn ghi lệnh được; nên ghi lại lý do ở ô bên dưới để tự xem lại sau.</p>
        </>}
      </div>}
      {check && <BuySigns symbol={check.symbol} steps={steps} hinge={hinge}>{parts.signs.length > 0 && <Told flags={parts.signs} check={check} />}</BuySigns>}
      {check && <TopBeforeBuy top={check.top} />}
      {check?.stop && <StopLevels key={`stop-${symbol}`} symbol={check.symbol} stop={check.stop} />}
      {check && order && <RiskSize key={`size-${symbol}`} stop={check.stop} quantity={order.quantity} price={order.price} held={check.held} room={check.room} onPlan={onPlan && ((p) => onPlan({ ...p, symbol: check.symbol }))} />}
      <BuyContext key={symbol} symbol={symbol} />
      {check && <details key={`more-${symbol}`}>
        <summary>{moreTitle(parts.told)}</summary>
        <Told flags={parts.told} check={check} />
        {check.burst === "missing" && <p className="caption">Chưa có đủ nến ngày mới của {check.symbol} nên không xét được phiên bùng nổ.</p>}
        {check.room && <PriceRoom room={check.room} />}
        <StepsCard symbol={check.symbol} now={steps} brief />
      </details>}
    </section>
  );
}
