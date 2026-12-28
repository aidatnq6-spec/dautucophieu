"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import { Short } from "./chart-notes";

/** The newest high a ticker has come 10% down from: known_on is the day it had; fell, the lowest close since, against that day's. rsi: the higher of the two months finished before the high. */
export type Top = { on: string; price: number; known_on: string; known_price: number; low: number; low_on: string; fell: number; ago: number; bar: string; close: number; away: number; rsi: number; group: `${keyof typeof GROUPS}` };
export type TopView = { symbol: string; kept: boolean; top: Top | null };

// Measured 28/12/2026 on today's VN100 since 2016 (spec 2026-12-28-nhip-giam-tu-dinh-design.md); fixed records, not worked out on the page. twenty, back: of 100 highs.
export const GROUPS = {
  under60: { name: "dưới 60", n: "1.069", half: "16%", twenty: 42, thirty: 24, back: 80 }, 60: { name: "60 đến 70", n: "501", half: "21%", twenty: 52, thirty: 34, back: 68 },
  70: { name: "70 đến 80", n: "333", half: "28%", twenty: 60, thirty: 46, back: 66 }, 80: { name: "từ 80", n: "276", half: "30%", twenty: 70, thirty: 50, back: 64 },
} as const;

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);

export function topText(t: Top): string {
  const more = t.fell < 0 ? `Từ giá ${num(t.known_price)} hôm đó đã giảm thêm sâu nhất ${formatRatio(String(-t.fell), 1)} (${num(t.low)}, ${dmy(t.low_on)})` : `Từ giá ${num(t.known_price)} hôm đó chưa giảm thêm`;
  return `Đỉnh gần nhất ${num(t.price)} (${dmy(t.on)}), RSI tháng quanh đỉnh ${t.rsi}. Giá đóng cửa đã thấp hơn đỉnh từ 10% kể từ ${dmy(t.known_on)}. ${more}.`;
}
export function topShort(t: Top): string {
  const g = GROUPS[t.group];
  return `trong ${g.n} đỉnh có RSI tháng ${g.name}, ${g.twenty}% số lần giá giảm thêm từ 20% trong 250 phiên sau lúc như vậy, một nửa giảm thêm từ ${g.half}`;
}

export function TopRecord() {
  return <>
    <table className="fv-table" aria-label="Độ sâu theo RSI tháng">
      <thead><tr><th>RSI tháng quanh đỉnh</th><th className="num">Số đỉnh</th><th className="num">Một nửa giảm thêm từ</th><th className="num">Giảm thêm từ 20%</th><th className="num">Giảm thêm từ 30%</th><th className="num">Có lúc vượt lại đỉnh</th></tr></thead>
      <tbody>{(["under60", "60", "70", "80"] as const).map((k) => { const g = GROUPS[k]; return <tr key={k}><td data-label="RSI tháng quanh đỉnh">{g.name}</td><td data-label="Số đỉnh" className="num">{g.n}</td>
        <td data-label="Một nửa giảm thêm từ" className="num">{g.half}</td><td data-label="Giảm thêm từ 20%" className="num">{g.twenty}%</td><td data-label="Giảm thêm từ 30%" className="num">{g.thirty}%</td><td data-label="Có lúc vượt lại đỉnh" className="num">{g.back}%</td></tr>; })}</tbody>
    </table>
    <p>Đo trên các mã VN100 hiện nay từ 2016, theo dõi 250 phiên kể từ phiên đầu tiên giá đóng cửa thấp hơn đỉnh từ 10%. Nhóm từ 80 có nhiều lần giảm sâu hơn nhóm 60 đến 70, rõ; tính riêng từ giữa 2021 thì cùng chiều nhưng chỉ ở sát ranh giới.
      Nhóm 70 đến 80 so với 60 đến 70 chưa khác biệt rõ. Các mã đã rời VN100 không có trong số đo nên độ sâu thật có thể lớn hơn.</p>
    <p>Số này nói về độ sâu có thể gặp, không nói giá sẽ kém VN-Index: sau 20 và 60 phiên, không nhóm nào khác ngày thường rõ. RSI tháng quanh đỉnh là số cao hơn trong hai tháng đã xong gần nhất trước đỉnh.
      Đỉnh hết được nêu khi giá đóng cửa vượt lại hoặc sau 250 phiên. Không phải tín hiệu mua bán.</p>
  </>;
}

export function useTop(symbol: string, stock: boolean) {
  const [got, setGot] = useState<{ symbol: string; data: TopView | null } | null>(null);
  useEffect(() => {
    if (!stock) return;
    let alive = true;
    api<TopView>(`trend/top/${encodeURIComponent(symbol)}`).then((data) => { if (alive) setGot({ symbol, data }); }, () => { if (alive) setGot({ symbol, data: null }); });
    return () => { alive = false; };
  }, [symbol, stock]);
  const mine = stock && got?.symbol === symbol ? got : null;
  return { data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** Nhịp giảm từ đỉnh (DHE cao cấp, Bài 05, 28/12/2026) beside a ticker's daily chart. How deep, never when; not a buy or sell signal. */
export function TopDepth({ top }: { top: ReturnType<typeof useTop> }) {
  const { data, failed } = top;
  return (
    <div className="tb-channels" role="group" aria-label="Nhịp giảm từ đỉnh">
      <span className="caption">Nhịp giảm từ đỉnh</span>
      {!data && !failed && <span className="caption fx-loading" role="status">Đang tính…</span>}
      {failed && <span className="caption">Chưa tính được nhịp giảm từ đỉnh.</span>}
      {data && !data.kept && <span className="caption">Kho giá dài hạn chưa có mã này.</span>}
      {data?.kept && !data.top && <span className="caption">Không có đỉnh nào để nêu: giá chưa rời đỉnh gần nhất 10%, đã vượt lại, đã quá 250 phiên, hoặc chưa đủ 15 tháng giá.</span>}
      {data?.top && <div><p>{topText(data.top)}</p><Short text={topShort(data.top)} /></div>}
    </div>
  );
}
export const topNotes = (data: TopView | null) => data?.top ? <TopRecord /> : null;

/** The same, in Kiểm tra trước khi mua: a depth to set beside the stop; nothing when there is no such high. */
export function TopBeforeBuy({ top }: { top?: Top | null }) {
  return top ? (
    <div role="group" aria-label="Nhịp giảm từ đỉnh">
      <strong>Nhịp giảm từ đỉnh</strong>
      <p>{topText(top)}</p>
      <Short text={topShort(top)} />
      <details><summary>Số đo của nhịp giảm từ đỉnh</summary><TopRecord /></details>
    </div>
  ) : null;
}
