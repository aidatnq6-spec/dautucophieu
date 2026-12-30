"use client";
import { useState } from "react";
import { formatDecimal, formatVnd, parseMoneyInput } from "../lib/format";
import { addRisk, LOT, lossPerShare, measuredReach, neededWins, rewardRisk, sharesWithin, splitOrder } from "../lib/trade-risk";
import { levelInput } from "./price-alerts";
import type { Room } from "./price-room";
import type { Stop } from "./stop-levels";
import type { PlanPick, PlanTarget } from "./trade-plan";

const vnd = (v: number) => formatVnd(String(Math.round(v)));
const count = (n: number) => formatDecimal(String(n), 0);

/** The most shares a loss limit allows at a level, and whether the order entered is over it. */
export function sizeText(quantity: number, perShare: number, limit: number): { text: string; over: boolean } {
  const { shares, lots } = sharesWithin(limit, perShare), over = quantity > shares;
  const most = lots > 0 ? `tối đa ${count(lots)} cổ phiếu (tròn lô ${LOT})` : shares > 0 ? `chưa đủ một lô ${LOT}, chỉ được ${count(shares)} cổ phiếu lẻ` : "không mua được cổ phiếu nào";
  return { over, text: `Chịu lỗ ${vnd(limit)} thì ${most}. Lệnh đang nhập ${count(quantity)} cổ phiếu ${over ? `vượt mức chịu lỗ ${vnd(quantity * perShare - limit)}` : "nằm trong mức này"}.` };
}

/** Chia lệnh hai phần (Elliott, Bài 20): the most shares of each part. next, level in nghìn đồng; share: % of the shares in the first part, as typed. */
export function splitText(limit: number, price: number, next: string, level: string, share: string, quantity: number): { text: string; over: boolean } {
  const part = Number(share), told = (v: number) => formatDecimal((v / 1000).toFixed(2), 2);
  if (!(part >= 1 && part <= 99)) return { over: false, text: "Phần 1 phải từ 1% đến 99% số cổ phiếu." };
  const s = splitOrder(limit, price, Number(next) * 1000, level, part / 100);
  if (!s) return { over: false, text: `Giá phần 2 phải cao hơn mức dừng lỗ ${formatDecimal(level, 2)}.` };
  if (!s.first || !s.second) return { over: false, text: `Mức chịu lỗ ${vnd(limit)} chưa đủ chia thành hai phần, mỗi phần ít nhất một lô ${LOT}.` };
  const over = quantity > s.first;
  return { over, text: `Phần 1 tối đa ${count(s.first)} cổ phiếu ở ${told(price)}, phần 2 tối đa ${count(s.second)} cổ phiếu ở ${told(Number(next) * 1000)} (tròn lô ${LOT}); giá vốn trung bình ${told(s.cost)}. `
    + `Giá về ${formatDecimal(level, 2)}: mua đủ hai phần lỗ ${vnd(s.loss)}, chỉ mới mua phần 1 lỗ ${vnd(s.alone)}.${over ? ` Lệnh đang nhập ${count(quantity)} cổ phiếu nhiều hơn phần 1.` : ""}` };
}
// Measured 30/12/2026 (spec 2026-12-27-khoi-luong-chiu-lo-design.md); a fixed record, not worked out on the page.
export const SPLIT_RECORD = "Đã đo 1.427 nhịp chỉnh trong nhịp tăng của các mã VN100 hiện nay từ 2016: nửa đầu mua khi giá vượt đường giữa kênh, nửa sau khi vượt đỉnh B, dừng ở đáy nhịp chỉnh, giữ tối đa 60 phiên. 72% số lần tới lượt mua nửa sau. "
  + "So với VN-Index, chia đôi lời trung bình 3,0%, mua hết từ đầu 3,5%; 5% số lần xấu nhất kém từ 14,1% so với 15,3%. Chia lệnh làm nhẹ cả lời lẫn lỗ một chút, không làm lệnh tốt hơn. Phần tiền chưa mua tính là không lời không lỗ.";

export type Held = { quantity: number; average_cost: string };
const result = (v: number) => (Math.round(v) === 0 ? "hòa vốn" : `${v > 0 ? "lời" : "lỗ"} ${vnd(Math.abs(v))}`);

/** What the whole holding would show at the level, before and after adding. The lesson: add shares, never risk. */
export function addText(held: Held, order: { quantity: number; price: number }, level: string): { text: string; over: boolean } {
  const { before, after, room } = addRisk(held, order, level);
  const head = `Nếu giá về ${formatDecimal(level, 2)}: đang nắm ${count(held.quantity)} cổ phiếu thì ${result(before)} so với giá vốn; sau khi mua thêm ${count(order.quantity)} thì ${result(after)}.`;
  if (!room) return { over: true, text: `${head} Vị thế đang nắm chưa có lời ở mức này, nên mua thêm làm khoản lỗ lớn hơn.` };
  const most = room.lots > 0 ? `tối đa ${count(room.lots)} cổ phiếu (tròn lô ${LOT})` : `chưa tới một lô ${LOT}`;
  return { over: after < 0, text: `${head} Muốn cả vị thế không lỗ ở mức này thì mua thêm ${most}.` };
}

const share = (v: number) => `${formatDecimal((v * 100).toFixed(2), 1)}%`;
/** One target of the order: what it gains there, what it loses at the stop, and the ratio. */
export function ratioText(name: string, target: string, price: number, level: string): string {
  const r = rewardRisk(price, target, level);
  return r ? `${name} ${formatDecimal(target, 2)}: lời ${share(r.gain)}, lỗ ${share(r.loss)}, tỷ lệ ${formatDecimal(r.ratio.toFixed(3), 1)}:1.` : `${name} ${formatDecimal(target, 2)}: không cao hơn giá nhập.`;
}
const MET: [number, number][] = [[3, 21], [2, 32], [1, 40], [0, 70]];  // [ratio from, % that reached the old high first], from the record below
const OWN = "Tự nhập";
/** Tỷ lệ thắng cần có (DHE Bài 07): what a ratio asks for, and for the old high and the owner's own target what such orders did. */
export function neededText(name: string, target: string, price: number, level: string): string | null {
  const r = rewardRisk(price, target, level);
  if (!r) return null;
  const need = `Muốn hòa vốn (chưa tính phí, thuế) cần thắng ít nhất ${Math.ceil(neededWins(r.ratio) * 100 - 1e-9)}% số lần.`;
  if (name === OWN) {
    const m = measuredReach(r.gain, r.loss), whole = (v: number) => `${Math.round(v * 100)}%`;
    return `${need} ${m ? `Đã đo ở khoảng cách gần nhất (lời ${whole(m.gain)}, lỗ ${whole(m.loss)}), mua ở phiên bất kỳ: ${m.won}% số lần tới mốc lời trước, ${m.lost}% chạm dừng lỗ trước, còn lại chưa chạm mức nào sau 120 phiên.`
      : "Chưa đo khoảng cách này: chỉ đo mốc lời từ 5% đến 50%, dừng lỗ từ 3% đến 20%."}`;
  }
  return name === "Đỉnh cũ" ? `${need} Đã đo: lệnh có tỷ lệ như vậy tới đỉnh cũ trước ở ${MET.find(([from]) => r.ratio >= from)![1]}% số lần.` : need;
}
// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-ty-le-loi-lo-design.md); a fixed record, not worked out on the page.
export const RATIO_RECORD = "Bài học đòi tỷ lệ ít nhất 2:1. Đã đo 6.710 lần mua ở phiên bất kỳ của các mã VN100 từ 2016, mốc lời ở đỉnh cũ, dừng lỗ ở đáy cũ, giữ tối đa 120 phiên. "
  + "Số lần tới mốc lời trước: tỷ lệ dưới 1 là 70%, từ 1 đến 2 là 40%, từ 2 đến 3 là 32%, từ 3 trở lên là 21%. Lời trung bình lần lượt 1,3%, 1,5%, 2,3%, 2,5%. "
  + "Tỷ lệ cao thì mỗi lần thắng được nhiều hơn, nhưng thua thường xuyên hơn.";
// Measured 30/12/2026 (Elliott, Bài 20; same spec).
export const REACH_RECORD = "Đo trên 33.839 lần mua ở phiên bất kỳ của các mã VN100 hiện nay từ 2016, trung bình 20 phiên khớp từ 10 tỷ đồng, theo giá đóng cửa. Từ 7/2021 mọi tỷ lệ tới mốc lời đều thấp hơn trước đó, từ 4 đến 11 điểm %. "
  + "Các mã còn trong VN100 là những mã đã trụ được, nên thực tế có thể thấp hơn. Đây là số chung của cả nhóm: mã từng tới mốc lời nhiều hơn các mã khác thì về sau không tới nhiều hơn. Các mẫu vào lệnh của sóng Elliott cũng chưa thấy hơn rõ một phiên bất kỳ.";

const KEY = "buy-max-loss";
const readLimit = () => { try { return window.localStorage.getItem(KEY) ?? ""; } catch { return ""; } };

function SplitOrder({ limit, price, level, quantity }: { limit: number | null; price: number; level: string; quantity: number }) {
  const [next, setNext] = useState("");
  const [share, setShare] = useState("50");
  const at = levelInput(next), told = limit !== null && at !== null ? splitText(limit, price, at, level, share, quantity) : null;
  return (
    <details><summary>Chia lệnh thành hai phần</summary>
      <div role="group" aria-label="Chia lệnh hai phần">
        <p className="caption">Phần 1 mua ở giá đang nhập, phần 2 mua ở giá bạn đặt; cả hai dùng chung mức dừng lỗ và số tiền chịu lỗ ở trên.</p>
        <div className="formgrid">
          <label className="field">Giá phần 2 (nghìn đồng)<input inputMode="decimal" value={next} onChange={(e) => setNext(e.target.value)} placeholder="vd 63,5" /></label>
          <label className="field">Phần 1 chiếm (% số cổ phiếu)<input inputMode="numeric" value={share} onChange={(e) => setShare(e.target.value)} /></label>
        </div>
        {limit === null && <p>Nhập số tiền chấp nhận mất tối đa ở trên để tính.</p>}
        {next.trim() !== "" && at === null && <p>Giá phần 2 phải là một số lớn hơn 0, tính bằng nghìn đồng.</p>}
        {told && <p className={told.over ? "notice" : undefined}>{told.text}</p>}
        <p className="caption">{SPLIT_RECORD}</p>
      </div>
    </details>
  );
}

/** Khối lượng theo mức chịu lỗ (DHE Bài 06, 27/12/2026): the loss of this order at a stop level, and the size a loss limit allows. The limit stays in this browser. */
export function RiskSize({ stop, quantity, price, held, room, onPlan }: { stop: Stop | undefined; quantity: number; price: number; held?: Held | null; room?: Room | null; onPlan?: (plan: Omit<PlanPick, "symbol">) => void }) {
  const levels = stop?.status === "ok" ? [["old", "Đáy cũ", stop.old_low?.level], ["candle", "Đáy nến", stop.candle?.level]].filter((x): x is [string, string, string] => !!x[2]) : [];
  const [picked, setPicked] = useState<string | null>(null);
  const [own, setOwn] = useState("");
  const [aim, setAim] = useState("");  // the owner's own target, as typed
  const [limitText, setLimitText] = useState(readLimit);  // only mounts after the owner has typed an order, in the browser
  const choice = picked ?? levels[0]?.[0] ?? "own";
  const level = choice === "own" ? levelInput(own) : levels.find(([id]) => id === choice)?.[2] ?? null;
  const parsed = parseMoneyInput(limitText), limit = parsed !== null && Number(parsed) > 0 ? Number(parsed) : null;
  const perShare = level === null ? null : lossPerShare(price, level);
  const size = perShare !== null && limit !== null ? sizeText(quantity, perShare, limit) : null;
  const add = held && level !== null && perShare !== null ? addText(held, { quantity, price }, level) : null;
  const aimed = levelInput(aim);
  const targets = ([["old_high", "Đỉnh cũ", room?.above?.level], ["wave", "Biên độ sóng trước", room?.wave], ["own", OWN, aimed]] as const).filter((x): x is typeof x & [PlanTarget["name"], string, string] => !!x[2]);
  const keep = () => onPlan?.({ stop: level!, stop_from: choice === "old" ? "old_low" : choice === "candle" ? "candle" : "own",
    targets: targets.filter(([, , t]) => Number(t) * 1000 > price).map(([name, , level]) => ({ name, level })) });
  return (
    <div role="group" aria-label="Khối lượng theo mức chịu lỗ">
      <strong>Khối lượng theo mức chịu lỗ</strong>
      <div className="formgrid">
        <label className="field">Dừng lỗ ở<select value={choice} onChange={(e) => setPicked(e.target.value)}>
          {levels.map(([id, name, l]) => <option key={id} value={id}>{name} {formatDecimal(l, 2)}</option>)}<option value="own">Mức khác</option></select></label>
        {choice === "own" && <label className="field">Mức dừng lỗ (nghìn đồng)<input inputMode="decimal" value={own} onChange={(e) => setOwn(e.target.value)} placeholder="vd 56,3" /></label>}
        <label className="field">Chấp nhận mất tối đa cho một lệnh (đ)<input inputMode="numeric" value={limitText} placeholder="vd 5.000.000"
          onChange={(e) => { setLimitText(e.target.value); try { window.localStorage.setItem(KEY, e.target.value); } catch { /* not kept */ } }} /></label>
      </div>
      {level !== null && perShare === null && <p>Giá nhập {vnd(price)} không cao hơn mức dừng lỗ {formatDecimal(level, 2)}, nên không tính được khối lượng.</p>}
      {perShare !== null && <p>Về mức {formatDecimal(level!, 2)}: mỗi cổ phiếu lỗ {vnd(perShare)}, cả lệnh lỗ khoảng {vnd(perShare * quantity)}.</p>}
      {size && <p className={size.over ? "notice" : undefined} role={size.over ? "alert" : undefined}>{size.text}</p>}
      {level !== null && perShare !== null && <SplitOrder limit={limit} price={price} level={level} quantity={quantity} />}
      {level !== null && perShare !== null && <div role="group" aria-label="Tỷ lệ lời/lỗ"><p><strong>Tỷ lệ lời/lỗ của lệnh</strong></p>
        <label className="field">Mốc chốt lời của bạn (nghìn đồng)<input inputMode="decimal" value={aim} onChange={(e) => setAim(e.target.value)} placeholder="không bắt buộc, vd 72,5" /></label>
        {aim.trim() !== "" && aimed === null && <p>Mốc chốt lời phải là một số lớn hơn 0, tính bằng nghìn đồng.</p>}
        {targets.length > 0 ? <ul>{targets.map(([id, name, t]) => <li key={id}>{ratioText(name, t, price, level)} <span className="caption">{neededText(name, t, price, level)}</span></li>)}</ul>
          : <p>{room ? "Không có mốc lời nào phía trên để so." : "Chưa có dữ liệu đỉnh cũ của mã này để so."}</p>}
        <p className="caption">Mốc biên độ: sóng tăng trước (từ 20%) đặt lên giá thấp nhất của nhịp điều chỉnh. Giá không chắc sẽ tới mốc nào.</p>
        <details><summary>Tỷ lệ cao có tốt hơn không</summary><p className="caption">{RATIO_RECORD}</p></details>
        {aimed !== null && <details><summary>Số đo ở khoảng cách gần nhất lấy từ đâu</summary><p className="caption">{REACH_RECORD}</p></details>}</div>}
      {perShare !== null && onPlan && <button type="button" className="btn" onClick={keep}>Lưu mức này làm kế hoạch của lệnh</button>}
      {add && <div role="group" aria-label="Rủi ro khi mua thêm"><p><strong>Mua thêm có tăng rủi ro không?</strong></p><p className={add.over ? "notice" : undefined}>{add.text}</p>
        <p className="caption">Bài học: chỉ tăng khối lượng, không tăng rủi ro. Giá vốn lấy từ sổ của bạn, chưa tính cổ tức tiền đã nhận.</p></div>}
      <p className="caption">Tính từ giá bạn nhập, chưa gồm phí, thuế. Lỗ thật có thể lớn hơn khi giá mở cửa thấp hơn mức hoặc cổ phiếu chưa về tài khoản (T+2). Số tiền chịu lỗ chỉ lưu trong trình duyệt này.</p>
    </div>
  );
}
