/** What a buy loses if the price falls to a stop level, and how many shares a loss limit allows (DHE Bài 06, 27/12/2026). Computed in the
 * browser; nothing is sent. price and amounts in đồng, level in nghìn đồng as on the price board. */
export const LOT = 100;

/** Loss of one share at the level; null when the level is not under the price. */
export function lossPerShare(price: number, level: string): number | null {
  const loss = price - Number(level) * 1000;
  return Number.isFinite(loss) && loss > 0 ? loss : null;
}

/** The most shares whose loss at the level stays within the limit: any number, and in whole lots. */
export function sharesWithin(limit: number, perShare: number): { shares: number; lots: number } {
  const shares = Math.floor(limit / perShare + 1e-9);
  return { shares, lots: Math.floor(shares / LOT) * LOT };
}

/** The whole holding against its cost at the level, before and after the buy; room: the most shares that can be added with no loss there. */
export function addRisk(held: { quantity: number; average_cost: string }, order: { quantity: number; price: number }, level: string) {
  const at = Number(level) * 1000, before = held.quantity * (at - Number(held.average_cost)), per = order.price - at;
  return { before, after: before - order.quantity * per, room: per > 0 && before > 0 ? sharesWithin(before, per) : null };
}

/** The share of trades that must reach the target, not the stop, to break even at a ratio, before fees (DHE Bài 07). */
export const neededWins = (ratio: number) => 1 / (1 + ratio);

/** The gain to a target and the loss to a stop from the price, and the first over the second; null when either is not on its side. */
export function rewardRisk(price: number, target: string, level: string): { gain: number; loss: number; ratio: number } | null {
  const loss = lossPerShare(price, level), gain = Number(target) * 1000 - price;
  return loss === null || !(gain > 0) ? null : { gain: gain / price, loss: loss / price, ratio: gain / loss };
}
