"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import { NOT_FOR_INDEX, Short } from "./chart-notes";

type Zone = "under20" | "down" | "both" | "up" | "over80";
type Level = { level: number; price: number | null; away: number | null };
type Frame = { rsi: number; zone: Zone; bar: string; levels: Level[] };
/** highs: the two price highs with the RSI peak beside each; confirm: the low between them; broken: the first close under it. */
type FrameName = "day" | "week" | "month";
/** RSI of the four-hour bars stored after each close: how many sessions there are, and from which day. */
export type FourHours = { rsi: number; bar: string; sessions: number; since: string };
/** RSI beside its own MA9 (fast) and EMA45 (base), and the side the price's averages stand in with the Heiken Ashi candle (Elliott, Bài 22); null: not all in order. */
export type Strength = { rsi: number; fast: number; base: number; side: "up" | "down" | null; layers: "up" | "down" | null; bar: string };
export type RsiStory = { symbol: string; index: boolean; reason: string | null; bar: string | null; close: number | null; trend: "up" | "down" | null; frames: Record<FrameName, Frame | null>; hours: FourHours | null; strength: Record<"day" | "week", Strength | null> };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const FRAMES: [FrameName, string][] = [["day", "Ngày"], ["week", "Tuần"], ["month", "Tháng"]];
const ZONE: Record<Zone, string> = { under20: "từ 20 trở xuống", down: "20 đến 40", both: "40 đến 60", up: "60 đến 80", over80: "từ 80 trở lên" };
const BAND = 0.07;  // HOSE's daily price band for a ticker

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-rsi-theo-bai-design.md); a fixed record, not worked out on the page.
export const RSI_RECORD = [
  "Vùng 40–80 không riêng của xu hướng tăng: RSI tuần nằm trong đó 93% số tuần tăng, nhưng cũng 66% số tuần giảm.",
  "Mốc 40 không đặc biệt. Trong xu hướng tăng, RSI tuần giảm chạm 45, 40 và 35 rồi quay lên 5 điểm trước khi giảm thêm 5 điểm ở 41%, 50% và 57% số lần: càng thấp càng dễ quay lên, không có bậc riêng ở 40.",
  "RSI tuần về 37–43 rồi quay lên trong xu hướng tăng (261 lần): sau 20 và 60 phiên không khác bình thường rõ. Rơi xuống dưới 37 rồi mới quay lên (73 lần): sau 20 phiên kém bình thường khoảng 3,6 điểm %.",
  "RSI ngày từ 80 trở lên (171 lần): không thấy kém đi. Từ 20 trở xuống chỉ có 46 lần, chưa kết luận được.",
  "Đồng thuận của Elliott, Bài 22 là nến Heiken Ashi, EMA6, MA10, MA30 xếp lớp và RSI trên MA9, MA9 trên EMA45 (giảm thì ngược lại). Đồng thuận tăng không hơn thường rõ ở khung ngày (3.903 lần) và khung tuần (1.103 lần). "
    + "RSI lùi về EMA45 rồi cắt lên lại MA9 (2.899 lần) cũng không khác thường.",
];

const RSI_SHORT = "mốc 40 và mức từ 80 không khác thường rõ";

export const zoneText = (f: Frame) => `RSI ${formatDecimal(String(f.rsi), 1)}, vùng ${ZONE[f.zone]}`;
/** Where the lesson puts a value: 40 to 80 belongs to a rise, 20 to 60 to a fall, so 40 to 60 says neither. */
export const LESSON: Record<Zone, string> = { under20: "bài: dừng bán", down: "chỉ thuộc vùng giảm của bài", both: "thuộc cả vùng tăng và vùng giảm của bài", up: "chỉ thuộc vùng tăng của bài", over80: "bài: dừng mua" };
export const awayText = (away: number) => (away > 0 ? `+${formatRatio(String(away), 1)}` : formatRatio(String(away), 1));
/** The next session cannot close there: past HOSE's 7% band. Only the daily column of a ticker has such a bound. */
export const outOfBand = (frame: FrameName, index: boolean, away: number) => frame === "day" && !index && Math.abs(away) > BAND;

/** Elliott, Bài 10: while the daily RSI is between 40 and 60 the lesson looks one frame down, for a four-hour RSI under 40. Null in the other zones. */
function smaller({ frames, hours: h }: RsiStory): string | null {
  if (frames.day?.zone !== "both") return null;
  const head = "RSI ngày đang ở vùng giữa nên bài xem thêm khung nhỏ hơn: ";
  if (!h) return `${head}chưa có đủ nến giờ của mã này để tính RSI 4 giờ.`;
  return `${head}RSI 4 giờ ${formatDecimal(String(h.rsi), 1)} (phiên ${dmy(h.bar)}), ${h.rsi < 40 ? "dưới 40, bài coi là RSI ngày sắp rời vùng giữa để đi xuống" : "chưa dưới 40, bài coi là vẫn trong vùng giữa"}. Chưa đo: kho nến giờ mới có ${h.sessions} phiên, từ ${dmy(h.since)}.`;
}

const WAY = { up: "tăng", down: "giảm" };
export function strengthText({ rsi, fast, base, side, layers }: Strength): string {
  const [v, m, e] = [rsi, fast, base].map((x) => formatDecimal(String(x), 1));
  const said = side && side === layers ? `đồng thuận ${WAY[side]}` : side && layers ? `RSI xếp lớp ${WAY[side]}, giá xếp lớp ${WAY[layers]}: ngược chiều`
    : side ? `RSI xếp lớp ${WAY[side]}, giá chưa xếp lớp` : layers ? `giá xếp lớp ${WAY[layers]}, RSI chưa xếp lớp` : "giá và RSI đều chưa xếp lớp";
  return `RSI ${v}, MA9 ${m}, EMA45 ${e}; ${said}`;
}
// Measured 30/12/2026 by the rules of Elliott, Bài 22 in Kiểm chứng, from the first bar an agreement holds.
export const agreeRecord = (frame: "day" | "week", way: "up" | "down") => (way === "up" ? "Đã đo: không hơn thường rõ sau 20 và 60 phiên."
  : `Đã đo: kém thường ${frame === "day" ? "0,8" : "1,3"} điểm % sau 20 phiên, phần lớn vì xu hướng giảm có sẵn; từ 7/2021 không còn rõ.`);

/** RSI of the ticker by finished day, week and month; read only on the charts that show it. */
export function useRsi(symbol: string, on: boolean) {
  const [got, setGot] = useState<{ symbol: string; data: RsiStory | null } | null>(null);
  useEffect(() => {
    if (!on) return;
    let alive = true;
    api<RsiStory>(`trend/rsi/${encodeURIComponent(symbol)}`).then((data) => { if (alive) setGot({ symbol, data }); }, () => { if (alive) setGot({ symbol, data: null }); });
    return () => { alive = false; };
  }, [symbol, on]);
  const mine = on && got?.symbol === symbol ? got : null;
  return { data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

function Cell({ level, frame, index }: { level: Level | undefined; frame: FrameName; index: boolean }) {
  if (level?.price == null || level.away == null) return <td className="num">—</td>;
  return <td className={`num${outOfBand(frame, index, level.away) ? " muted" : ""}`}>{formatDecimal(String(level.price), 2)}<div className="caption">{awayText(level.away)}</div></td>;
}

/** RSI theo bài (DHE cao cấp, Bài 01, 28/12/2026): the zone by day, week and month and the closes that would bring RSI to the lesson's levels,
 * beside what was measured. Not a buy or sell signal. */
export function RsiZones({ rsi }: { rsi: ReturnType<typeof useRsi> }) {
  const { data: d, failed } = rsi;
  return (
    <div className="tb-channels tb-line" role="group" aria-label="RSI theo bài">
      <span className="caption">RSI theo bài</span>
      {!d && !failed && <span className="caption fx-loading" role="status">Đang tính…</span>}
      {failed && <span className="caption">Chưa tính được RSI theo bài.</span>}
      {d?.reason && <span className="caption">{d.reason}.</span>}
      {d && !d.reason && <details data-testid="rsi-zones">
        <summary>{FRAMES.map(([k, label], i) => <span key={k}>{i > 0 && " · "}{label}: <strong>{d.frames[k] ? formatDecimal(String(d.frames[k]!.rsi), 1) : "chưa đủ nến"}</strong></span>)}</summary>
        <ul>
          {FRAMES.map(([k, label]) => { const f = d.frames[k]; return f && <li key={k}>Khung {label.toLowerCase()}: {zoneText(f)} ({LESSON[f.zone]}).</li>; })}
          {FRAMES.map(([k, label]) => { if (k === "month") return null; const s = d.strength[k];
            return <li key={`s-${k}`}>Cường độ khung {label.toLowerCase()}: {s ? <>{strengthText(s)}.{!d.index && s.side && s.side === s.layers && ` ${agreeRecord(k, s.side)}`}</> : "chưa đủ nến cho EMA45 của RSI."}</li>; })}
          {smaller(d) && <li>{smaller(d)}</li>}
          <li>{d.trend === null ? "Chưa đủ 200 phiên để so MA50 với MA200." : `MA50 đang ${d.trend === "up" ? "trên" : "dưới"} MA200, tức xu hướng ${d.trend === "up" ? "tăng" : "giảm"} theo cách dùng để đo các số ở nút Số đo và cách tính.`}</li>
        </ul>
        <table aria-label="Giá đóng cửa đưa RSI về từng mốc">
          <caption className="caption">Giá đóng cửa đưa RSI về từng mốc, và cách giá {formatDecimal(String(d.close), 2)} bao nhiêu</caption>
          <thead><tr><th scope="col">RSI về</th>{FRAMES.map(([k, label]) => <th key={k} scope="col" className="num">{label}</th>)}</tr></thead>
          <tbody>{[80, 60, 40, 20].map((v) => <tr key={v}><th scope="row">{v}</th>
            {FRAMES.map(([k]) => <Cell key={k} frame={k} index={d.index} level={d.frames[k]?.levels.find((l) => l.level === v)} />)}</tr>)}</tbody>
        </table>
        <p className="caption">Phép tính ngược công thức RSI (14), không phải dự báo. Cột Ngày là giá đóng cửa của phiên kế tiếp{!d.index && ", số mờ nằm ngoài biên độ ±7% nên một phiên không tới được"}; cột Tuần
          và Tháng là giá đóng cửa của tuần, tháng chưa xong. Giá đổi sau mỗi kỳ và khi mã chia cổ tức, tách cổ phiếu.</p>
      </details>}
      {d && !d.reason && <Short text={d.index ? NOT_FOR_INDEX : RSI_SHORT} />}
    </div>
  );
}

export function rsiNotes(d: RsiStory | null) {
  return d && !d.reason ? <>
    <p><strong>Đã đo trên cổ phiếu VN100 từ 2016</strong></p>
    <ul>{RSI_RECORD.map((r) => <li key={r}>{r}</li>)}</ul>
    <p>Các mốc là cách gọi của bài, không phải tín hiệu mua bán. Tính đến phiên {dmy(d.bar!)}.</p>
  </> : null;
}
