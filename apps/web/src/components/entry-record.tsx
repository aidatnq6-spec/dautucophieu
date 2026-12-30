import type { Kind } from "../lib/correction-count";
import type { Shape } from "../lib/wave-count";

const HEAD = "Công thức vào lệnh của Bài 20, đã đo: ";
const FLAT = "mua khi đóng cửa trên đỉnh B, dừng lỗ ở điểm C, chốt lời ở điểm C cộng độ dài sóng trước. ";
const flat = `${HEAD}${FLAT}Sau flat, giá tới mốc chốt lời trước 59% số lần (916 lần); phiên bất kỳ cùng xu hướng, cùng khoảng cách là 61%.`;
const DIAGONAL = `${HEAD}sau sóng chéo tăng, trong 120 phiên giá về lại gốc 36% số lần (239 lần); các nhịp tăng cao tương đương mà không phải sóng chéo là 33%. `
  + "Coi là sóng chéo khởi đầu rồi mua khi vượt điểm 5: tới mốc chốt lời trước 27% số lần (110 lần), phiên bất kỳ là 33%.";

// Measured 30/12/2026 on today's VN100 since 2016 by closes, turns of 5% (5 waves and falling diagonals also 10%), 120 sessions at most (spec
// 2026-12-28-song-elliott-design.md, Bài 20); fixed records, not worked out on the page.
const RISING: Partial<Record<Shape | Kind, string>> = {
  impulse: `${HEAD}ba điểm xác nhận hết 5 sóng (thủng đáy cuối trong sóng 5, đường 2-4, điểm 4). Giá rơi tới mốc của bài trước khi vượt lại điểm 5 ở 42% đến 61% số lần; phiên bất kỳ cùng xu hướng, cùng khoảng cách là 38% đến 58%. `
    + "Giá 20 và 60 phiên sau không khác ngày thường rõ, nên đây là lúc xem lại vị thế, chưa phải lý do để bán.",
  narrowing: DIAGONAL, widening: DIAGONAL, regular: flat, running: flat, expanded: flat,
  zigzag: `${HEAD}${FLAT}Sau zigzag, giá tới mốc chốt lời trước 56% số lần (180 lần); phiên bất kỳ cùng xu hướng, cùng khoảng cách là 53%.`,
  contracting: `${HEAD}mua khi đóng cửa trên đường B-D, dừng lỗ ở đáy sóng E, chốt lời cách giá mua bằng độ cao sóng A. Giá tới mốc chốt lời trước 33% số lần, phiên bất kỳ là 29%; chỉ có 30 lần nên chưa nói được gì.`,
};
const FALLING: Partial<Record<Shape | Kind, string>> = Object.fromEntries((["narrowing", "widening"] as const).map((s) => [s,
  `${HEAD}sau sóng chéo giảm, mua khi đóng cửa trên đường 2-4, dừng lỗ ở điểm 5, chốt lời ở gốc. Đảo chiều 5%: tới mốc chốt lời trước 29% số lần (102 lần), phiên bất kỳ là 35%; đảo chiều 10%: 40% (48 lần) so với 26%. Hai mức trái nhau, nên chưa thấy lợi thế.`]));

/** What the entries of Bài 20 did for the pattern just named, beside a session of the same trend with the same distances; null while there is no pattern. */
export function entryRecord(kind: Shape | Kind | null, rising: boolean): string | null {
  if (kind === null || kind === "none") return null;
  return (rising ? RISING : FALLING)[kind] ?? "Công thức vào lệnh của Bài 20: chưa đo với mẫu này.";
}

export function EntryRecord({ kind, rising }: { kind: Shape | Kind | null; rising: boolean }) {
  const text = entryRecord(kind, rising);
  return text && <p className="caption">{text}</p>;
}
