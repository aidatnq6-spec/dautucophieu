"use client";
import { formatDecimal } from "../lib/format";
import { ChartLine } from "./chart-line";
import { NOT_FOR_INDEX } from "./chart-notes";
import { type PullbackView, dmy } from "./pullback-line";
import { AlertButton, AlertNote, useLevelAlert } from "./swing-marks";

/** kind "high": a head and shoulders at a top, "low" upside down. neck: the neckline at the last session, or on the day that settled it; edge: the right shoulder's close. */
export type Neck = { kind: "high" | "low"; state: "waiting" | "passed" | "failed"; left: string; head: string; right: string; neck: number; edge: number; on: string | null; sessions: number };

const num = (v: number) => formatDecimal(String(v), 2);
const name = (n: Neck) => (n.kind === "high" ? "vai đầu vai" : "vai đầu vai ngược");
const sides = (n: Neck) => (n.kind === "high" ? ["dưới", "trên"] : ["trên", "dưới"]);

export function neckText(n: Neck): string {
  const [past, back] = sides(n), shape = `${n.kind === "high" ? "Vai đầu vai" : "Vai đầu vai ngược"}: vai trái ${dmy(n.left)}, đầu ${dmy(n.head)}, vai phải ${dmy(n.right)}.`;
  if (n.state === "waiting") return `${shape} Chờ đóng cửa ${past} đường cổ ${num(n.neck)} để xác nhận; đóng cửa ${back} vai phải ${num(n.edge)} thì mẫu hỏng.`;
  return n.state === "passed" ? `${shape} Đã đóng cửa ${past} đường cổ ngày ${dmy(n.on!)}.` : `${shape} Đã đóng cửa ${back} vai phải ngày ${dmy(n.on!)}, mẫu hỏng.`;
}
export const neckSummary = (n: Neck) => (n.state === "waiting" ? `${name(n)} đang chờ, đường cổ ${num(n.neck)}`
  : n.state === "passed" ? `${name(n)}, đã đóng cửa ${sides(n)[0]} đường cổ ngày ${dmy(n.on!)}` : `${name(n)} đã hỏng ngày ${dmy(n.on!)}`);

// Measured 30/12/2026 on today's VN100 since 2016 (spec 2026-12-28-song-elliott-design.md, Bài 18); a fixed record, not worked out on the page.
export const NECK_RECORD = "Đã đo từ phiên đóng cửa qua đường cổ, so với ngày thường, đã trừ VN-Index. Vai đầu vai, 153 lần: kém 2,3 điểm % sau 20 phiên (rõ) và 3,5 sau 60 phiên (không rõ); chỉ tính từ 7/2021 thì kém 0,4 và 0,3, đều không rõ. "
  + "Vai đầu vai ngược, 108 lần: hơn 1,2 và 0,2 điểm %, đều không rõ.";
export const NECK_WAIT = "Mẫu chưa qua đường cổ thì chưa phải đảo chiều: trong 135 mẫu vai đầu vai còn chờ lúc vai phải hiện ra, 49% về sau thủng đường cổ, 35% vượt vai phải, 16% hết 120 phiên vẫn chưa ngã ngũ. Mẫu ngược, 164 lần: 55% vượt đường cổ, 34% hỏng, 12% chưa ngã ngũ.";
// The same way, for Bài 23. H runs from the head to the neckline; the way is counted from the close that passed the neckline.
const reach = (times: string, went: string, usual: string) => `Bài lấy H (khoảng cách từ đầu tới đường cổ) làm thước chốt lời 1 đến 4 lần. Đã đo ${times} lần giá đóng cửa qua đường cổ, đi thêm được bao xa trong 250 phiên trước khi đóng cửa ngược qua vai phải: ${went}. `
  + `Từ một phiên bất kỳ cùng xu hướng, quãng tương tự đạt ${usual}, nên không khác nhau rõ. Mẫu này không làm giá đi xa hơn; đừng coi 3H, 4H là đích.`;
export const REACH_RECORD = { high: reach("136 đến 145", "1H 35%, 2H 8%, 3H 1%, 4H 0%", "25%, 5%, 0%, 0%"), low: reach("106", "1H 43%, 2H 28%, 3H 20%, 4H 15%", "40%, 25%, 18%, 13%") };
export function neckShort({ neck: n, index }: PullbackView): string | null {
  if (!n || n.state === "failed") return null;
  if (index) return NOT_FOR_INDEX;
  return n.kind === "high" ? "thủng đường cổ thì kém hơn thường sau 20 phiên, nhưng không còn rõ từ 7/2021" : "vượt đường cổ thì không khác thường rõ";
}

/** Đường cổ (Elliott, Bài 18, 30/12/2026) under Ba đường đồng pha on the daily chart, only while there is a shape to tell; nothing is drawn. Not a buy or sell signal. */
export function NeckLine({ pullback: { data }, onAlert }: { pullback: { data: PullbackView | null }; onAlert: () => void }) {
  const n = data?.neck, alert = useLevelAlert(`${data?.symbol}-${data?.bar}-neck`, onAlert);
  if (!data || !n) return null;  // waiting and failure are told by Nhịp chỉnh, which reads the same answer
  return (
    <ChartLine name="Đường cổ" label="Đường cổ" waiting={false} summary={neckSummary(n)} short={neckShort(data)} testId="neck">
      <p>{neckText(n)}</p>
      {n.state === "waiting" && <p>Đường cổ đi chéo nên mức này đổi sau mỗi phiên.{" "}<AlertButton alert={alert} symbol={data.symbol} side={n.kind === "high" ? "below" : "above"} price={n.neck.toFixed(2)} /></p>}
      <AlertNote alert={alert} />
    </ChartLine>
  );
}

export function neckNotes(data: PullbackView | null) {
  return data?.bar && data.neck ? <>
    {!data.index && <><p>{NECK_RECORD}</p><p>{NECK_WAIT}</p><p>{REACH_RECORD[data.neck.kind]}</p></>}
    <p>Tính đến phiên {dmy(data.bar)}, theo giá đóng cửa đảo chiều từ 10%. Hai vai lệch nhau không quá 10%, đầu cách mỗi vai ít nhất 3%; đường cổ nối hai điểm đảo chiều ở giữa. Mẫu chờ tối đa 120 phiên, đã ngã ngũ thì còn nêu trong 20 phiên.
      {data.index && " Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số."} Không phải tín hiệu mua bán.</p>
  </> : null;
}
