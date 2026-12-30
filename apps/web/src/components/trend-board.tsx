"use client";
import { type RefObject, useEffect, useMemo, useRef, useState } from "react";
import type { IChartApi, IPriceLine, ISeriesApi, ISeriesMarkersPluginApi, SeriesType, Time } from "lightweight-charts";
import { ApiError, api } from "../lib/api";
import { type ChartPick, PICKED, pickFrom } from "../lib/chart-pick";
import { formatDecimal, formatRatio, formatVnd } from "../lib/format";
import { channelMarkers, channelSegments } from "./channel-overlay";
import { AverageLines, averageNotes, averageOverlay, useAverages } from "./average-lines";
import { ChartNotes, type Note } from "./chart-notes";
import { ChartSwitches } from "./chart-line";
import { pairNotes, pairsOverlay, DivergenceLine, usePairs } from "./price-divergence";
import { MacdStateLine, macdNotes, useMacdState } from "./macd-state";
import { RsiZones, rsiNotes, useRsi } from "./rsi-zones";
import { type Overlay, SwingMarks, mergeOverlays, swingNotes, swingOverlay, useSwings } from "./swing-marks";
import { alpha, resolveColor, useTheme } from "../lib/theme";
import { type Add, type At, type Drawing, DrawingList, DrawingToolbar, type Interval, type Tool, dragResult, isCount, useChartDrawings } from "./chart-drawings";
import { DonchianChannel, donchianNotes, donchianOverlay, useDonchian } from "./donchian-channel";
import { HingeCandle, hingeNotes, hingeOverlay, useHinge } from "./hinge-candle";
import { KEY_RECORD, KeyLevel, keyMeasured } from "./key-level";
import { PriceAlerts } from "./price-alerts";
import { TopDepth, topNotes, useTop } from "./top-depth";
import { BounceLine, bounceNotes } from "./bounce-line";
import { GapLine, gapNotes } from "./gap-line";
import { NeckLine, neckNotes } from "./neck-line";
import { HourPhaseLine, PhaseLine, hourPhaseNotes, phaseNotes, useHourPhase } from "./phase-line";
import { PullbackLine, pullbackNotes, usePullback } from "./pullback-line";
import { type Channels, type Frame, LOOKBACK, fmtT } from "./bar-channels";
import { structuresOf } from "../lib/correction-count";
import { CORRECTION, CorrectWave, CorrectionCount, correctionNotes, useAside, useInnerCount } from "./correction-count";
import { WaveCount, countNotes, useWaveCount } from "./wave-count";
import { HeldFilter, type HeldMode, inHeld } from "./held-filter";

type Row = { symbol: string; kind: "index" | "macro" | "stock"; price: string | null; ref: string | null; change: string | null; change_pct: string | null;
  ceiling?: string | null; floor?: string | null; high?: string | null; low?: string | null; volume?: number | null; time: string | null;
  label?: string; basis?: "close" | "24h"; unit?: string; reason?: string | null };
type Board = { as_of: string; stocks_as_of?: string; session_open: boolean; rows: Row[]; missing: string[]; errors: string[]; held?: string[] | null };
type Bar = { t: string | number; o?: string; h?: string; l?: string; c: string; v?: number };
type Chart = { symbol: string; interval: Interval; bars: Bar[]; macd: { t: string | number; macd: number; signal: number; hist: number }[];
  rsi: { t: string | number; v: number; ma?: number; base?: number }[]; fetched_at: string | null; stale: boolean; reason: string | null; unit?: string; dropped?: string[];
  style?: "line"; as_of?: string | null };
const GROUPS: [Row["kind"], string][] = [["index", "Chỉ số"], ["macro", "Vĩ mô"], ["stock", "Cổ phiếu"]];
const day = (iso: string) => iso.slice(0, 10).split("-").reverse().slice(0, 2).join("/");

/** The bar a day falls in: the week's Monday for weekly bars, the month's first day for monthly ones, as the server groups them. */
export function periodStart(day: string, interval: Interval): string {
  if (interval === "1M") return `${day.slice(0, 7)}-01`;
  if (interval !== "1W") return day;
  const d = new Date(`${day}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7));
  return d.toISOString().slice(0, 10);
}

const MONO_KEY = "trend-mono-candles";
export type CandleLook = { up: string; down: string; upEdge: string; downEdge: string; upWick: string; downWick: string; volUp: string; volDown: string; histUp: string; histDown: string };
/** Nến trắng đen (DHE Bài 01, 27/12/2026): white rising and black falling bodies, one colour for volume and the MACD bars, so no red or green.
 * Every body has an edge in the ink colour: white shows on the light page and black on the dark one. */
export function candleLook(mono: boolean, c: { up: string; down: string; ink: string }): CandleLook {
  return mono ? { up: "#ffffff", down: "#000000", upEdge: c.ink, downEdge: c.ink, upWick: c.ink, downWick: c.ink, volUp: c.ink, volDown: c.ink, histUp: c.ink, histDown: c.ink }
    : { up: c.up, down: c.down, upEdge: c.up, downEdge: c.down, upWick: c.up, downWick: c.down, volUp: c.up, volDown: c.down, histUp: c.up, histDown: c.down };
}
/** A MACD bar is strong while it grows away from zero (or has just changed side) and pale while it shrinks (DHE Bài 04, 27/12/2026). */
export const histAlpha = (now: number, before: number | undefined) => (before === undefined || now >= 0 !== before >= 0 || Math.abs(now) > Math.abs(before) ? 0.8 : 0.3);
/** The levels on the RSI pane: 70 and 30 always; with a trend also the lesson's pair for it, labelled (80 and 40 in a rise, 60 and 20 in a fall). */
export const rsiLevels = (trend: "up" | "down" | null): { level: number; main: boolean }[] =>
  [...(trend === null ? [] : trend === "up" ? [80, 40] : [60, 20]).map((level) => ({ level, main: true })), ...[70, 30].map((level) => ({ level, main: trend === null }))];
/** The RSI pane always spans the whole scale: fitted to the data in view, a level far from it fell out of sight (owner, 28/12/2026). */
export const rsiScale = () => ({ priceRange: { minValue: 0, maxValue: 100 } });
const readMono = () => { try { return typeof window !== "undefined" && window.localStorage.getItem(MONO_KEY) === "1"; } catch { return false; } };

/** Which candle the row's latest price belongs to, keyed like the chart's bars: a date for daily bars (the trading date for stocks,
 * Hà Nội date for indices, UTC date for Coinbase's daily candles) and the week's or month's start for longer ones, Hà Nội
 * wall-clock seconds at the hour's start for hourly bars. Rows read from a daily close have no live price. */
function liveKey(row: Row, board: Board, interval: Interval): string | number | null {
  if (row.price === null || (row.kind === "macro" && row.basis !== "24h")) return null;
  const at = Date.parse(row.kind === "stock" ? board.stocks_as_of ?? board.as_of : row.time ?? board.as_of);
  if (Number.isNaN(at)) return null;
  const wall = Math.floor(at / 1000) + 7 * HOUR;
  if (interval === "1H") return wall - (wall % HOUR);
  const day = row.kind === "stock" ? row.time : new Date((row.kind === "macro" ? Math.floor(at / 1000) : wall) * 1000).toISOString().slice(0, 10);
  return day === null ? null : periodStart(day, interval);
}

/** What the hourly source lacks, told under its chart (29/12/2026). */
export function hoursNote(bars: { t: string | number }[], dropped: string[]): string {
  const dmy = (d: string) => d.split("-").reverse().join("/"), first = bars[0] && dmy(new Date(Number(bars[0].t) * 1000).toISOString().slice(0, 10));
  return `${first ? ` Nguồn chỉ giữ khoảng 6 tháng nến giờ, ở đây từ ${first}; nến cuối ngày có thể thiếu lệnh khớp đóng cửa nên khác giá đóng cửa.` : ""}${dropped.length > 0
    ? ` Bỏ ${dropped.length} phiên có nến giờ không khớp nến ngày: ${dropped.slice(-5).map(dmy).join(", ")}${dropped.length > 5 ? " và các phiên trước" : ""}.` : ""}`;
}
const FRAMES: [Interval, string, string][] = [["1H", "1 giờ", "giờ"], ["1D", "Ngày", "ngày"], ["1W", "Tuần", "tuần"], ["1M", "Tháng", "tháng"]];
const SHOWN: Record<Interval, number> = { "1H": 120, "1D": 180, "1W": 104, "1M": 120 };

// Every 20 s at any hour: Bitcoin and gold trade around the clock; the server keeps stocks for 5 min outside the session.
const POLL = 20_000;
const RELOAD_GAP = 120_000;
const HOUR = 3600;
/** The chart library draws on canvas and takes only real colours, read from the current theme whenever a chart is built. */
const palette = () => {
  const v = (name: string) => resolveColor(`var(--${name})`);
  return { up: v("good"), down: v("bad"), ink: v("ink"), line: v("line"), muted: v("muted"), macd: v("brand"), signal: v("signal"), rsi: v("rsi"), draw: v("draw"), bg: v("paper"), grid: v("chart-grid") };
};

/** Exchange colours: ceiling purple, floor cyan, reference yellow, then up green and down red. */
function tone(r: Row): string {
  if (r.price === null || r.ref === null) return "";
  const p = Number(r.price);
  if (r.ceiling != null && p >= Number(r.ceiling)) return "tb-ceil";
  if (r.floor != null && p <= Number(r.floor)) return "tb-floor";
  return p > Number(r.ref) ? "tb-up" : p < Number(r.ref) ? "tb-down" : "tb-ref";
}
const signed = (v: string) => (v.startsWith("-") || Number(v) === 0 ? formatDecimal(v, 2) : `+${formatDecimal(v, 2)}`);
const pct = (v: string) => (v.startsWith("-") || Number(v) === 0 ? formatRatio(v, 2) : `+${formatRatio(v, 2)}`);

/** Lọc theo mã đang nắm narrows the Cổ phiếu rows only; indices and Vĩ mô always show, and the ticker on the chart stays listed. */
function PriceList({ board, selected, onSelect, mode }: { board: Board; selected: string; onSelect: (s: string) => void; mode: HeldMode }) {
  return (
    <table className="tb-list" aria-label="Bảng giá">
      <thead><tr><th>Mã</th><th className="num">Giá</th><th className="num">+/−</th><th className="num">%</th></tr></thead>
      {GROUPS.map(([kind, title]) => {
        const rows = board.rows.filter((r) => r.kind === kind && (kind !== "stock" || r.symbol === selected || inHeld(r.symbol, board.held, mode)));
        return rows.length > 0 && <tbody key={kind}>
          <tr className="tb-group"><th colSpan={4} scope="colgroup">{title}</th></tr>
          {rows.map((r) => {
            const t = tone(r);
            const when = r.kind === "macro" && r.time ? (r.basis === "24h" ? "so với 24 giờ trước" : `đóng cửa ${day(r.time)}`) : null;
            return (
              <tr key={r.symbol} className={r.symbol === selected ? "tb-selected" : undefined} aria-selected={r.symbol === selected}
                tabIndex={0} onClick={() => onSelect(r.symbol)} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onSelect(r.symbol); } }}>
                <th scope="row" className={t}>{r.label ?? r.symbol}{when && <span className="tb-when">{when}</span>}</th>
                <td className={`num ${t}`}>{r.price === null
                  ? <span title={r.reason ?? "Chưa khớp lệnh trong phiên"}>—</span> : formatDecimal(r.price, 2)}</td>
                <td className={`num ${t}`}>{r.change === null ? "—" : signed(r.change)}</td>
                <td className={`num ${t}`}>{r.change_pct === null ? "—" : pct(r.change_pct)}</td>
              </tr>
            );
          })}
        </tbody>;
      })}
    </table>
  );
}

type ChartRefs = { box: RefObject<HTMLDivElement | null>; price: RefObject<ISeriesApi<SeriesType> | null>; last: RefObject<Bar | null>;
  latest: RefObject<{ t: string | number | null; p: number | null }> };

/** The open candle follows the board's price; a new candle waits for the source, so no open, high or low is made up.
 * Called when the price changes and again once the (asynchronously built) chart exists. */
function applyLive({ box, price, last, latest }: ChartRefs, style: Chart["style"]) {
  const series = price.current;
  const bar = last.current;
  const { t: at, p } = latest.current;
  if (!series || !bar || at === null || p === null || at !== bar.t) return;
  const time = bar.t as Time;
  if (style === "line") {
    series.update({ time, value: p });
  } else {
    const high = Math.max(Number(bar.h), p);
    const low = Math.min(Number(bar.l), p);
    series.update({ time, open: Number(bar.o), high, low, close: p });
    last.current = { ...bar, h: String(high), l: String(low), c: String(p) };
  }
  if (box.current) box.current.dataset.liveClose = String(p);
}

type ChartProps = { data: Chart; liveT: string | number | null; livePrice: number | null; drawings: Drawing[]; tool: Tool;
  onDrawn: (add: Add) => void; onPoint: (at: At) => void; overlay: Overlay | null; mono: boolean; trend: "up" | "down" | null };

function CandleChart({ data, liveT, livePrice, drawings, tool, onDrawn, onPoint, overlay, mono, trend }: ChartProps) {
  const box = useRef<HTMLDivElement>(null);
  const theme = useTheme();
  const chartRef = useRef<IChartApi | null>(null);
  const LineRef = useRef<typeof import("lightweight-charts").LineSeries | null>(null);
  const BaselineRef = useRef<typeof import("lightweight-charts").BaselineSeries | null>(null);
  const MarkersRef = useRef<typeof import("lightweight-charts").createSeriesMarkers | null>(null);
  const [built, setBuilt] = useState(0);
  const toolRef = useRef(tool);
  const drawnRef = useRef(onDrawn);
  const pointRef = useRef(onPoint);
  useEffect(() => { toolRef.current = tool; drawnRef.current = onDrawn; pointRef.current = onPoint; });
  const price = useRef<ISeriesApi<SeriesType> | null>(null);
  const rsiRef = useRef<ISeriesApi<"Line"> | null>(null);
  const last = useRef<Bar | null>(null);
  const latest = useRef<{ t: string | number | null; p: number | null }>({ t: null, p: null });
  useEffect(() => {
    const node = box.current;
    let chart: IChartApi | null = null;
    let cancelled = false;
    let unlisten = () => {};
    void import("lightweight-charts").then(({ createChart, BaselineSeries, CandlestickSeries, HistogramSeries, LineSeries, createSeriesMarkers }) => {
      if (cancelled || !box.current) return;
      const C = palette();
      const look = candleLook(mono, C);
      chart = createChart(box.current, {
        autoSize: true, layout: { background: { color: C.bg }, textColor: C.ink, panes: { separatorColor: C.line } },
        grid: { vertLines: { color: C.grid }, horzLines: { color: C.grid } }, localization: { locale: "vi-VN" },
        timeScale: { timeVisible: data.interval === "1H", secondsVisible: false, borderColor: C.line }, rightPriceScale: { borderColor: C.line },
      });
      const t = (v: string | number) => v as Time;
      if (data.style === "line") {  // closes only (Vĩ mô feeds): a line, no candles or volume
        const line = chart.addSeries(LineSeries, { color: C.macd, lineWidth: 2 });
        line.setData(data.bars.map((b) => ({ time: t(b.t), value: Number(b.c) })));
        price.current = line;
      } else {
        const candles = chart.addSeries(CandlestickSeries, { upColor: look.up, downColor: look.down, borderVisible: mono, borderUpColor: look.upEdge, borderDownColor: look.downEdge,
          wickUpColor: look.upWick, wickDownColor: look.downWick });
        candles.setData(data.bars.map((b) => ({ time: t(b.t), open: Number(b.o), high: Number(b.h), low: Number(b.l), close: Number(b.c) })));
        price.current = candles;
        const volume = chart.addSeries(HistogramSeries, { priceFormat: { type: "volume" }, priceScaleId: "vol", lastValueVisible: false, priceLineVisible: false });
        chart.priceScale("vol").applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });
        volume.setData(data.bars.map((b) => ({ time: t(b.t), value: b.v ?? 0, color: alpha(Number(b.c) >= Number(b.o) ? look.volUp : look.volDown, 0.35) })));
      }
      const hist = chart.addSeries(HistogramSeries, { lastValueVisible: false, priceLineVisible: false }, 1);
      hist.setData(data.macd.map((m, i) => ({ time: t(m.t), value: m.hist, color: alpha(m.hist >= 0 ? look.histUp : look.histDown, histAlpha(m.hist, data.macd[i - 1]?.hist)) })));
      chart.addSeries(LineSeries, { color: C.macd, lineWidth: 1, priceLineVisible: false }, 1).setData(data.macd.map((m) => ({ time: t(m.t), value: m.macd })));
      chart.addSeries(LineSeries, { color: C.signal, lineWidth: 1, priceLineVisible: false }, 1).setData(data.macd.map((m) => ({ time: t(m.t), value: m.signal })));
      const rsi = chart.addSeries(LineSeries, { color: C.rsi, lineWidth: 1, priceLineVisible: false, autoscaleInfoProvider: rsiScale }, 2);
      rsi.priceScale().applyOptions({ scaleMargins: { top: 0.02, bottom: 0.02 } });
      rsi.setData(data.rsi.map((r) => ({ time: t(r.t), value: r.v })));
      rsiRef.current = rsi;
      // RSI's own MA9 and, bold, its EMA45, the lesson's base line (Elliott, Bài 22)
      const averages = ([["ma", C.signal, 1], ["base", C.ink, 2]] as const).filter(([k]) => data.rsi.some((r) => r[k] !== undefined));
      for (const [k, color, lineWidth] of averages) chart.addSeries(LineSeries, { color, lineWidth, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false, autoscaleInfoProvider: rsiScale }, 2)
        .setData(data.rsi.flatMap((r) => (r[k] === undefined ? [] : [{ time: t(r.t), value: r[k] }])));
      box.current.dataset.rsiAverages = String(averages.length);
      // Shares, not pixels: the chart is still unsized here (autoSize), so pixel heights came out as a sliver for MACD.
      // 320/110/90 of the 520 px box, kept in proportion on the 420 px phone layout.
      chart.panes().forEach((pane, i) => pane.setStretchFactor([320, 110, 90][i] ?? 1));
      last.current = data.bars.at(-1) ?? null;
      applyLive({ box, price, last, latest }, data.style);
      const shown = SHOWN[data.interval];
      chart.timeScale().setVisibleLogicalRange({ from: Math.max(0, data.bars.length - shown), to: data.bars.length + 3 });
      // Drawing: press on the price pane, drag, let go. A dashed draft follows the pointer; the points snap to the nearest candle.
      // Read from the page's own pointer events, with the chart's scrolling off while a tool is held (see the effect below).
      const el = box.current;
      const c = chart;
      const pointAt = (e: PointerEvent): At | null => {
        const at = el.getBoundingClientRect();
        const x = e.clientX - at.left, y = e.clientY - at.top;
        const nearest = Math.round(c.timeScale().coordinateToLogical(x) ?? -1);
        // a count's press beside the newest candle is that candle, where a drawing takes candles only
        const bar = data.bars[isCount(toolRef.current) ? Math.min(Math.max(nearest, 0), data.bars.length - 1) : nearest];
        const p = price.current?.coordinateToPrice(y);
        return bar && p != null && x <= c.timeScale().width() && y >= 0 && y <= (c.panes()[0]?.getHeight() ?? 0) ? { t: bar.t, p } : null;
      };
      let from: At | null = null, to: At | null = null;
      let draft: ISeriesApi<"Line"> | null = null, draftLevel: IPriceLine | null = null;
      const show = (at: At) => {
        to = at;
        if (toolRef.current === "hline") {
          draftLevel ??= price.current?.createPriceLine({ price: at.p, color: C.draw, lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: "" }) ?? null;
          draftLevel?.applyOptions({ price: at.p });
        } else if (from && toolRef.current === "trend") {
          draft ??= c.addSeries(LineSeries, { color: C.draw, lineWidth: 2, lineStyle: 2, lastValueVisible: false, priceLineVisible: false,
            crosshairMarkerVisible: false, autoscaleInfoProvider: () => null });
          const ends = from.t === at.t ? [at] : [from, at].sort((a, b) => (a.t < b.t ? -1 : 1));
          draft.setData(ends.map((pt) => ({ time: pt.t as Time, value: pt.p })));
        }
      };
      const stop = () => {
        from = to = null;
        if (draft) { c.removeSeries(draft); draft = null; }
        if (draftLevel) { price.current?.removePriceLine(draftLevel); draftLevel = null; }
      };
      const onDown = (e: PointerEvent) => {
        const at = toolRef.current === "pointer" || e.button !== 0 ? null : pointAt(e);
        if (!at) return;
        e.preventDefault();
        el.setPointerCapture?.(e.pointerId);
        from = at;
        show(at);
      };
      const onMove = (e: PointerEvent) => { const at = from && pointAt(e); if (at) show(at); };
      const onUp = (e: PointerEvent) => {
        if (!from) return;
        const start = from, end = pointAt(e) ?? to ?? from;
        stop();
        if (isCount(toolRef.current)) { pointRef.current(end); return; }
        const add = dragResult(toolRef.current, start, end);
        if (add) drawnRef.current(add);
      };
      const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") stop(); };
      el.addEventListener("pointerdown", onDown);
      el.addEventListener("pointermove", onMove);
      el.addEventListener("pointerup", onUp);
      el.addEventListener("pointercancel", stop);
      window.addEventListener("keydown", onKey);
      unlisten = () => {
        el.removeEventListener("pointerdown", onDown); el.removeEventListener("pointermove", onMove); el.removeEventListener("pointerup", onUp);
        el.removeEventListener("pointercancel", stop); window.removeEventListener("keydown", onKey);
      };
      chartRef.current = chart;
      // The frame whose chart takes drawing presses: the chart is rebuilt after an async import, so the caption changes first.
      el.dataset.ready = data.interval;
      el.dataset.look = mono ? "mono" : "colour";
      LineRef.current = LineSeries;
      BaselineRef.current = BaselineSeries;
      MarkersRef.current = createSeriesMarkers;
      setBuilt((n) => n + 1);
    });
    return () => { cancelled = true; unlisten(); if (node) delete node.dataset.ready; price.current = null; last.current = null; chartRef.current = null; chart?.remove(); };
  }, [data, theme, mono]);
  useEffect(() => {
    const chart = chartRef.current, series = price.current, Line = LineRef.current;
    if (!chart || !series || !Line) return;
    const C = palette();
    const lines: IPriceLine[] = [];
    const trends: ISeriesApi<"Line">[] = [];
    for (const d of drawings) {
      if (d.kind === "hline" && d.price) {
        lines.push(series.createPriceLine({ price: Number(d.price), color: C.draw, lineWidth: 1, lineStyle: 0, axisLabelVisible: true, title: "" }));
      } else if (d.kind === "trend" && d.points) {
        const trend = chart.addSeries(Line, { color: C.draw, lineWidth: 2, lastValueVisible: false, priceLineVisible: false,
          crosshairMarkerVisible: false, autoscaleInfoProvider: () => null });
        trend.setData([...d.points].sort((a, b) => (a.t < b.t ? -1 : 1)).map((pt) => ({ time: pt.t as Time, value: Number(pt.p) })));
        trends.push(trend);
      }
    }
    if (box.current) box.current.dataset.drawings = String(drawings.length);
    return () => {
      if (chartRef.current !== chart) return;  // the chart was rebuilt: its lines went with it
      for (const l of lines) series.removePriceLine(l);
      for (const t of trends) chart.removeSeries(t);
    };
  }, [drawings, built]);
  useEffect(() => {
    const chart = chartRef.current, series = rsiRef.current;
    if (!chart || !series) return;
    const C = palette(), levels = rsiLevels(trend);
    const lines = levels.map(({ level, main }) => series.createPriceLine({ price: level, color: C.muted, lineWidth: 1, lineStyle: main ? 2 : 1, axisLabelVisible: main, title: "" }));
    if (box.current) box.current.dataset.rsiLevels = levels.filter((l) => l.main).map((l) => l.level).join(",");
    return () => { if (chartRef.current === chart) for (const l of lines) series.removePriceLine(l); };
  }, [trend, built]);
  // Kênh: read-only lines and markers from the weekly channel rules, kept apart from the owner's own drawings.
  useEffect(() => {
    const chart = chartRef.current, series = price.current, Line = LineRef.current, makeMarkers = MarkersRef.current;
    if (!chart || !series || !Line || !makeMarkers || !overlay) {
      if (box.current) box.current.dataset.overlay = box.current.dataset.averages = box.current.dataset.bands = box.current.dataset.divergence = box.current.dataset.donchian = "0";
      return;
    }
    const added: ISeriesApi<SeriesType>[] = [];
    for (const band of overlay.bands ?? []) {  // filled from its low up to a flat line at its high
      const color = resolveColor(band.color), fill = alpha(color, 0.18);
      const quiet = { lineWidth: 1 as const, lastValueVisible: false, priceLineVisible: false, crosshairMarkerVisible: false, autoscaleInfoProvider: () => null };
      const area = chart.addSeries(BaselineRef.current!, { ...quiet, baseValue: { type: "price", price: band.low }, topLineColor: color, topFillColor1: fill, topFillColor2: fill });
      area.setData([band.from, band.to].map((t) => ({ time: t as Time, value: band.high })));
      const floor = chart.addSeries(Line, { ...quiet, color });
      floor.setData([band.from, band.to].map((t) => ({ time: t as Time, value: band.low })));
      added.push(area, floor);
    }
    for (const seg of overlay.segments) {
      const line = chart.addSeries(Line, { color: resolveColor(seg.color), lineWidth: seg.width, lineStyle: seg.style, lastValueVisible: false, priceLineVisible: false,
        crosshairMarkerVisible: false, autoscaleInfoProvider: () => null }, seg.pane ?? 0);
      line.setData(seg.points.map((pt) => ({ time: pt.t as Time, value: pt.p })));
      added.push(line);
    }
    const markers: ISeriesMarkersPluginApi<Time> = makeMarkers(series, overlay.markers.map((m) => ({ ...m, color: resolveColor(m.color), time: m.time as Time })));
    const [lines, pair, edges] = ["ma-", "div-", "dc-"].map((k) => overlay.segments.filter((s) => s.key.startsWith(k)).length);
    if (box.current) { box.current.dataset.averages = String(lines); box.current.dataset.bands = String(overlay.bands?.length ?? 0); box.current.dataset.divergence = String(pair); box.current.dataset.donchian = String(edges); box.current.dataset.overlay = String(overlay.segments.length - lines - pair - edges); }
    return () => {
      if (chartRef.current !== chart) return;
      markers.detach();
      for (const l of added) chart.removeSeries(l);
    };
  }, [overlay, built]);
  // While a drawing tool is held, a drag draws instead of scrolling or zooming the chart.
  useEffect(() => { chartRef.current?.applyOptions({ handleScroll: tool === "pointer", handleScale: tool === "pointer" }); }, [tool, built]);
  useEffect(() => {
    latest.current = { t: liveT, p: livePrice };
    applyLive({ box, price, last, latest }, data.style);
  });
  return <div ref={box} className={`tb-canvas${tool !== "pointer" ? " tb-drawing" : ""}`} data-testid="tb-canvas" />;
}

/** Bảng giá và biểu đồ: indices and watched tickers during the session, and candles with MACD and RSI for the one picked. */
export function TrendBoard() {
  const [board, setBoard] = useState<Board | null>(null);
  const [asked] = useState(() => (typeof window === "undefined" ? null : pickFrom(window.location.search)));
  const [selected, setSelected] = useState(asked?.symbol ?? "VNINDEX");
  const [mode, setMode] = useState<HeldMode>("all");
  const [interval, setInterval_] = useState<Interval>(asked?.interval ?? "1D");
  useEffect(() => {
    const pick = (e: Event) => { const { symbol, interval: iv } = (e as CustomEvent<ChartPick>).detail; setSelected(symbol); setInterval_(iv); };
    window.addEventListener(PICKED, pick);
    return () => window.removeEventListener(PICKED, pick);
  }, []);
  const [chart, setChart] = useState<Chart | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [reload, setReload] = useState(0);
  const reloadedAt = useRef(0);
  const tools = useChartDrawings(selected, interval);
  const [channelN, setChannelN] = useState<Record<Frame, number>>({ "1W": 0, "1D": 0, "1H": 0 });  // 0 = off, the default
  const [channels, setChannels] = useState<Channels | null>(null);
  const [mono, setMono] = useState(readMono);
  const chooseMono = (on: boolean) => { setMono(on); try { window.localStorage.setItem(MONO_KEY, on ? "1" : "0"); } catch { /* not kept */ } };
  const frameWord = FRAMES.find(([iv]) => iv === interval)?.[2] ?? "";

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    let alive = true;
    const load = () => {
      if (document.hidden) { timer = setTimeout(load, POLL); return; }
      api<Board>("trend/board").then((b) => { if (!alive) return; setBoard(b); setMessage(null); timer = setTimeout(load, POLL); },
        (e) => { if (!alive) return; setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải bảng giá."); timer = setTimeout(load, POLL); });
    };
    load();
    return () => { alive = false; clearTimeout(timer); };
  }, []);

  useEffect(() => {
    let alive = true;
    api<Chart>(`trend/chart/${encodeURIComponent(selected)}/${interval}`).then((c) => { if (alive) setChart(c); },
      () => { if (alive) setChart({ symbol: selected, interval, bars: [], macd: [], rsi: [], fetched_at: null, stale: false, reason: "Lỗi tải biểu đồ" }); });
    return () => { alive = false; };
  }, [selected, interval, reload]);

  useEffect(() => {
    let alive = true;
    const n = interval in LOOKBACK ? channelN[interval as Frame] : 0;
    if (n === 0) return;
    api<Channels>(`trend/channels/${encodeURIComponent(selected)}/${interval}/${n}`).then((c) => { if (alive) setChannels(c); },
      () => { if (alive) setChannels(null); });
    return () => { alive = false; };
  }, [selected, interval, channelN]);
  const frame = interval in LOOKBACK ? (interval as Frame) : null;
  const channelOn = frame !== null ? channelN[frame] : 0;
  const channelData = frame && channelOn > 0 && channels?.symbol === selected && `1${channels.frame}` === frame && channels.n === channelOn ? channels : null;
  const overlay = useMemo(() => (channelData && !channelData.reason ? { segments: channelSegments(channelData), markers: channelMarkers(channelData) } : null),
    [channelData]);

  const row = board?.rows.find((r) => r.symbol === selected);
  const hasSwings = interval === "1D" && row !== undefined && row.kind !== "macro";
  const swings = useSwings(selected, hasSwings);
  const averageFrame = (interval === "1D" || interval === "1W") && row !== undefined && row.kind !== "macro" ? interval : null;
  const current = chart && chart.symbol === selected && chart.interval === interval ? chart : null;
  const hourly = interval === "1H" && row !== undefined && row.kind !== "macro" && current !== null && !current.reason;  // after the chart, whose read of the source they share
  const lineFrame = averageFrame ?? (hourly ? "1H" : null), newest = hourly ? current.bars.at(-1)?.t : undefined;
  const averages = useAverages(selected, lineFrame, newest);
  const hourPhase = useHourPhase(selected, hourly, newest);
  const macd = useMacdState(selected, averageFrame !== null);
  const hinge = useHinge(selected, averageFrame === "1W");
  const pullback = usePullback(selected, hasSwings);
  const hasTop = hasSwings && row?.kind === "stock", top = useTop(selected, hasTop);  // measured on tickers, not on an index
  const donchian = useDonchian(selected, averageFrame);
  const hasRsi = interval !== "1H" && row !== undefined && row.kind !== "macro";
  const rsi = useRsi(selected, hasRsi);
  const rsiTrend = averageFrame ? rsi.data?.trend ?? null : null;  // the lesson's levels were measured by day and week only
  const pairs = usePairs(selected, lineFrame, newest), pair = useMemo(() => pairsOverlay(pairs.data, pairs.on), [pairs.data, pairs.on]);
  const drawn = useMemo(() => mergeOverlays(pair, mergeOverlays(mergeOverlays(averages.data ? averageOverlay(averages.data) : null, mergeOverlays(donchian.data ? donchianOverlay(donchian.data) : null, hinge.data ? hingeOverlay(hinge.data) : null)),
    mergeOverlays(frame ? overlay : null, swings.data ? swingOverlay(swings.data) : null))), [pair, frame, overlay, swings.data, averages.data, hinge.data, donchian.data]);
  const [alertsRead, setAlertsRead] = useState(0);  // the alert list is read again after one is set from the chart
  const liveT = row && board ? liveKey(row, board, interval) : null;
  const livePrice = liveT !== null && row?.price ? Number(row.price) : null;
  const lastT = current?.bars.at(-1)?.t;
  const behind = liveT !== null && livePrice !== null && lastT !== undefined && liveT > lastT;  // a newer candle has started: read the source again
  useEffect(() => {
    if (!behind) return;
    const wait = Math.max(0, reloadedAt.current + RELOAD_GAP - Date.now());
    const timer = setTimeout(() => { reloadedAt.current = Date.now(); setReload((n) => n + 1); }, wait);
    return () => clearTimeout(timer);
  }, [behind, current]);  // each read that still lacks the new candle waits RELOAD_GAP before the next
  const countBars = hasSwings && current && !current.reason ? current.bars : null;
  const count = useWaveCount(selected, countBars), correction = useWaveCount(selected, countBars, CORRECTION), inner = useInnerCount(selected), aside = useAside(selected);
  const tool = isCount(tools.tool) && !hasSwings ? "pointer" : tools.tool;
  const shownOverlay = useMemo(() => mergeOverlays(drawn, mergeOverlays(count.overlay, correction.overlay)), [drawn, count.overlay, correction.overlay]);
  const grouped = interval === "1W" || interval === "1M";
  const notes: Note[] = !current || current.reason ? [] : [
    ["Kênh", overlay && <><p data-testid="tb-channel-caption">Xanh: kênh basic, tăng tốc (nét đứt), final (đậm), cạnh trên và gấp đôi
      (chấm) tới nến {fmtT(channelData!.last_bar!)}; nâu: vùng đáy MACD, d1… từ điểm 0 trong {channelOn} {LOOKBACK[frame!].unit};
      mũi tên đỏ: nến phá kênh final; nét đứt đỏ: Key Level khi giá đã ra khỏi kênh. Luật xem ở nút Số đo và cách tính của khối Đáy nhịp và kênh tăng, tab Tham khảo; không kéo ra tương lai.</p>
      {keyMeasured(channelData!) && <p>{KEY_RECORD}</p>}</>],
    ["MACD theo bài", averageFrame && macdNotes(macd.data)],
    ["RSI theo bài", hasRsi && rsiNotes(rsi.data)],
    ["Đường trung bình", lineFrame && averageNotes(averages.data)],
    [`Phân kỳ MACD ${frameWord}`, lineFrame && pairNotes(pairs, "macd")],
    [`Phân kỳ RSI ${frameWord}`, lineFrame && pairNotes(pairs, "rsi")],
    [`Kênh Donchian 20 ${averageFrame === "1D" ? "phiên" : "tuần"}`, averageFrame && donchianNotes(donchian.data)],
    ["Nến bản lề tuần", averageFrame === "1W" && hingeNotes(hinge.data)],
    ["Nhịp chỉnh", hasSwings && pullbackNotes(pullback.data)],
    ["Nhịp hồi", hasSwings && bounceNotes(pullback.data)],
    ["Ba đường đồng pha", hasSwings ? phaseNotes(pullback.data) : hourly && hourPhaseNotes(hourPhase.data)],
    ["Đường cổ", hasSwings && neckNotes(pullback.data)],
    ["Khoảng trống giá", hasSwings && gapNotes(pullback.data)],
    ["Nhịp giảm từ đỉnh", hasTop && topNotes(top.data)],
    ["Đỉnh, đáy", hasSwings && swingNotes(swings.data)],
    ["Cách đếm của bạn", hasSwings && countNotes(count.picks)],
    ["Nhịp chỉnh của bạn", hasSwings && correctionNotes(correction.picks, countBars ?? [])],
    ["Biểu đồ", <p key="chart">{grouped && `Nến ${frameWord} gộp từ nến ngày (mở đầu kỳ, cao nhất, thấp nhất, đóng cuối kỳ), ${frameWord} cuối đang chạy. `}
      Dưới biểu đồ là MACD (12, 26, 9), cột đậm khi đang mạnh lên, nhạt khi yếu dần, và RSI (14) trên thang 0 đến 100, {rsiTrend === null ? "đường 70/30"
        : `mốc ${rsiTrend === "up" ? "80 và 40 của bài vì MA50 trên" : "60 và 20 của bài vì MA50 dưới"} MA200, chấm mờ là 70/30`}, kèm hai đường trung bình của chính RSI: MA9 (mảnh) và EMA45 (đậm, đường nền).
      {" "}Biểu đồ dùng thư viện mã nguồn mở Lightweight Charts của TradingView.
      Hình vẽ (màu cam) là ghi chú của bạn: đường ngang hiện ở mọi khung, đường xu hướng chỉ ở khung đã vẽ.</p>],
  ];
  return (
    <section id="bieu-do" className="surface" aria-label="Bảng giá và biểu đồ">
      <h2>Bảng giá và biểu đồ</h2>
      <div className="tb-layout">
        <div className="tb-chart" role="group" aria-label={`Biểu đồ ${selected}`}>
          <div className="tb-head">
            <strong>{row?.label ?? selected}</strong>
            {row?.price && <span className={tone(row)}>{formatDecimal(row.price, 2)} {row.change && signed(row.change)} {row.change_pct && `(${pct(row.change_pct)})`}</span>}
            <span className="tb-intervals" role="radiogroup" aria-label="Khung nến">
              {FRAMES.map(([iv, label]) => <button key={iv} type="button" role="radio" aria-checked={interval === iv}
                className={`btn ${interval === iv ? "primary" : ""}`} onClick={() => setInterval_(iv)}>{label}</button>)}
            </span>
          </div>
          {!current && <p className="muted fx-loading" role="status">Đang tải biểu đồ…</p>}
          {current?.reason && <p className="muted">{current.reason}.</p>}
          {current && !current.reason && <>
            <DrawingToolbar tools={tools} symbol={row?.label ?? selected} waves={hasSwings} />
            {frame && <div className="tb-channels" role="group" aria-label="Kênh">
              <span className="caption">Kênh {LOOKBACK[frame].word}</span>
              {[0, ...LOOKBACK[frame].opts].map((v) => <button key={v} type="button" className={`btn ${channelOn === v ? "primary" : ""}`} aria-pressed={channelOn === v}
                onClick={() => setChannelN((old) => ({ ...old, [frame]: v }))}>{v === 0 ? "Tắt" : `${v} ${LOOKBACK[frame].unit}`}</button>)}
              {channelOn > 0 && !channelData && <span className="caption fx-loading" role="status">Đang tải kênh…</span>}
              {channelData?.reason && <span className="caption">Chưa có kênh: {channelData.reason}.</span>}
            </div>}
            {current.style !== "line" && <div className="tb-channels" role="group" aria-label="Màu nến">
              <span className="caption">Màu nến</span>
              {([[false, "Xanh đỏ"], [true, "Trắng đen"]] as const).map(([on, label]) => <button key={label} type="button" className={`btn ${mono === on ? "primary" : ""}`}
                aria-pressed={mono === on} onClick={() => chooseMono(on)}>{label}</button>)}
              {mono && <span className="caption">Thân trắng là nến tăng, thân đen là nến giảm; khối lượng và cột MACD một màu.</span>}
            </div>}
            <CandleChart data={current} liveT={liveT} livePrice={livePrice} drawings={tools.shown} tool={tool} onDrawn={tools.onDrawn}
              onPoint={(at) => { if ((tool === "correction" ? correction : count).add(at)) tools.setTool("pointer"); }} overlay={shownOverlay} mono={mono && current.style !== "line"} trend={rsiTrend} />
            {hasSwings && <WaveCount count={count} bars={current.bars} rsi={current.rsi} structures={structuresOf(current.bars, count.picks, correction.picks, aside.aside, inner.kept)} picking={tool === "waves"} symbol={selected} onAlert={() => setAlertsRead((n) => n + 1)}>
              <CorrectWave bars={current.bars} waves={count.picks} correction={correction} kept={aside} onStart={(done) => tools.setTool(done ? "pointer" : "correction")} /></WaveCount>}
            {hasSwings && <CorrectionCount count={correction} inner={inner} waves={count.picks} bars={current.bars} macd={current.macd} picking={tool === "correction"} symbol={selected} onAlert={() => setAlertsRead((n) => n + 1)} />}
            <ChartSwitches switches={[
              ...(lineFrame ? [{ label: "Đường trung bình", on: averages.on, choose: averages.choose }, { label: "Phân kỳ MACD", on: pairs.on.macd, choose: (v: boolean) => pairs.choose("macd", v) },
                { label: "Phân kỳ RSI", on: pairs.on.rsi, choose: (v: boolean) => pairs.choose("rsi", v) }] : []),
              ...(averageFrame ? [{ label: "Kênh Donchian", on: donchian.on, choose: donchian.choose }] : []),
              ...(averageFrame === "1W" ? [{ label: "Nến bản lề", on: hinge.on, choose: hinge.choose }] : []),
              ...(hasSwings ? [{ label: "Đỉnh, đáy", on: swings.on, choose: swings.choose }] : [])]} />
            {channelData && <KeyLevel data={channelData} />}
            {averageFrame && <MacdStateLine macd={macd} />}
            {hasRsi && <RsiZones rsi={rsi} />}
            {lineFrame && <AverageLines averages={averages} />}
            {lineFrame && <DivergenceLine pairs={pairs} interval={lineFrame} onAlert={() => setAlertsRead((n) => n + 1)} />}
            {averageFrame && <DonchianChannel donchian={donchian} />}
            {averageFrame === "1W" && <HingeCandle hinge={hinge} />}
            {hasSwings && <PullbackLine pullback={pullback} onAlert={() => setAlertsRead((n) => n + 1)} />}
            {hasSwings && <BounceLine pullback={pullback} />}
            {hasSwings && <PhaseLine pullback={pullback} />}
            {hourly && <HourPhaseLine hours={hourPhase} />}
            {hasSwings && <NeckLine pullback={pullback} onAlert={() => setAlertsRead((n) => n + 1)} />}
            {hasSwings && <GapLine pullback={pullback} onAlert={() => setAlertsRead((n) => n + 1)} />}
            {hasTop && <TopDepth top={top} />}
            {hasSwings && <SwingMarks swings={swings} onAlert={() => setAlertsRead((n) => n + 1)} />}
            <ChartNotes notes={notes} />
            <p className="caption" data-testid="tb-chart-caption">{current.style === "line"
              ? `Giá đóng cửa theo ${frameWord} · ${current.bars.length} điểm · ${current.unit ?? ""} · số mới nhất ${current.as_of ?? "—"} · dữ liệu phần mềm đã lưu cho bảng Xu hướng`
              : `${current.interval === "1H" ? "Nến 1 giờ" : `Nến ${frameWord}`} · ${current.bars.length} nến · ${current.unit ?? ""} · VNDirect, đọc ${current.fetched_at ? new Date(current.fetched_at).toLocaleString("vi-VN") : "—"}`}
              {current.stale ? " — nguồn đang lỗi, đây là bản đã lưu" : ""}.{current.dropped && hoursNote(current.bars, current.dropped)} Các dòng trên để xem lại, không phải tín hiệu mua bán.</p>
            <DrawingList tools={tools} />
          </>}
        </div>
        <div className="tb-side">
          {message && <p className="errors" role="alert">{message}</p>}
          {!board && !message && <p className="muted fx-loading" role="status">Đang tải bảng giá…</p>}
          {board && <>
            <HeldFilter mode={mode} onChange={setMode} unknown={board.held == null} />
            <PriceList board={board} selected={selected} onSelect={setSelected} mode={mode} />
            <p className="caption" data-testid="tb-status">{board.session_open
              ? `Trong phiên · cập nhật ${new Date(board.as_of).toLocaleTimeString("vi-VN")}, tự làm mới mỗi 20 giây`
              : `Ngoài giờ giao dịch · cổ phiếu và chỉ số là giá phiên gần nhất, đọc lúc ${new Date(board.stocks_as_of ?? board.as_of).toLocaleString("vi-VN")}; Bitcoin và vàng vẫn cập nhật mỗi 20 giây`}.
              Nến đang mở trên biểu đồ chạy theo giá này; MACD, RSI và nến mới cập nhật khi đọc lại nguồn.
              Cổ phiếu tính bằng nghìn đồng, chỉ số bằng điểm; tím là giá trần, xanh lơ là giá sàn, vàng là tham chiếu.
              Vĩ mô: Bitcoin và vàng (PAXG, token bám giá vàng) theo Coinbase, so với 24 giờ trước; DXY, US10Y, VN10Y, dầu WTI là giá đóng cửa gần
              nhất so với phiên trước, vì nguồn miễn phí chỉ có giá ngày; lợi suất tính bằng %, thay đổi bằng điểm phần trăm.
              {board.missing.length > 0 && ` Chưa có giá: ${board.missing.join(", ")}.`}</p>
            {board.errors.map((e) => <p key={e} className="errors">{e}.</p>)}
            {row?.kind === "stock" && row.volume !== null && <p className="caption">KL {selected}: {formatVnd(String(row.volume), { unit: false })} ·
              cao {formatDecimal(row.high, 2)} · thấp {formatDecimal(row.low, 2)} · trần {formatDecimal(row.ceiling, 2)} · sàn {formatDecimal(row.floor, 2)}</p>}
          </>}
          <PriceAlerts key={alertsRead} symbol={selected} canAlert={row?.kind !== "macro"} />
        </div>
      </div>
    </section>
  );
}
