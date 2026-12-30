"use client";
import { ChartLine } from "./chart-line";
import { NOT_FOR_INDEX } from "./chart-notes";
import { type Fall, type PullbackNow, type PullbackView, depthShort, depthText, dmy, type usePullback } from "./pullback-line";

/** Told while a fall runs, the averages stacked down or mixed since; once they stack up it is no longer the question. */
const shown = (n: PullbackNow | null | undefined): n is PullbackNow => !!n?.fall && n.order !== "up";

export const ageText = (f: Fall) => `Lớp giảm này tính từ ngày ${dmy(f.from)}, đã ${f.whole ? "" : "ít nhất "}${f.sessions} phiên.`;
export function bounceText({ bounce: b, order }: PullbackNow): string {
  if (!b) return order === "down" ? "Đang xếp lớp giảm, chưa có nhịp hồi nào trong 20 phiên qua." : "Ba đường chưa xếp lại lớp tăng, không có nhịp hồi nào trong 20 phiên qua.";
  return b.end === null ? `Đang có nhịp hồi từ ngày ${dmy(b.from)}: ${depthText(b)}.` : `Nhịp hồi gần nhất từ ngày ${dmy(b.from)}, nến đỏ lại ngày ${dmy(b.end)}: ${depthText(b)}.`;
}
export const bounceSummary = ({ bounce: b, fall: f }: PullbackNow) => `${f ? `lớp giảm đã ${f.whole ? "" : "ít nhất "}${f.sessions} phiên · ` : ""}${b ? `${b.end === null ? `đang hồi từ ${dmy(b.from)}` : `đỏ lại ngày ${dmy(b.end)}`}, ${depthShort(b)}` : "không có nhịp hồi trong 20 phiên qua"}`;

// Measured 30/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 16); a fixed record, not worked out on the page.
export const BOUNCE_RECORD = "Đã đo từ lúc nến đỏ lại, so với ngày thường, đã trừ VN-Index: 4.721 nhịp chỉ chạm EMA6, MA10 kém khoảng 1,1 điểm % sau 20 phiên và sau 60 phiên, đều rõ; 3.672 nhịp chạm MA30 kém 0,4 điểm % sau 20 phiên (rõ) và 0,3 sau 60 phiên (không rõ). "
  + "Chỉ tính từ 7/2021 thì không còn rõ: nhịp ngắn kém 0,6 và 0,0, nhịp chạm MA30 kém 0,3 và 0,2. Mức kém này phần lớn là do xu hướng giảm đang có: so với một nến đỏ bất kỳ khi đang xếp lớp giảm, nhịp ngắn chỉ kém thêm 0,2 đến 0,7 điểm % sau 20 phiên và thường không rõ.";
export const BOUNCE_REACH = "Bài 16 nói khi giảm giá hiếm khi hồi tới MA30, nhưng đo được 42% nhịp hồi chạm MA30. Vì vậy chạm MA30 cũng chưa phải dấu hiệu đảo chiều.";

// Measured 30/12/2026 (same spec, "Tuổi của lớp giảm"): 3,654 finished falls, each from its first full order down to the next full order up.
export const AGE_RECORD = "Ở VN100 từ 2016, một nửa số đợt trước dài hơn 23 phiên, một phần tư dài từ 38 phiên. Đã lâu không có nghĩa là sắp hết: dù đã qua 10, 20, 30 hay 40 phiên, thường vẫn còn khoảng 16 đến 17 phiên nữa.";
export const AGE_NOTE = "Tuổi của lớp giảm tính từ phiên đầu ba đường xếp đủ lớp giảm tới phiên đầu xếp đủ lớp tăng, đo trên 3.654 đợt. Giá xáo trộn thứ tự cho độ dài gần như vậy (nửa số đợt dài hơn 22 phiên), nên độ dài này chủ yếu do cách tính đường trung bình. "
  + "Khi lớp giảm hiện ra, giá thường đã giảm khoảng 10% từ đỉnh; sau đó 32% số đợt giảm thêm từ 10%. Các dấu hiệu như đóng cửa trên MA30, RSI lên trên 50, MACD cắt lên Signal chỉ đúng hơn giá xáo trộn 2 đến 3 điểm %, và mua lúc đó không tốt hơn ngày thường.";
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
  return <ChartLine name="Nhịp hồi" label="Nhịp hồi" waiting={false} summary={bounceSummary(n)} short={bounceShort(data)} testId="bounce"><p>{ageText(n.fall!)}{!data.index && ` ${AGE_RECORD}`}</p><p>{bounceText(n)}</p></ChartLine>;
}

export function bounceNotes(data: PullbackView | null) {
  return data?.bar && shown(data.now) ? <>
    {!data.index && <><p>{BOUNCE_RECORD}</p><p>{BOUNCE_REACH}</p><p>{AGE_NOTE}</p></>}
    <p>Tính đến phiên {dmy(data.bar)}. Nhịp hồi là chuỗi nến Heiken Ashi xanh khi ba đường đang xếp lớp giảm, chạm tính cả râu nến; nến này chỉ dùng để gọi màu.
      {data.index && " Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số."} Không phải tín hiệu mua bán.</p>
  </> : null;
}
