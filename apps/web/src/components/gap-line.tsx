"use client";
import { formatDecimal } from "../lib/format";
import { ChartLine } from "./chart-line";
import { NOT_FOR_INDEX } from "./chart-notes";
import { type PullbackView, dmy } from "./pullback-line";
import { AlertButton, AlertNote, useLevelAlert } from "./swing-marks";

/** The newest hard gap no close has gone through; low, high: the edges of the empty zone. */
export type Gap = { way: "up" | "down"; on: string; low: number; high: number; sessions: number };
/** from, to: its first and last session; on: the session that left it; back: the first close over its edge again. */
export type Island = { kind: "top" | "low"; from: string; to: string; on: string; sessions: number; back: string | null };
export type Gaps = { close: number; gap: Gap | null; island: Island | null };

const num = (v: number) => formatDecimal(String(v), 2);
const zone = (g: Gap) => `ngày ${dmy(g.on)}, vùng ${num(g.low)} đến ${num(g.high)}`;
const name = (i: Island) => (i.kind === "top" ? "ốc đảo đỉnh" : "ốc đảo đáy");

export function gapText(g: Gap, close: number): string {
  const up = g.way === "up";
  return `Gap ${up ? "lên" : "xuống"} ${zone(g)}, chưa phiên nào đóng cửa xuyên qua. ${close >= g.low && close <= g.high ? "Giá đang nằm trong vùng này. " : ""}`
    + `Đóng cửa ${up ? `dưới ${num(g.low)}` : `trên ${num(g.high)}`} mới coi là gap bị phá; bóng nến xuyên qua chưa tính.`;
}
export function islandText(i: Island): string {
  const span = i.from === i.to ? `trong phiên ${dmy(i.from)}` : `từ ${dmy(i.from)} đến ${dmy(i.to)}`;
  return `Ốc đảo ${i.kind === "top" ? "đỉnh" : "đáy"}: giá trơ trọi ${span}, gap cứng ở cả hai đầu, rời đảo bằng gap ${i.kind === "top" ? "xuống" : "lên"} ngày ${dmy(i.on)}.`
    + (i.back ? ` Ngày ${dmy(i.back)} giá đã đóng cửa trở lại vùng đảo.` : "");
}
export const gapSummary = ({ gap, island }: Gaps) => (island ? `${name(island)}, rời đảo ngày ${dmy(island.on)}` : gap ? `gap ${gap.way === "up" ? "lên" : "xuống"} ${zone(gap)}` : "");

// Measured 30/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 19); a fixed record, not worked out on the page.
export const ISLAND_RECORD = "Đã đo từ phiên rời đảo, so với ngày thường, đã trừ VN-Index; mỗi khoảng số là kết quả của 12 cách chia thời gian. Ốc đảo đỉnh, 149 lần: kém 3,4 đến 4,1 điểm % sau 20 phiên (rõ ở mọi cách chia, cả khi so với phiên cùng xu hướng); sau 60 phiên kém 3,6 đến 5,5, lúc rõ lúc không. "
  + "Chỉ tính từ 7/2021 thì kém 2,4 đến 3,7 và 2,2 đến 5,1, phần lớn cách chia không rõ. "
  + "Ốc đảo đáy, 267 lần: từ kém 0,2 đến hơn 0,7 điểm % sau 20 phiên, kém 0,4 đến 2,8 sau 60 phiên, không cách chia nào rõ, dù bài coi là dấu hiệu tăng giá.";
export const GAP_RECORD = "Vùng gap lên không phải hỗ trợ đặc biệt: giá về chạm rồi tăng 5% trước khi đóng cửa xuyên qua 46% số lần; lấy cùng vùng đó dời lên hoặc xuống 2% thì được 50% và 36%. Gap xuống làm kháng cự: 36%, dời đi thì 28% và 42%. "
  + "59% số gap lên bị đóng cửa xuyên trong 20 phiên, và sau đó giá không kém hơn thường.";
export function gapShort({ gaps, index }: PullbackView): string | null {
  if (!gaps) return null;
  if (index) return NOT_FOR_INDEX;
  if (gaps.island) return gaps.island.kind === "top" ? "sau ốc đảo đỉnh giá kém hơn thường sau 20 phiên, nhưng không còn rõ từ 7/2021" : "ốc đảo đáy không khác thường rõ";
  return "vùng gap không đỡ hay cản giá hơn mức giá khác";
}

/** Khoảng trống giá (Elliott, Bài 19, 30/12/2026) under Đường cổ on the daily chart, only while there is a gap or an island to tell; nothing is drawn. Not a buy or sell signal. */
export function GapLine({ pullback: { data }, onAlert }: { pullback: { data: PullbackView | null }; onAlert: () => void }) {
  const gaps = data?.gaps, alert = useLevelAlert(`${data?.symbol}-${data?.bar}-gap`, onAlert);
  if (!data || !gaps) return null;  // waiting and failure are told by Nhịp chỉnh, which reads the same answer
  const { gap, island } = gaps, up = gap?.way === "up";
  return (
    <ChartLine name="Khoảng trống giá" label="Khoảng trống giá" waiting={false} summary={island ? <strong>{gapSummary(gaps)}</strong> : gapSummary(gaps)} short={gapShort(data)} testId="gap">
      {island && <p>{islandText(island)}</p>}
      {gap && <p>{gapText(gap, gaps.close)}{" "}<AlertButton alert={alert} symbol={data.symbol} side={up ? "below" : "above"} price={(up ? gap.low : gap.high).toFixed(2)} /></p>}
      <AlertNote alert={alert} />
    </ChartLine>
  );
}

export function gapNotes(data: PullbackView | null) {
  return data?.bar && data.gaps ? <>
    {!data.index && <><p>{ISLAND_RECORD}</p><p>{GAP_RECORD}</p></>}
    <p>Tính đến phiên {dmy(data.bar)}. Gap cứng là cả cây nến nằm ngoài cây nến trước, cách từ 0,1%; nêu gap gần nhất trong 60 phiên chưa bị đóng cửa xuyên. Ốc đảo dài tối đa 20 phiên, nêu trong 20 phiên sau khi rời đảo. Gap mềm không nêu vì có ở khoảng 4 trong 10 phiên.
      {data.index && " Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số."} Không phải tín hiệu mua bán.</p>
  </> : null;
}
