import { formatDecimal, formatRatio, formatVnd } from "../lib/format";

type Side = { level: string; on: string; away: string; money: string };
export type Room = { on: string; close: string; above: Side | null; below: Side | null; room: string | null; wave?: string | null; narrow: boolean; near_low: boolean };
const day = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;
const pct = (v: string) => formatRatio(v.replace("-", ""), 1);

export const narrowText = (symbol: string, r: Room) =>
  `${symbol} có dư địa hẹp: từ đáy cũ ${formatDecimal(r.below!.level, 2)} đến đỉnh cũ ${formatDecimal(r.above!.level, 2)} chỉ ${pct(r.room!)}. Bài học đặt mức tối thiểu 15%.`;
export const nearLowText = (symbol: string, r: Room) =>
  `${symbol} đang sát đáy cũ ${formatDecimal(r.below!.level, 2)} (${day(r.below!.on)}), chỉ cao hơn mức đó ${formatRatio((Number(r.close) / Number(r.below!.level) - 1).toFixed(4), 1)}.`;
// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-du-dia-gia-design.md); fixed records, not worked out on the page.
export const NARROW_RECORD = "Đã đo 3.068 lần như vậy của các mã VN100 từ 2016: sau 60 phiên kém ngày thường khoảng 1,3 điểm % so với VN-Index. Tính riêng từ giữa 2021, chênh lệch nhỏ hơn và không còn rõ.";
export const NEAR_LOW_RECORD = "Đã đo 1.359 lần như vậy của các mã VN100 từ 2016: sau 60 phiên kém ngày thường khoảng 2 điểm % so với VN-Index. Tính riêng từ giữa 2021, chênh lệch nhỏ hơn và không còn rõ.";

/** Dư địa giá (DHE Bài 05, 27/12/2026): what could be gained to the old high and lost to the old low. Not a forecast. */
export function PriceRoom({ room }: { room: Room }) {
  return (
    <div role="group" aria-label="Dư địa giá">
      <strong>Dư địa giá</strong>
      <ul>
        <li>{room.above ? `Đỉnh cũ gần nhất phía trên: ${formatDecimal(room.above.level, 2)} (${day(room.above.on)}), cao hơn ${pct(room.above.away)}, lời khoảng ${formatVnd(room.above.money)} nếu tới đó.` : "Không có đỉnh cũ nào phía trên giá."}</li>
        <li>{room.below ? `Đáy cũ gần nhất phía dưới: ${formatDecimal(room.below.level, 2)} (${day(room.below.on)}), thấp hơn ${pct(room.below.away)}, lỗ khoảng ${formatVnd(room.below.money)} nếu về đó.` : "Không có đáy cũ nào phía dưới giá."}</li>
        {room.room && <li>Khoảng giữa hai mức: {pct(room.room)}.</li>}
      </ul>
      <p className="caption">Xét 12 đỉnh, đáy gần nhất, là chỗ giá đóng cửa đảo chiều từ 10%, so với giá đóng cửa {day(room.on)} là {formatDecimal(room.close, 2)} (nghìn đồng). Giá không chắc sẽ tới mức nào.</p>
    </div>
  );
}
