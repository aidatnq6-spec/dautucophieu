"use client";
import { useEffect, useState } from "react";
import { BellPlus } from "lucide-react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";
import { type Marker, OVERLAY, type Segment } from "./channel-overlay";
import { ChartLine } from "./chart-line";
import { shortRecord } from "./chart-notes";
import type { Rule } from "./rule-checks";
import { type Dip, DipNotes, dipMeasured, dipText } from "./dip-depth";
import { type Falling, FallingNotes, confirmText, fallingFast, fallingMeasured, fallingSummary, fallingText } from "./falling-now";
import { type WayBack, WayBackNotes, WayBackText, backSummary } from "./way-back";
import { type Wave, WaveNotes, WaveText, waveShort, waveSummary } from "./first-wave";

type State = "up" | "down" | "mixed";
type Level = { price: string; state: State | null };
export type Swings = { symbol: string; turn: number; reason: string | null; bar: string | null; state: State | null; since: string | null; below: Level | null; above: Level | null;
  pivots: { kind: "high" | "low"; t: string; price: string; known: string }[]; record: Rule | null; wave?: Wave | null; dip?: Dip | null; falling?: Falling | null; back?: WayBack | null };
/** A shaded price range between two candles. */
export type Band = { key: string; color: string; from: string; to: string; low: number; high: number };
export type Overlay = { segments: Segment[]; markers: Marker[]; bands?: Band[] };

const WORD: Record<State, string> = { up: "tăng", down: "giảm", mixed: "lẫn lộn" };
const WHY: Record<State, string> = { up: "đỉnh sau và đáy sau đều cao hơn", down: "đỉnh sau và đáy sau đều thấp hơn", mixed: "đỉnh và đáy không cùng hướng" };
const TONE: Record<State, string> = { up: "positive", down: "negative", mixed: "" };
const KEY = "trend-swing-marks";
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const signed = (v: number) => (v > 0 ? `+${formatRatio(String(v), 1)}` : formatRatio(String(v), 1));

/** An arrow at each turn; the last high and the last low as level lines to the last finished candle, never into the future. */
export function swingOverlay(d: Swings): Overlay {
  const segments: Segment[] = [];
  for (const kind of ["high", "low"] as const) {
    const p = d.pivots.filter((x) => x.kind === kind).at(-1);
    if (p && d.bar && p.t < d.bar) segments.push({ key: `swing-${kind}`, color: OVERLAY.zone, width: 1, style: 2, points: [{ t: p.t, p: Number(p.price) }, { t: d.bar, p: Number(p.price) }] });
  }
  return { segments, markers: d.pivots.map((p) => ({ time: p.t, position: p.kind === "high" ? "aboveBar" : "belowBar", shape: p.kind === "high" ? "arrowDown" : "arrowUp",
    color: OVERLAY.zone, text: p.kind === "high" ? "đỉnh" : "đáy" })) };
}

export function mergeOverlays(a: Overlay | null, b: Overlay | null): Overlay | null {
  if (!a || !b) return a ?? b;
  return { bands: [...(a.bands ?? []), ...(b.bands ?? [])], segments: [...a.segments, ...b.segments], markers: [...a.markers, ...b.markers].sort((x, y) => (x.time < y.time ? -1 : x.time > y.time ? 1 : 0)) };
}

export const levelText = (side: "above" | "below", level: Level) =>
  `Đóng cửa ${side === "above" ? "trên" : "dưới"} ${formatDecimal(level.price, 2)}: chuyển sang ${level.state ? WORD[level.state] : "chưa rõ"}`;

export function levelsSummary(above: Level | null, below: Level | null): string {
  const told = [above && `trên ${formatDecimal(above.price, 2)}`, below && `dưới ${formatDecimal(below.price, 2)}`].filter(Boolean);
  return told.length > 0 ? `${told.join(" hoặc ")} thì đổi` : "chưa có giá nào làm đổi ở phiên tới";
}

export const recordText = (d: Swings) => (d.record && d.state ? measured(d.record, "60", `có xu hướng ${WORD[d.state]}`) : null);

/** What the monthly check found after a rule, in one sentence: "Đã đo: 60 phiên sau khi cổ phiếu <moment>…". */
export function measured(rule: Rule, h: "20" | "60", moment: string): string | null {
  const o = rule.h[h];
  if (!o || o.median === null || o.usual === null) return null;
  const stocks = rule.scope === "stocks";
  const end = { yes: "Khác biệt rõ, đúng như bài nói", opposite: "Khác biệt rõ nhưng ngược với bài", none: "Không thấy khác biệt rõ", few: "Chưa đủ lần để kết luận", mixed: "Kết quả lẫn lộn" }[o.verdict];
  return `Đã đo: ${h} phiên sau khi ${stocks ? "cổ phiếu" : "VN-Index"} ${moment}, mức đứng giữa${stocks ? " so với VN-Index" : ""} là ${signed(o.median)}, bình thường ${signed(o.usual)}. ${end}.`;
}

const readShown = () => { try { return typeof window === "undefined" || window.localStorage.getItem(KEY) !== "0"; } catch { return true; } };

/** The turns of the ticker on the daily chart; the switch is remembered on this browser. */
export function useSwings(symbol: string, available: boolean) {
  const [shown, setShown] = useState(readShown);
  const [got, setGot] = useState<{ symbol: string; data: Swings | null } | null>(null);
  const on = available && shown;
  useEffect(() => {
    if (!on) return;
    let alive = true;
    api<Swings>(`trend/swings/${encodeURIComponent(symbol)}`).then((data) => { if (alive) setGot({ symbol, data }); }, () => { if (alive) setGot({ symbol, data: null }); });
    return () => { alive = false; };
  }, [symbol, on]);
  const choose = (v: boolean) => { setShown(v); try { window.localStorage.setItem(KEY, v ? "1" : "0"); } catch { /* not kept */ } };
  const mine = on && got?.symbol === symbol ? got : null;
  return { on, choose, data: mine?.data ?? null, failed: mine !== null && mine.data === null };
}

/** Sets a price alert from the chart and keeps what came of it, told under `key` until the ticker or the session changes. */
export function useLevelAlert(key: string, onAlert: () => void) {
  const [note, setNote] = useState<{ key: string; text: string; bad: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  async function set(symbol: string, side: "above" | "below", price: string) {
    setBusy(true);
    try {
      const { version } = await api<{ version: number }>("trend/alerts");
      await api("trend/alerts", { method: "PUT", body: { action: "add", symbol, op: side, price, expected_version: version, request_id: requestId() } });
      setNote({ key, text: `Đã đặt cảnh báo ${symbol} ${side === "above" ? "≥" : "≤"} ${formatDecimal(price, 2)}.`, bad: false });
      onAlert();
    } catch (e) {
      setNote({ key, text: e instanceof ApiError ? e.failure.message : "Lỗi lưu cảnh báo.", bad: true });
    }
    setBusy(false);
  }
  return { note: note?.key === key ? note : null, busy, set };
}

export function AlertButton({ alert, symbol, side, price }: { alert: ReturnType<typeof useLevelAlert>; symbol: string; side: "above" | "below"; price: string }) {
  return <button type="button" className="btn" disabled={alert.busy} aria-label={`Đặt cảnh báo ${symbol} ${side === "above" ? "trên" : "dưới"} ${formatDecimal(price, 2)}`}
    onClick={() => void alert.set(symbol, side, price)}><BellPlus size={15} aria-hidden="true" />Đặt cảnh báo</button>;
}

export function AlertNote({ alert }: { alert: ReturnType<typeof useLevelAlert> }) {
  return alert.note && <p className={alert.note.bad ? "errors" : "notice"} role={alert.note.bad ? "alert" : "status"}>{alert.note.text}</p>;
}

/** Đỉnh, đáy tự động (DHE Bài 02, 27/12/2026): the state, the closes that would change it, and an alert at them. Not a buy or sell signal. */
export function SwingMarks({ swings, onAlert }: { swings: ReturnType<typeof useSwings>; onAlert: () => void }) {
  const { on, data, failed } = swings, state = data?.state;
  const alert = useLevelAlert(`${data?.symbol}-${data?.bar}`, onAlert);
  const levels = data ? (["above", "below"] as const).flatMap((side) => (data[side] ? [[side, data[side]!] as const] : [])) : [];
  if (!on) return null;
  return (
    <ChartLine name="Đỉnh, đáy" label="Đỉnh, đáy" waiting={!data && !failed} testId="sw-state"
      trouble={failed ? "Chưa tính được đỉnh, đáy." : data && !state && (data.reason ? `${data.reason}.` : "Chưa đủ hai đỉnh và hai đáy để gọi tên xu hướng.")}
      summary={data && state && <>Xu hướng <strong className={TONE[state]}>{WORD[state]}</strong> · {levelsSummary(data.above, data.below)}{data.falling && ` · ${fallingSummary(data.falling)}`}{data.back && ` · ${backSummary(data.back)}`}{data.wave && ` · ${waveSummary(data.wave)}`}</>}
      short={data && ([shortRecord(data.record, "60"), data.wave && waveShort(data.wave)].filter(Boolean).join("; ") || null)}>
      {data && state && <>
        <p>Xu hướng {WORD[state]} từ {dmy(data.since!)}: {WHY[state]}.</p>
        {levels.map(([side, level]) => <p key={side}>{levelText(side, level)}{" "}
          <AlertButton alert={alert} symbol={data.symbol} side={side} price={level.price} /></p>)}
        {levels.length === 0 && <p>Phiên tới chưa có mức giá nào làm đổi trạng thái.</p>}
        {data.wave && <WaveText wave={data.wave}>{data.wave.state === "waiting" && Number(data.above?.price) !== data.wave.top.price
          && <>{" "}<AlertButton alert={alert} symbol={data.symbol} side="above" price={data.wave.top.price.toFixed(2)} /></>}</WaveText>}
        {data.falling && <><p>{fallingText(data.falling)} {fallingMeasured(data.falling, data.falling.record && measured(data.falling.record, "60", "đang lùi lâu bằng hoặc hơn nhịp tăng trước"))}</p>
          {fallingFast(data.falling) && <p>{fallingFast(data.falling)}</p>}
          <p>{confirmText(data.falling)}{Number(data.above?.price) !== Number(data.falling.confirm) && <>{" "}<AlertButton alert={alert} symbol={data.symbol} side="above" price={data.falling.confirm} /></>}</p></>}
        {data.dip && <p>{dipText(data.dip)} {dipMeasured(data.dip)}</p>}
        {data.back && <WayBackText back={data.back} />}
        <AlertNote alert={alert} />
      </>}
    </ChartLine>
  );
}

export function swingNotes(data: Swings | null) {
  const record = data && recordText(data);
  return data?.state ? <>
    {record && <p>{record}</p>}
    <p>Đỉnh, đáy là chỗ giá đóng cửa đảo chiều từ {formatRatio(String(data.turn), 0)}, tính đến phiên {dmy(data.bar!)}; chỉ biết sau khi giá đã đảo chiều. Mức giá có thể đổi sau mỗi
          phiên. Cảnh báo báo ngay khi giá chạm trong phiên, còn trạng thái chỉ đổi theo giá đóng cửa. Dùng để đặt điều kiện cho luận điểm, không phải tín hiệu mua bán.</p>
    {data.wave && <WaveNotes />}
    {data.dip && <DipNotes />}
    {data.falling && <FallingNotes />}
    {data.back && <WayBackNotes />}
  </> : null;
}
