"use client";
import Link from "next/link";
import { chartHref, type ChartPick, PICKED } from "../lib/chart-pick";

/** A ticker that opens its own chart in the tab Tra một mã. */
export function ChartLink({ symbol, interval = "1D" }: { symbol: string; interval?: ChartPick["interval"] }) {
  const tell = (e: { ctrlKey: boolean; metaKey: boolean; shiftKey: boolean }) => {
    if (!e.ctrlKey && !e.metaKey && !e.shiftKey) window.dispatchEvent(new CustomEvent<ChartPick>(PICKED, { detail: { symbol, interval } }));  // else it opens elsewhere
  };
  return <Link href={chartHref(symbol, interval)} prefetch={false} title={`Mở biểu đồ ${interval === "1W" ? "tuần" : interval === "1H" ? "1 giờ" : "ngày"} của ${symbol}`} onClick={tell}><strong>{symbol}</strong></Link>;
}
