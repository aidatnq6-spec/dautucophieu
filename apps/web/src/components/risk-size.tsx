"use client";
import { useState } from "react";
import { formatDecimal, formatVnd, parseMoneyInput } from "../lib/format";
import { addRisk, LOT, lossPerShare, sharesWithin } from "../lib/trade-risk";
import { levelInput } from "./price-alerts";
import type { Stop } from "./stop-levels";

const vnd = (v: number) => formatVnd(String(Math.round(v)));
const count = (n: number) => formatDecimal(String(n), 0);

/** The most shares a loss limit allows at a level, and whether the order entered is over it. */
export function sizeText(quantity: number, perShare: number, limit: number): { text: string; over: boolean } {
  const { shares, lots } = sharesWithin(limit, perShare), over = quantity > shares;
  const most = lots > 0 ? `tối đa ${count(lots)} cổ phiếu (tròn lô ${LOT})` : shares > 0 ? `chưa đủ một lô ${LOT}, chỉ được ${count(shares)} cổ phiếu lẻ` : "không mua được cổ phiếu nào";
  return { over, text: `Chịu lỗ ${vnd(limit)} thì ${most}. Lệnh đang nhập ${count(quantity)} cổ phiếu ${over ? `vượt mức này, lỗ hơn ${vnd(quantity * perShare - limit)}` : "nằm trong mức này"}.` };
}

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

const KEY = "buy-max-loss";
const readLimit = () => { try { return window.localStorage.getItem(KEY) ?? ""; } catch { return ""; } };

/** Khối lượng theo mức chịu lỗ (DHE Bài 06, 27/12/2026): the loss of this order at a stop level, and the size a loss limit allows. The limit stays in this browser. */
export function RiskSize({ stop, quantity, price, held }: { stop: Stop | undefined; quantity: number; price: number; held?: Held | null }) {
  const levels = stop?.status === "ok" ? [["old", "Đáy cũ", stop.old_low?.level], ["candle", "Đáy nến", stop.candle?.level]].filter((x): x is [string, string, string] => !!x[2]) : [];
  const [picked, setPicked] = useState<string | null>(null);
  const [own, setOwn] = useState("");
  const [limitText, setLimitText] = useState(readLimit);  // only mounts after the owner has typed an order, in the browser
  const choice = picked ?? levels[0]?.[0] ?? "own";
  const level = choice === "own" ? levelInput(own) : levels.find(([id]) => id === choice)?.[2] ?? null;
  const parsed = parseMoneyInput(limitText), limit = parsed !== null && Number(parsed) > 0 ? Number(parsed) : null;
  const perShare = level === null ? null : lossPerShare(price, level);
  const size = perShare !== null && limit !== null ? sizeText(quantity, perShare, limit) : null;
  const add = held && level !== null && perShare !== null ? addText(held, { quantity, price }, level) : null;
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
      {add && <div role="group" aria-label="Rủi ro khi mua thêm"><p><strong>Mua thêm có tăng rủi ro không?</strong></p><p className={add.over ? "notice" : undefined}>{add.text}</p>
        <p className="caption">Bài học: chỉ tăng khối lượng, không tăng rủi ro. Giá vốn lấy từ sổ của bạn, chưa tính cổ tức tiền đã nhận.</p></div>}
      <p className="caption">Tính từ giá bạn nhập, chưa gồm phí, thuế. Lỗ thật có thể lớn hơn khi giá mở cửa thấp hơn mức hoặc cổ phiếu chưa về tài khoản (T+2). Số tiền chịu lỗ chỉ lưu trong trình duyệt này.</p>
    </div>
  );
}
