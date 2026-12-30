import { formatDecimal, formatRatio } from "../lib/format";
import { HELD_RECORD } from "./stop-levels";
import { lossPerShare, neededWins } from "../lib/trade-risk";
import { ratioText } from "./risk-size";

export type PlanTarget = { name: "old_high" | "wave" | "own"; level: string };
/** The stop and the targets the owner chose for a buy still being typed; the price is the one in the form when it is saved. */
export type PlanPick = { symbol: string; stop: string; stop_from: "old_low" | "candle" | "own"; targets: PlanTarget[] };
export type Plan = Omit<PlanPick, "symbol"> & { price: string };
type Result = { status: "missing"; reason: "no_price_then" | "day_gone" } | { status: "waiting"; since: string }
  | { status: "ok"; since: string; to: string; stop_on: string | null; targets: Record<string, string | null>; stop_now: string | null };
export type PlanView = { loss: string; targets: { name: PlanTarget["name"]; level: string; gain: string; ratio: string }[]; result: Result };

const TARGET: Record<PlanTarget["name"], string> = { old_high: "Đỉnh cũ", wave: "Biên độ sóng trước", own: "Tự nhập" };
const FROM: Record<PlanPick["stop_from"], string> = { old_low: "đáy cũ", candle: "đáy nến", own: "mức tự nhập" };
const day = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;

/** What is saved for the price in the form: targets not above it are left out; null when the stop is not under it. */
export const planFor = (p: PlanPick, price: string): Plan | null =>
  lossPerShare(Number(price), p.stop) === null ? null : { price, stop: p.stop, stop_from: p.stop_from, targets: p.targets.filter((t) => Number(t.level) * 1000 > Number(price)) };

/** The plan that will go with the order, under the check; it stays while quantity or price is changed. */
export function PlanLine({ pick, price, onDrop }: { pick: PlanPick; price: number; onDrop: () => void }) {
  return (
    <div role="group" aria-label="Kế hoạch lưu cùng lệnh" className="surface">
      <strong>Kế hoạch lưu cùng lệnh</strong>
      <p>Dừng lỗ {formatDecimal(pick.stop, 2)} ({FROM[pick.stop_from]}).{price > 0 && lossPerShare(price, pick.stop) === null && " Mức này không thấp hơn giá đang nhập: chọn lại hoặc bỏ kế hoạch."}</p>
      {price > 0 && lossPerShare(price, pick.stop) !== null && pick.targets.length > 0 && <ul>{pick.targets.map((t) => <li key={t.name}>{ratioText(TARGET[t.name], t.level, price, pick.stop)}</li>)}</ul>}
      <p className="caption">Lưu vào Nhật ký khi bấm Ghi vào sổ, sau đó không sửa được.</p>
      <button type="button" className="btn" onClick={onDrop}>Bỏ kế hoạch</button>
    </div>
  );
}

export function resultText(r: Result, targets: PlanView["targets"]): string[] {
  if (r.status === "missing") return [r.reason === "no_price_then" ? "Chưa theo dõi được: lúc ghi chưa có giá đã lưu của mã này." : "Chưa theo dõi được: kho giá không còn phiên làm mốc lúc ghi."];
  if (r.status === "waiting") return [`Chưa có phiên nào sau ${day(r.since)} để so.`];
  return [r.stop_on ? `Đóng cửa dưới mức dừng lỗ lần đầu ngày ${day(r.stop_on)}.` : "Chưa phiên nào đóng cửa dưới mức dừng lỗ.",
    ...targets.map((t) => (r.targets[t.name] ? `Tới mốc ${TARGET[t.name].toLowerCase()} lần đầu ngày ${day(r.targets[t.name]!)}.` : `Chưa tới mốc ${TARGET[t.name].toLowerCase()}.`))];
}

const ENOUGH = 5;  // plans settled before a rate is told
export type PlanStat = { name: PlanTarget["name"]; won: number; lost: number; open: number; needed: number | null };
/** For each kind of target: the plans whose closes reached it first, those that closed under the stop first, and what their ratios asked for. */
export function planStats(views: PlanView[]): PlanStat[] {
  return (["old_high", "wave", "own"] as const).map((name) => {
    let won = 0, lost = 0, open = 0, need = 0;
    for (const { targets, result } of views) {
      const target = targets.find((t) => t.name === name);
      if (!target) continue;
      const at = result.status === "ok" ? result.targets[name] : null, stop = result.status === "ok" ? result.stop_on : null;
      if (!at && !stop) { open += 1; continue; }
      if (at && (!stop || at < stop)) won += 1; else lost += 1;
      need += neededWins(Number(target.ratio));
    }
    return { name, won, lost, open, needed: won + lost ? need / (won + lost) : null };
  }).filter((s) => s.won + s.lost + s.open > 0);
}
export function statText(s: PlanStat): string {
  const done = s.won + s.lost, waiting = s.open ? ` ${s.open} kế hoạch chưa ngã ngũ.` : "";
  if (done < ENOUGH) return `${TARGET[s.name]}: mới có ${done} kế hoạch đã tới mốc lời hoặc mức dừng lỗ, cần ít nhất ${ENOUGH} để tính tỷ lệ.${waiting}`;
  return `${TARGET[s.name]}: ${s.won} trong ${done} kế hoạch tới mốc lời trước mức dừng lỗ (${Math.round((s.won / done) * 100)}%); với các tỷ lệ lời/lỗ đã đặt, cần khoảng ${Math.round(s.needed! * 100)}% để hòa vốn.${waiting}`;
}

/** Kết quả các kế hoạch đã lưu (DHE Bài 07, 27/12/2026): the owner's own rate beside the one the ratios ask for. */
export function PlanStats({ views }: { views: PlanView[] }) {
  const stats = planStats(views);
  if (!stats.length) return null;
  return (
    <section className="surface" aria-label="Tỷ lệ thắng của các kế hoạch">
      <h2>Tỷ lệ thắng của các kế hoạch</h2>
      <ul>{stats.map((s) => <li key={s.name}>{statText(s)}</li>)}</ul>
      <p className="caption">Tính trên mọi kế hoạch đã lưu cùng lệnh mua, theo giá đóng cửa sau ngày ghi, không phải theo lệnh bán thật. Chưa tính phí, thuế. Ít kế hoạch thì tỷ lệ còn thay đổi nhiều.</p>
    </section>
  );
}

/** Kế hoạch lúc mua on a Nhật ký entry: the levels chosen then, and which the closes reached first since. */
export function PlanOfEntry({ plan, view }: { plan: Plan; view: PlanView }) {
  const r = view.result;
  return (
    <div role="group" aria-label="Kế hoạch lúc mua">
      <p><strong>Kế hoạch lúc mua</strong>: giá {formatDecimal(plan.price, 0)} đ, dừng lỗ {formatDecimal(plan.stop, 2)} ({FROM[plan.stop_from]}), thấp hơn {formatRatio(view.loss, 1)}.</p>
      {plan.targets.length > 0 ? <ul>{plan.targets.map((t) => <li key={t.name}>{ratioText(TARGET[t.name], t.level, Number(plan.price), plan.stop)}</li>)}</ul> : <p className="caption">Lúc đó không có mốc lời nào phía trên giá.</p>}
      <p><strong>Từ đó tới nay</strong></p>
      <ul>{resultText(r, view.targets).map((t) => <li key={t}>{t}</li>)}</ul>
      {r.status === "ok" && r.stop_on && <p className="caption">{HELD_RECORD}</p>}
      {r.status === "ok" && <p className="caption">Theo giá đóng cửa từ sau {day(r.since)} đến {day(r.to)}.{r.stop_now && ` Giá đã điều chỉnh vì cổ tức hoặc phát hành, nên mức dừng lỗ nay tương ứng ${formatDecimal(r.stop_now, 2)}; các mốc lời đổi theo cùng tỷ lệ.`}</p>}
    </div>
  );
}
