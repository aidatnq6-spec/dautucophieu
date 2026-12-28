"use client";
import { ChartLine } from "./chart-line";
import { NOT_FOR_INDEX } from "./chart-notes";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import type { Segment } from "./channel-overlay";
import type { Overlay } from "./swing-marks";

type Size = "narrow" | "usual" | "wide";
type Name = "upper" | "middle" | "lower";
/** narrower: the share of the two years before with a narrower channel; out: the newest week closed past the channel before it, of size out_size. */
export type Channel20 = { upper: number; middle: number; lower: number; width: number; narrower: number | null; size: Size | null; out: "up" | "down" | null; out_size: Size | null;
  lines: Record<Name, { t: string; p: number }[]> };
export type DonchianView = { symbol: string; index: boolean; reason: string | null; bar: string | null; close: number | null; channel: Channel20 | null };

const KEY = "trend-donchian";
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);
const readShown = () => { try { return typeof window === "undefined" || window.localStorage.getItem(KEY) !== "0"; } catch { return true; } };

/** The three lines to the last finished week; the middle one dashed. */
export function donchianOverlay(d: DonchianView): Overlay | null {
  if (!d.channel) return null;
  const segments: Segment[] = (["upper", "middle", "lower"] as const).filter((n) => d.channel!.lines[n].length > 1)
    .map((n) => ({ key: `dc-${n}`, color: "var(--muted)", width: 1, style: n === "middle" ? 2 : 0, points: d.channel!.lines[n] }));
  return { segments, markers: [] };
}

export const edgesText = (c: Channel20) => `Cạnh trên ${num(c.upper)}, đường giữa ${num(c.middle)}, cạnh dưới ${num(c.lower)}; rộng ${formatRatio(String(c.width), 1)}.`;
export function sizeText(c: Channel20): string {
  if (c.size === null || c.narrower === null) return "Chưa đủ 2 năm để biết kênh đang hẹp hay rộng.";
  return `Kênh ${{ narrow: "đang hẹp", usual: "rộng vừa phải", wide: "đang rộng" }[c.size]}: ${formatRatio(String(c.narrower), 0)} số tuần trong 2 năm trước có kênh hẹp hơn.`;
}
export function outText(c: Channel20): string | null {
  if (!c.out) return null;
  return `Tuần gần nhất đóng cửa ${c.out === "up" ? "trên cạnh trên" : "dưới cạnh dưới"} của 20 tuần trước đó${c.out_size === "narrow" ? ", lúc ấy kênh hẹp" : ""}.`;
}

export const donchianSummary = (c: Channel20): string => [`${num(c.lower)} đến ${num(c.upper)}`, c.size && { narrow: "đang hẹp", usual: "rộng vừa phải", wide: "đang rộng" }[c.size],
  c.out && `tuần gần nhất ${c.out === "up" ? "trên cạnh trên" : "dưới cạnh dưới"}`].filter(Boolean).join(" · ");

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-phan-ky-macd-tuan-design.md); fixed records, not worked out on the page.
export const NARROW_RECORD = "Kênh hẹp là hẹp hơn ít nhất 80% số tuần trong 2 năm trước. Đã đo 279 lần giá đóng cửa tuần vượt kênh hẹp lần đầu trong 20 tuần: sau 20 phiên hơn ngày thường khoảng 2,0 điểm % so với VN-Index, rõ; 46% số lần vẫn kém VN-Index. "
  + "Kết quả này không chắc: đổi số tuần của kênh hoặc mức hẹp thì phần lớn không còn rõ.";
export const MIDDLE_RECORD = "Đường giữa không phải chỗ đỡ: 2.862 lần giá chạm đường này khi MA50 trên MA200, sau 20 phiên kém ngày thường khoảng 0,9 điểm %, sau 60 phiên khoảng 1,4 điểm %, đều rõ. 53% số lần giá lên tới cạnh trên trước khi chạm cạnh dưới.";

const DONCHIAN_SHORT = "vượt kênh hẹp thì tốt hơn thường sau 20 phiên nhưng không chắc; đường giữa không phải chỗ đỡ";

/** The channel of the ticker on its weekly chart; the switch is remembered on this browser. */
export function useDonchian(symbol: string, weekly: boolean) {
  const [on, setOn] = useState(readShown);
  const key = weekly && on ? symbol : null;
  const [got, setGot] = useState<{ symbol: string; data: DonchianView | null } | null>(null);
  useEffect(() => {
    if (!key) return;
    let alive = true;
    api<DonchianView>(`trend/donchian/${encodeURIComponent(key)}`).then((data) => { if (alive) setGot({ symbol: key, data }); }, () => { if (alive) setGot({ symbol: key, data: null }); });
    return () => { alive = false; };
  }, [key]);
  const choose = (v: boolean) => { setOn(v); try { window.localStorage.setItem(KEY, v ? "1" : "0"); } catch { /* not kept */ } };
  const mine = key !== null && got?.symbol === key ? got : null;
  return { on, choose, data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** Kênh Donchian 20 tuần (DHE cao cấp, Bài 02, 28/12/2026) beside the weekly chart. Not a buy or sell signal. */
export function DonchianChannel({ donchian }: { donchian: ReturnType<typeof useDonchian> }) {
  const { on, data, failed } = donchian, c = data?.channel;
  if (!on) return null;
  return (
    <ChartLine name="Kênh Donchian 20 tuần" label="Kênh Donchian" waiting={!data && !failed} testId="donchian"
      trouble={failed ? "Chưa tính được kênh." : data?.reason ? `${data.reason}.` : data && !c && "Chưa đủ 20 tuần đã xong."}
      summary={c && donchianSummary(c)} short={data?.index ? NOT_FOR_INDEX : DONCHIAN_SHORT}>
      {c && <><p>{edgesText(c)} {sizeText(c)}</p>{outText(c) && <p>{outText(c)}</p>}</>}
    </ChartLine>
  );
}

export function donchianNotes(data: DonchianView | null) {
  return data?.bar && data.channel ? <>
    {!data.index && <><p>{NARROW_RECORD}</p><p>{MIDDLE_RECORD}</p></>}
    <p>Cạnh trên và cạnh dưới là giá cao nhất và thấp nhất 20 tuần, kể cả râu nến, đến tuần đã xong gần nhất (bắt đầu {dmy(data.bar)}); nét đứt là đường giữa.
      {data.index && " Số đo chỉ có cho cổ phiếu, chưa đo cho chỉ số."} Không phải tín hiệu mua bán.</p>
  </> : null;
}
