"use client";
import { useState } from "react";
import { formatDecimal, formatRatio, formatVnd } from "../lib/format";

type Level = { level: string; on: string; away: string; loss: string };
export type Stop = { status: "missing" } | { status: "ok"; on: string; close: string; candle: Level | null; candle_reason: "no_bar" | "at_low" | null; passed: (Level & { broke: string }) | null; old_low: Level | null };
const day = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;

/** One level and what the buy loses there: "Đáy nến 25/12/2026: 96,00, thấp hơn 4,0%, lỗ khoảng 2.000.000". */
export const levelText = (name: string, l: Level) =>
  `${name} ${day(l.on)}: ${formatDecimal(l.level, 2)}, thấp hơn ${formatRatio(l.away.replace("-", ""), 1)}, lỗ khoảng ${formatVnd(l.loss)}`;

// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-diem-dung-lo-design.md); a fixed record, not worked out on the page.
export const STOP_RECORD = "Đã đo khoảng 9.000 lần mua ở phiên bất kỳ của các mã VN100 từ 2016, giữ tối đa 60 phiên, cắt khi giá đóng cửa dưới mức. "
  + "Không cắt: lời trung bình 4,4%, cứ 20 lần thì lần xấu nhất lỗ từ 24% trở lên. "
  + "Cắt ở đáy nến: lỗ lần xấu nhất đó còn 7%, nhưng lời trung bình chỉ 2,1%; 82% số lần bị cắt, và 35% bị cắt rồi giá lại lên trên giá mua. "
  + "Cắt ở đáy cũ: lời trung bình 4,0%, lần xấu nhất lỗ từ 19,5%; 29% bị cắt, 6% bị cắt rồi giá lại lên. "
  + "Mức càng sát thì lỗ mỗi lần càng nhỏ nhưng càng dễ bị cắt oan.";

// Measured 29/12/2026 the same way (spec, Đỉnh cũ vừa vượt): 972 buys at the close that passed an old high, sold from T+2 on.
export const PASSED_RECORD = "Đã đo 972 lần mua đúng phiên đóng cửa vượt đỉnh cũ của các mã VN100 từ 2016, giữ tối đa 60 phiên, từ T+2 mới bán được. "
  + "Dừng lỗ dưới đỉnh cũ: 76% bị cắt, 27% bị cắt rồi giá lại lên trên giá mua, lời trung bình 5,0%, cứ 20 lần thì lần xấu nhất lỗ từ 8,7%. "
  + "Dưới đáy cũ: 29% bị cắt, 4% bị cắt rồi giá lại lên, lời trung bình 5,7%, lần xấu nhất lỗ từ 20,7%. "
  + "Không cắt: lời trung bình 6,4%, lần xấu nhất lỗ từ 27,8%. "
  + "Bài Elliott 07 đặt dừng lỗ dưới đáy cũ, vì đỉnh vừa vượt hay bị thử lại; đổi lại, mỗi lần cắt lỗ nặng hơn. Khối lượng bùng nổ lúc vượt không làm kết quả khác nhiều.";

// Measured 30/12/2026 (same spec, Nới dừng lỗ): 6,366 buys, the 3,204 whose close went under the old low within 120 sessions.
export const HELD_RECORD = "Đã đo 3.204 lần giá đóng cửa dưới đáy cũ sau khi mua (các mã VN100 từ 2016, mua ở phiên bất kỳ). Nới mức xa thêm một khoảng bằng mức chịu lỗ ban đầu: 38% số lần giá về lại giá mua trước khi chạm mức mới; giá xáo trộn thứ tự là 49%. "
  + "Bán ngay phiên đó: mức giữa lỗ 11,5%, cứ 10 lần thì lần xấu nhất lỗ từ 18,6%. Giữ thêm 60 phiên: mức giữa lỗ 9,4%, nhưng lần xấu nhất lỗ từ 29,3%.";

const KEY = "thesis-stop-";
/** The level the owner picked before the buy, kept in this browser until the thesis of that ticker takes it. */
export const readStop = (symbol: string): string | null => { try { const v = window.localStorage.getItem(KEY + symbol); return v && /^\d+(\.\d+)?$/.test(v) ? v : null; } catch { return null; } };
export const clearStop = (symbol: string) => { try { window.localStorage.removeItem(KEY + symbol); } catch { /* private window */ } };

export function StopLevels({ symbol, stop }: { symbol: string; stop: Stop }) {
  const [kept, setKept] = useState(() => readStop(symbol));
  const [failed, setFailed] = useState(false);
  if (stop.status === "missing") return <p className="caption">Điểm dừng lỗ: chưa có giá đã lưu của {symbol}.</p>;
  const keep = (level: string) => {
    try { window.localStorage.setItem(KEY + symbol, level); setKept(level); setFailed(false); } catch { setFailed(true); }
  };
  const row = (name: string, l: Level, more = "") => <li>{levelText(name, l)}{more}.{" "}
    {kept === l.level ? <span className="caption">Đã giữ cho luận điểm.</span>
      : <button type="button" className="btn" aria-label={`Giữ mức ${formatDecimal(l.level, 2)} cho luận điểm`} onClick={() => keep(l.level)}>Giữ mức này cho luận điểm</button>}</li>;
  return (
    <div role="group" aria-label="Điểm dừng lỗ">
      <strong>Điểm dừng lỗ</strong>
      <ul>
        {stop.candle ? row("Đáy nến", stop.candle) : <li>{stop.candle_reason === "at_low" ? `Phiên ${day(stop.on)} đóng cửa đúng mức thấp nhất, nên đáy nến không cách giá.` : `Chưa có nến phiên ${day(stop.on)} nên không đọc được đáy nến.`}</li>}
        {stop.passed && row("Đỉnh cũ", stop.passed, `; đóng cửa vượt ngày ${day(stop.passed.broke)}`)}
        {stop.old_low ? row("Đáy cũ", stop.old_low) : <li>Không có đáy cũ nào dưới giá trong 250 phiên gần nhất.</li>}
      </ul>
      {failed && <p className="caption" role="alert">Trình duyệt không cho lưu; hãy ghi tay mức này vào luận điểm.</p>}
      {kept && <p className="caption">Sau khi ghi lệnh, mở Luận điểm đầu tư của {symbol} và bấm thêm điều kiện giá đóng cửa dưới {formatDecimal(kept, 2)}.</p>}
      <p className="caption">Tính nếu mua quanh giá đóng cửa {day(stop.on)} là {formatDecimal(stop.close, 2)} (nghìn đồng), chưa gồm phí và thuế. Cổ phiếu mua về sau T+2, nên hai phiên đầu chưa bán được dù giá đã xuống dưới mức.</p>
      <details><summary>Cắt lỗ trước đây được gì, mất gì</summary><p className="caption">{STOP_RECORD}</p></details>
      {stop.passed && <details><summary>Vừa vượt đỉnh: dừng lỗ dưới đỉnh cũ hay đáy cũ</summary><p className="caption">{PASSED_RECORD}</p></details>}
      <details><summary>Giá đã thủng mức mà nới mức xa thêm thì sao</summary><p className="caption">{HELD_RECORD}</p></details>
    </div>
  );
}
