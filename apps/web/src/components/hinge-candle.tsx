"use client";
import { ChartLine } from "./chart-line";
import { NOT_FOR_INDEX } from "./chart-notes";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import { OVERLAY } from "./channel-overlay";
import type { Overlay } from "./swing-marks";

type Hinge = { state: "inside" | "up" | "down"; from: string; high: number; low: number; range: number; weeks: number; out: string | null };
export type HingeView = { symbol: string; index: boolean; reason: string | null; bar: string | null; close: number | null; hinge: Hinge | null };

const KEY = "trend-hinge";
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);

/** The candle's range from its week to the last finished one, or to the week that left it. Never into the future. */
export function hingeOverlay(d: HingeView): Overlay | null {
  const h = d.hinge, to = h?.out ?? d.bar;
  return h && to && h.from < to ? { segments: [], markers: [], bands: [{ key: "hinge", color: OVERLAY.zone, from: h.from, to, low: h.low, high: h.high }] } : null;
}

export function hingeText(d: HingeView): string {
  const h = d.hinge;
  if (!h) return "Không có nến bản lề tuần nào đang giữ giá hoặc vừa bị phá.";
  const range = `vùng ${num(h.low)} đến ${num(h.high)} (rộng ${formatRatio(String(h.range), 1)}) của nến tuần ${dmy(h.from)}`;
  if (h.state === "inside") return `${d.symbol} đã ${h.weeks} tuần nằm trong ${range}. Giá đóng cửa tuần gần nhất: ${num(d.close!)}.`;
  return `${d.symbol} đóng cửa ${h.state === "up" ? "vượt lên trên" : "xuống dưới"} ${range} ở tuần ${dmy(h.out!)}, sau ${h.weeks} tuần nằm trong.`;
}

export function hingeSummary({ hinge: h }: HingeView): string {
  if (!h) return "không có";
  const range = `vùng ${num(h.low)} đến ${num(h.high)}`;
  return h.state === "inside" ? `trong ${range}, đã ${h.weeks} tuần` : `${h.state === "up" ? "vượt lên trên" : "xuống dưới"} ${range} ở tuần ${dmy(h.out!)}`;
}

// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-nen-ban-le-tuan-design.md); fixed records, not worked out on the page.
const RECORD: Record<Hinge["state"], string> = {
  inside: "Đã đo 187 lần giá ở trong vùng này đến tuần thứ 5: sau 60 phiên kém ngày thường khoảng 3,7 điểm % so với VN-Index, rõ cả trước và sau giữa 2021.",
  up: "Bài học coi vượt lên là điểm mua, số liệu lại ngược: sau 245 lần đóng cửa tuần vượt lên, 20 phiên sau kém ngày thường khoảng 1,8 điểm % so với VN-Index, rõ cả trước và sau giữa 2021. Sau 60 phiên kém khoảng 2,4 điểm % nhưng chỉ rõ ở 2 trong 5 cách đo. "
    + "Bài Elliott 18 nói mốc bằng một lần biên độ nến bản lề có xác suất rất cao, nhưng chỉ 55% số lần tới mốc đó trước khi thủng đáy mấy tuần ngay trước lúc vượt; riêng theo khoảng cách đã là 54%.",
  down: "Đã đo 212 lần đóng cửa tuần xuống dưới vùng này: không thấy khác ngày thường rõ ở 20 và 60 phiên. 48% số lần giá giảm thêm một lần biên độ nến bản lề trước khi vượt đỉnh mấy tuần ngay trước đó; theo khoảng cách là 53%.",
};
const SHORT: Record<Hinge["state"], string> = { inside: "còn trong vùng này đến tuần thứ 5 thì kém hơn thường sau 60 phiên", up: "vượt lên thì kém hơn thường sau 20 phiên, ngược với bài", down: "xuống dưới thì không khác thường rõ" };
const hingeShort = (d: HingeView) => (!d.hinge ? null : d.index ? NOT_FOR_INDEX : SHORT[d.hinge.state]);
export const hingeRecord = (d: HingeView) => (d.hinge && !d.index ? `${RECORD[d.hinge.state]} Đo trên các mã VN100 từ 2016; đã thử khoảng 20 cách đo nên một vài kết quả có thể do may rủi.` : null);

const readShown = () => { try { return typeof window === "undefined" || window.localStorage.getItem(KEY) !== "0"; } catch { return true; } };

export function useHingeView(symbol: string | null) {
  const [got, setGot] = useState<{ symbol: string; data?: HingeView; error?: string } | null>(null);
  useEffect(() => {
    if (!symbol) return;
    let alive = true;
    api<HingeView>(`trend/hinge/${encodeURIComponent(symbol)}`).then((data) => { if (alive) setGot({ symbol, data }); },
      (e) => { if (alive) setGot({ symbol, error: e instanceof ApiError ? e.failure.message : "Chưa đọc được nến tuần." }); });
    return () => { alive = false; };
  }, [symbol]);
  return got?.symbol === symbol ? got : null;
}

/** The hinge of the ticker on its weekly chart; the switch is remembered on this browser. */
export function useHinge(symbol: string, weekly: boolean) {
  const [shown, setShown] = useState(readShown);
  const got = useHingeView(weekly && shown ? symbol : null);
  const choose = (v: boolean) => { setShown(v); try { window.localStorage.setItem(KEY, v ? "1" : "0"); } catch { /* not kept */ } };
  return { on: shown, choose, data: got?.data ?? null, error: got?.error ?? null };
}

export const HINGE_RULE = "Nến bản lề là nến tuần có biên độ từ 1,5 lần trung bình 10 tuần trước, bao trọn ít nhất 3 tuần sau nó. Chỉ tính tuần đã xong. Không phải tín hiệu mua bán.";

/** Nến bản lề tuần (DHE Bài 07, 27/12/2026) beside the weekly chart. Not a buy or sell signal. */
export function HingeCandle({ hinge }: { hinge: ReturnType<typeof useHinge> }) {
  const { on, data, error } = hinge;
  if (!on) return null;
  return (
    <ChartLine name="Nến bản lề tuần" label="Nến bản lề" waiting={!data && !error} trouble={error ?? (data?.reason && `${data.reason}.`)} testId="hinge-state"
      summary={data && hingeSummary(data)} short={data && hingeShort(data)}>
      {data && <p>{hingeText(data)}</p>}
    </ChartLine>
  );
}

export function hingeNotes(data: HingeView | null) {
  const record = data && hingeRecord(data);
  return data && !data.reason ? <>{record && <p>{record}</p>}<p>{HINGE_RULE}</p></> : null;
}
