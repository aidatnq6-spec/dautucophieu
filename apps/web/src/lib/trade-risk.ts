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
