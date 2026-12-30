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

/** An order bought in two parts with one stop: whole lots of each, near `share` of the shares in the first, whose loss at the level stays within the limit
 * once both are bought. cost: the average price of the two; alone: the loss with the first part only. null when a price is not over the level or the share is
 * not between 0 and 1. */
export function splitOrder(limit: number, price: number, next: number, level: string, share: number): { first: number; second: number; cost: number; loss: number; alone: number } | null {
  const one = lossPerShare(price, level), two = lossPerShare(next, level);
  if (one === null || two === null || !(share > 0 && share < 1)) return null;
  const all = limit / (share * one + (1 - share) * two), lots = (n: number) => Math.floor(n / LOT + 1e-9) * LOT;
  const first = lots(all * share), second = lots(all * (1 - share)), sum = first + second;
  return { first, second, cost: sum ? (first * price + second * next) / sum : 0, loss: first * one + second * two, alone: first * one };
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

// Which came first by closes within 120 sessions, a gain or a loss of a set size: today's VN100 since 2016, bought at any session (30/12/2026, spec
// 2026-12-27-ty-le-loi-lo-design.md). Rows: LOSSES; columns: GAINS; [% the gain, % the loss].
const LOSSES = [0.03, 0.05, 0.07, 0.1, 0.15, 0.2], GAINS = [0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5];
const REACHED: [number, number][][] = [
  [[45, 55], [39, 61], [33, 66], [27, 72], [22, 75], [16, 77], [12, 78], [8, 79]],
  [[54, 46], [48, 52], [41, 57], [33, 63], [27, 67], [20, 69], [14, 71], [10, 71]],
  [[61, 39], [54, 44], [47, 50], [38, 56], [32, 59], [22, 62], [16, 63], [12, 64]],
  [[67, 32], [61, 37], [53, 42], [43, 48], [36, 51], [25, 53], [18, 54], [13, 55]],
  [[73, 24], [67, 27], [59, 31], [48, 36], [40, 38], [28, 40], [20, 41], [14, 41]],
  [[76, 17], [70, 20], [62, 23], [51, 26], [42, 27], [29, 29], [21, 29], [15, 30]],
];
const nearest = (values: number[], v: number) => (v < values[0] - 1e-9 || v > values[values.length - 1] + 1e-9 ? -1
  : values.reduce((best, x, i) => (Math.abs(Math.log(x / v)) < Math.abs(Math.log(values[best] / v)) ? i : best), 0));

/** What was measured at the distances nearest to these; null outside the measured ones. Never worked out between two. */
export function measuredReach(gain: number, loss: number): { gain: number; loss: number; won: number; lost: number } | null {
  const g = nearest(GAINS, gain), l = nearest(LOSSES, loss);
  return g < 0 || l < 0 ? null : { gain: GAINS[g], loss: LOSSES[l], won: REACHED[l][g][0], lost: REACHED[l][g][1] };
}
