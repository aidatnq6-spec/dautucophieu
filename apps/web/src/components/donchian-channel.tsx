"use client";
import { ChartLine } from "./chart-line";
import { NOT_FOR_INDEX } from "./chart-notes";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import type { Segment } from "./channel-overlay";
import type { Overlay } from "./swing-marks";

type Size = "narrow" | "usual" | "wide";
type Frame = "1W" | "1D";
type Name = "upper" | "middle" | "lower";
/** narrower: the share of the two years (daily: 250 sessions) before with a narrower channel; out: the newest week closed past the channel before it, of size out_size. */
export type Channel20 = { upper: number; middle: number; lower: number; width: number; narrower: number | null; size: Size | null; out: "up" | "down" | null; out_size: Size | null;
  lines: Record<Name, { t: string; p: number }[]> };
export type DonchianView = { symbol: string; index: boolean; frame: Frame; reason: string | null; bar: string | null; close: number | null; channel: Channel20 | null };

const KEY: Record<Frame, string> = { "1W": "trend-donchian", "1D": "trend-donchian-day" };
const WORD = { "1W": { unit: "tuần", newest: "Tuần gần nhất", past: "2 năm trước", need: "2 năm" }, "1D": { unit: "phiên", newest: "Phiên gần nhất", past: "250 phiên trước", need: "250 phiên" } } as const;
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);
/** The daily chart already carries averages and highs, lows, so its channel starts hidden. */
export const shownFrom = (kept: string | null, frame: Frame) => (frame === "1W" ? kept !== "0" : kept === "1");
const readShown = (frame: Frame) => { try { return shownFrom(typeof window === "undefined" ? null : window.localStorage.getItem(KEY[frame]), frame); } catch { return shownFrom(null, frame); } };

/** The three lines to the last finished week or session; the middle one dashed. */
export function donchianOverlay(d: DonchianView): Overlay | null {
  if (!d.channel) return null;
  const segments: Segment[] = (["upper", "middle", "lower"] as const).filter((n) => d.channel!.lines[n].length > 1)
    .map((n) => ({ key: `dc-${n}`, color: "var(--muted)", width: 1, style: n === "middle" ? 2 : 0, points: d.channel!.lines[n] }));
  return { segments, markers: [] };
}

export const edgesText = (c: Channel20) => `Cạnh trên ${num(c.upper)}, đường giữa ${num(c.middle)}, cạnh dưới ${num(c.lower)}; rộng ${formatRatio(String(c.width), 1)}.`;
export function sizeText(c: Channel20, frame: Frame): string {
  if (c.size === null || c.narrower === null) return `Chưa đủ ${WORD[frame].need} để biết kênh đang hẹp hay rộng.`;
  return `Kênh ${{ narrow: "đang hẹp", usual: "rộng vừa phải", wide: "đang rộng" }[c.size]}: ${formatRatio(String(c.narrower), 0)} số ${WORD[frame].unit} trong ${WORD[frame].past} có kênh hẹp hơn.`;
}
export function outText(c: Channel20, frame: Frame): string | null {
  if (!c.out) return null;
  return `${WORD[frame].newest} đóng cửa ${c.out === "up" ? "trên cạnh trên" : "dưới cạnh dưới"} của 20 ${WORD[frame].unit} trước đó${c.out_size === "narrow" ? ", lúc ấy kênh hẹp" : ""}.`;
}

export const donchianSummary = (c: Channel20, frame: Frame): string => [`${num(c.lower)} đến ${num(c.upper)}`, c.size && { narrow: "đang hẹp", usual: "rộng vừa phải", wide: "đang rộng" }[c.size],
  c.out && `${WORD[frame].newest.toLowerCase()} ${c.out === "up" ? "trên cạnh trên" : "dưới cạnh dưới"}`].filter(Boolean).join(" · ");

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-phan-ky-macd-tuan-design.md); fixed records, not worked out on the page.
export const NARROW_RECORD = "Kênh hẹp là hẹp hơn ít nhất 80% số tuần trong 2 năm trước. Đã đo 279 lần giá đóng cửa tuần vượt kênh hẹp lần đầu trong 20 tuần: sau 20 phiên hơn ngày thường khoảng 2,0 điểm % so với VN-Index, rõ; 46% số lần vẫn kém VN-Index. "
  + "Kết quả này không chắc: đổi số tuần của kênh hoặc mức hẹp thì phần lớn không còn rõ.";
export const MIDDLE_RECORD = "Đường giữa không phải chỗ đỡ: 2.862 lần giá chạm đường này khi MA50 trên MA200, sau 20 phiên kém ngày thường khoảng 0,9 điểm %, sau 60 phiên khoảng 1,4 điểm %, đều rõ. 53% số lần giá lên tới cạnh trên trước khi chạm cạnh dưới.";

// Measured 29/12/2026 the same way on the daily candles (same spec, "Khung Ngày").
export const DAY_RECORD = "Kênh hẹp là hẹp hơn ít nhất 80% số phiên trong 250 phiên trước. Đã đo trên VN100 từ 2016, so với ngày thường, đã trừ VN-Index. Vượt cạnh trên khi kênh hẹp, lần đầu trong 20 phiên: 1.149 lần, kém 1,1 điểm % sau 20 phiên và 2,7 sau 60 phiên, đều rõ, "
  + "ngược với bài và ngược với khung tuần; kênh 30 phiên cũng vậy, kênh 55 phiên thì không rõ. Vượt cạnh trên nói chung (2.536 lần) hay với khối lượng từ 1,5 lần (1.905 lần): không khác rõ.";
export const DAY_LOST = "Đóng cửa dưới cạnh dưới lần đầu trong 20 phiên: 2.465 lần, kém 0,9 điểm % sau 20 phiên (rõ), sau 60 phiên không rõ. Chạm đường giữa khi MA50 trên MA200 (8.043 lần): không khác rõ, nên đường giữa không phải chỗ đỡ.";

const DONCHIAN_SHORT = { "1W": "vượt kênh hẹp thì tốt hơn thường sau 20 phiên nhưng không chắc; đường giữa không phải chỗ đỡ", "1D": "vượt kênh hẹp ở khung ngày thì kém hơn thường, ngược với bài; đường giữa không phải chỗ đỡ" };

/** The channel of the ticker on its weekly or daily chart; each chart's switch is remembered on this browser. */
export function useDonchian(symbol: string, frame: Frame | null) {
  const [shown, setShown] = useState<Record<Frame, boolean>>(() => ({ "1W": readShown("1W"), "1D": readShown("1D") }));
  const on = frame !== null && shown[frame];
  const key = on ? `${encodeURIComponent(symbol)}${frame === "1D" ? "?frame=1D" : ""}` : null;
  const [got, setGot] = useState<{ symbol: string; data: DonchianView | null } | null>(null);
  useEffect(() => {
    if (!key) return;
    let alive = true;
    api<DonchianView>(`trend/donchian/${key}`).then((data) => { if (alive) setGot({ symbol: key, data }); }, () => { if (alive) setGot({ symbol: key, data: null }); });
    return () => { alive = false; };
  }, [key]);
  const choose = (v: boolean) => { if (!frame) return; setShown((old) => ({ ...old, [frame]: v })); try { window.localStorage.setItem(KEY[frame], v ? "1" : "0"); } catch { /* not kept */ } };
  const mine = key !== null && got?.symbol === key ? got : null;
  return { frame, on, choose, data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** Kênh Donchian 20 tuần (DHE cao cấp, Bài 02, 28/12/2026) beside the weekly chart, 20 phiên beside the daily one (29/12/2026). Not a buy or sell signal. */
export function DonchianChannel({ donchian }: { donchian: ReturnType<typeof useDonchian> }) {
  const { on, data, failed } = donchian, c = data?.channel, frame = donchian.frame ?? "1W", unit = WORD[frame].unit;
  if (!on) return null;
  return (
    <ChartLine name={`Kênh Donchian 20 ${unit}`} label="Kênh Donchian" waiting={!data && !failed} testId="donchian"
      trouble={failed ? "Chưa tính được kênh." : data?.reason ? `${data.reason}.` : data && !c && `Chưa đủ 20 ${unit} đã xong.`}
      summary={c && donchianSummary(c, frame)} short={data?.index ? NOT_FOR_INDEX : DONCHIAN_SHORT[frame]}>
      {c && <><p>{edgesText(c)} {sizeText(c, frame)}</p>{outText(c, frame) && <p>{outText(c, frame)}</p>}</>}
    </ChartLine>
  );
}

export function donchianNotes(data: DonchianView | null) {
  const day = data?.frame === "1D", unit = day ? "phiên" : "tuần";
  return data?.bar && data.channel ? <>
    {!data.index && <><p>{day ? DAY_RECORD : NARROW_RECORD}</p><p>{day ? DAY_LOST : MIDDLE_RECORD}</p></>}
    <p>Cạnh trên và cạnh dưới là giá cao nhất và thấp nhất 20 {unit}, kể cả râu nến, đến {unit} đã xong gần nhất ({!day && "bắt đầu "}{dmy(data.bar)}); nét đứt là đường giữa.
      {data.index && " Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số."} Không phải tín hiệu mua bán.</p>
  </> : null;
}
