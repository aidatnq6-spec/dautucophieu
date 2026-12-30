"use client";
import { ChartLine } from "./chart-line";
import { NOT_FOR_INDEX } from "./chart-notes";
import { type PullbackNow, type PullbackView, depthShort, depthText, dmy, type usePullback } from "./pullback-line";

/** A bounce is told in a fall, or while the averages are mixed after one; once they stack up it is no longer the question. */
const shown = (n: PullbackNow | null | undefined): n is PullbackNow => !!n && (n.order === "down" || (n.order === null && !!n.bounce));

export function bounceText({ bounce: b }: PullbackNow): string {
  if (!b) return "Đang xếp lớp giảm, chưa có nhịp hồi nào trong 20 phiên qua.";
  return b.end === null ? `Đang có nhịp hồi từ ngày ${dmy(b.from)}: ${depthText(b)}.` : `Nhịp hồi gần nhất từ ngày ${dmy(b.from)}, nến đỏ lại ngày ${dmy(b.end)}: ${depthText(b)}.`;
}
export const bounceSummary = ({ bounce: b }: PullbackNow) => (b ? `${b.end === null ? `đang hồi từ ${dmy(b.from)}` : `đỏ lại ngày ${dmy(b.end)}`}, ${depthShort(b)}` : "không có trong 20 phiên qua");

// Measured 30/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 16); a fixed record, not worked out on the page.
export const BOUNCE_RECORD = "Đã đo từ lúc nến đỏ lại, so với ngày thường, đã trừ VN-Index: 4.721 nhịp chỉ chạm EMA6, MA10 kém khoảng 1,1 điểm % sau 20 phiên và sau 60 phiên, đều rõ; 3.672 nhịp chạm MA30 kém 0,4 điểm % sau 20 phiên (rõ) và 0,3 sau 60 phiên (không rõ). "
  + "Chỉ tính từ 7/2021 thì không còn rõ: nhịp ngắn kém 0,6 và 0,0, nhịp chạm MA30 kém 0,3 và 0,2. Mức kém này phần lớn là do xu hướng giảm đang có: so với một nến đỏ bất kỳ khi đang xếp lớp giảm, nhịp ngắn chỉ kém thêm 0,2 đến 0,7 điểm % sau 20 phiên và thường không rõ.";
export const BOUNCE_REACH = "Bài 16 nói khi giảm giá hiếm khi hồi tới MA30, nhưng đo được 42% nhịp hồi chạm MA30. Vì vậy chạm MA30 cũng chưa phải dấu hiệu đảo chiều.";

export function bounceShort(d: PullbackView): string | null {
  if (!shown(d.now)) return null;
  if (d.index) return NOT_FOR_INDEX;
  const b = d.now.bounce;
  if (b?.end && b.depth === "near") return "hồi chỉ chạm EMA6, MA10 rồi đỏ lại thì kém hơn thường, nhưng không còn rõ từ 7/2021";
  if (b?.end && b.depth === "base") return "hồi chạm MA30 rồi đỏ lại thì kém hơn thường một chút sau 20 phiên, nhưng không còn rõ từ 7/2021";
  return b?.end === null ? "nến xanh trong lớp giảm chưa phải đảo chiều" : null;
}

/** Nhịp hồi (Elliott, Bài 16, 30/12/2026): Nhịp chỉnh turned over, under it on the daily chart; nothing is drawn. Not a buy or sell signal. */
export function BounceLine({ pullback: { data } }: { pullback: Pick<ReturnType<typeof usePullback>, "data" | "failed"> }) {
  const n = data?.now;
  if (!data || !shown(n)) return null;  // waiting and failure are told by Nhịp chỉnh, which reads the same answer
  return <ChartLine name="Nhịp hồi" label="Nhịp hồi" waiting={false} summary={bounceSummary(n)} short={bounceShort(data)} testId="bounce"><p>{bounceText(n)}</p></ChartLine>;
}

export function bounceNotes(data: PullbackView | null) {
  return data?.bar && shown(data.now) ? <>
    {!data.index && <><p>{BOUNCE_RECORD}</p><p>{BOUNCE_REACH}</p></>}
    <p>Tính đến phiên {dmy(data.bar)}. Nhịp hồi là chuỗi nến Heiken Ashi xanh khi ba đường đang xếp lớp giảm, chạm tính cả râu nến; nến này chỉ dùng để gọi màu.
      {data.index && " Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số."} Không phải tín hiệu mua bán.</p>
  </> : null;
}
