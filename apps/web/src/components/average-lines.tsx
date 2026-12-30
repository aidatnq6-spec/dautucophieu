"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { formatDecimal, formatRatio, longWhen } from "../lib/format";
import type { T } from "./bar-channels";
import type { Segment } from "./channel-overlay";
import { ChartLine } from "./chart-line";
import { HOURS_LIMIT, shortRecord } from "./chart-notes";
import type { Rule } from "./rule-checks";
import { type Overlay, measured } from "./swing-marks";

type Line = { n: number; points: { t: T; p: number }[]; now: number | null; away: number | null };
type State = "up" | "down" | "open";
export type Averages = { symbol: string; frame: "1H" | "1D" | "1W"; reason: string | null; bar: string | null; close: number | null; lines: Line[];
  state: State | null; since: string | null; cross: { kind: "up" | "down"; on: string } | null; record: Rule | null };

const KEY = "trend-average-lines";
const COLOUR: Record<number, string> = { 6: "var(--op2)", 10: "var(--op5)", 20: "var(--op2)", 50: "var(--op5)", 200: "var(--ink)" };
const STATE: Record<State, string> = { up: "Xác nhận tăng", down: "Xác nhận giảm", open: "Chưa xác nhận" };
const TONE: Record<State, string> = { up: "positive", down: "negative", open: "" };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const num = (v: number) => formatDecimal(String(v), 2);

/** One line for each average, to the last finished candle. The keys start with "ma-". */
export function averageOverlay(d: Averages): Overlay {
  const segments: Segment[] = d.lines.filter((l) => l.points.length > 1).map((l) => ({ key: `ma-${l.n}`, color: COLOUR[l.n], width: l.n === 200 ? 2 : 1, style: 0, points: l.points }));
  return { segments, markers: [] };
}

export function awayText(l: Line): string {
  if (l.now === null || l.away === null) return `MA${l.n}: chưa đủ ${l.n} nến`;
  const side = l.away === 0 ? "giá đúng ở đường này" : `giá ${l.away > 0 ? "cao" : "thấp"} hơn ${formatRatio(String(Math.abs(l.away)), 1)}`;
  return `MA${l.n} ${num(l.now)}: ${side}`;
}

const WHY: Record<State, string> = { up: "giá đóng cửa tuần trên MA6, MA6 trên MA10", down: "giá đóng cửa tuần dưới MA6, MA6 dưới MA10", open: "giá, MA6 và MA10 chưa xếp đúng thứ tự tăng hay giảm" };
export function crossText({ kind, on }: NonNullable<Averages["cross"]>): string {
  return `MA50 cắt ${kind === "up" ? "lên trên" : "xuống dưới"} MA200 ${longWhen(on)} và vẫn ở ${kind === "up" ? "trên" : "dưới"} đến nay.`;
}

const readShown = () => { try { return typeof window === "undefined" || window.localStorage.getItem(KEY) !== "0"; } catch { return true; } };

/** The averages of the ticker on its hourly, daily or weekly chart; newest: read again when it changes; the switch is remembered on this browser. */
export function useAverages(symbol: string, frame: "1H" | "1D" | "1W" | null, newest?: T) {
  const [shown, setShown] = useState(readShown);
  const key = frame && shown ? `${encodeURIComponent(symbol)}/${frame}` : null;
  const [got, setGot] = useState<{ key: string; data: Averages | null } | null>(null);
  useEffect(() => {
    if (!key) return;
    let alive = true;
    api<Averages>(`trend/averages/${key}`).then((data) => { if (alive) setGot({ key, data }); }, () => { if (alive) setGot({ key, data: null }); });
    return () => { alive = false; };
  }, [key, newest]);
  const choose = (v: boolean) => { setShown(v); try { window.localStorage.setItem(KEY, v ? "1" : "0"); } catch { /* not kept */ } };
  const mine = key !== null && got?.key === key ? got : null;
  return { on: shown, choose, data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** The averages by where the last close is against them. */
export function sides(lines: Line[]): [string, number[]][] {
  const at = (l: Line) => (l.now === null || l.away === null ? "chưa đủ nến cho" : l.away > 0 ? "giá trên" : l.away < 0 ? "giá dưới" : "giá đúng ở");
  return ["giá trên", "giá đúng ở", "giá dưới", "chưa đủ nến cho"].map((side): [string, number[]] => [side, lines.filter((l) => at(l) === side).map((l) => l.n)]).filter(([, ns]) => ns.length > 0);
}
const Key = ({ n }: { n: number }) => <span className="ma-key" style={{ background: COLOUR[n] }} aria-hidden="true" />;

/** Đường trung bình (DHE Bài 03, 27/12/2026): the lines, how far the price is from each, and the lesson's weekly state. Not a buy or sell signal. */
export function AverageLines({ averages }: { averages: ReturnType<typeof useAverages> }) {
  const { on, data, failed } = averages;
  if (!on) return null;
  return (
    <ChartLine name="Đường trung bình" label="Đường trung bình" waiting={!data && !failed} trouble={failed ? "Chưa tính được đường trung bình." : data?.reason && `${data.reason}.`} testId="ma-state"
      short={data?.state && data.state !== "open" ? shortRecord(data.record, "20") : null}
      summary={data?.bar && <>{data.state && <><strong className={TONE[data.state]}>{STATE[data.state]}</strong> · </>}
        {sides(data.lines).map(([side, ns], i) => <span key={side}>{i > 0 && " · "}{side} {ns.map((n, k) => <span key={n}>{k > 0 && ", "}<Key n={n} />MA{n}</span>)}</span>)}</>}>
      {data?.bar && <>
        {data.state && <p>{STATE[data.state]} từ tuần {dmy(data.since!)}: {WHY[data.state]}.</p>}
        <ul className="ma-lines">{data.lines.map((l) => <li key={l.n}><Key n={l.n} />{awayText(l)}</li>)}</ul>
        {data.cross && <p>{crossText(data.cross)}</p>}
      </>}
    </ChartLine>
  );
}

export function averageNotes(data: Averages | null) {
  const weekly = data?.frame === "1W";
  const record = data?.state && data.state !== "open" && data.record ? measured(data.record, "20", `có MA tuần ${STATE[data.state].toLowerCase()}`) : null;
  return data?.bar && !data.reason ? <>
    {record && <p>{record}</p>}
    <p>{weekly ? `Trung bình giá đóng cửa 6 và 10 tuần, tính đến tuần đã xong gần nhất (bắt đầu ${dmy(data.bar)}); tuần đang chạy chưa tính.`
          : data.frame === "1H" ? `Trung bình giá đóng cửa 20, 50 và 200 nến giờ, tính đến nến ${longWhen(data.bar)}; giờ đang chạy chưa tính. ${HOURS_LIMIT}`
            : `Trung bình giá đóng cửa 20, 50 và 200 phiên, tính đến phiên ${dmy(data.bar)}.`} Đường trung bình đi sau giá, không phải tín hiệu mua bán.</p>
  </> : null;
}
