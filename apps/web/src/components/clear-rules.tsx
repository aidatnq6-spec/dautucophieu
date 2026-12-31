"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { patient } from "../lib/patient";
import { percent } from "../lib/format";
import { ChartLink } from "./chart-link";
import { HeldFilter, type HeldMode, inHeld } from "./held-filter";
import { NotesButton, Short } from "./chart-notes";
import { RowList } from "./row-list";

export type ClearRule = { id: string; lesson: string; text: string; way: "better" | "worse"; as_told: boolean; state: boolean; gaps: Partial<Record<"20" | "60", number>>; matched: number; common: boolean; counted?: boolean; faded_from?: string | null };
export type Match = { id: string; ago: number; on: string };
type Row = { symbol: string; close: number; thin: boolean | null; matches: Match[] };
export type Changes = { since: string; came: Record<string, string[]>; gone: Record<string, string[]> };
type Board = { changes?: Changes | null; date: string | null; month: string | null; rules: Record<string, ClearRule>; compared: string[]; rows: Row[]; short: string[]; no_candles: string[]; missing: string[]; held?: string[] | null };

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const signed = (v: number) => `${v > 0 ? "+" : ""}${percent(String(v))}`;

export const gapText = (r: ClearRule) => (["20", "60"] as const).filter((h) => r.gaps[h] !== undefined).map((h) => `${signed(r.gaps[h]!)} sau ${h} phiên`).join(", ");
export const whenText = (r: ClearRule, m: Match) => (r.state ? "đang có" : m.ago === 0 ? "phiên này" : `${m.ago} phiên trước (${dmy(m.on)})`);

/** Clear over the whole period but not once only the later one is counted (30/12/2026); the count is not changed by it. */
export const fadedText = (r: Pick<ClearRule, "faded_from">): string | null => (r.faded_from ? `không còn rõ từ ${Number(r.faded_from.slice(5, 7))}/${r.faded_from.slice(0, 4)}` : null);

/** What a result went against: the course's lesson, or the common reading of a rule from no lesson. */
export const againstWhat = (r: Pick<ClearRule, "lesson">) => (r.lesson !== "Ngoài khóa" ? "bài" : "cách hiểu thường gặp");

// Measured 27/12/2026 on today's VN100 since 2016 (spec 2026-12-27-quy-tac-ro-design.md); a fixed record, not worked out on the page.
export const SHARED_RECORD = "Đo lại trên VN100 từ 2016, so mã đang khớp với mã không khớp trong cùng thời gian: lúc quy tắc là riêng của một số mã thì 12 trong 21 phép so còn khác rõ, lúc từ nửa số mã cùng khớp thì chỉ còn 3 trong 21. "
  + "Khi cả thị trường cùng xấu, các quy tắc chung vì vậy hầu như chưa giúp chọn mã nào tốt hơn mã nào. Những lúc đó cũng ít hơn nên phép đo yếu hơn: đây là chưa thấy khác, không phải chắc chắn không khác.";

export const MANY_OWN = 5;
export const COUNT_RECORD = "Đã đo trên các mã VN100 hiện nay từ 2017: mã đang có từ 5 quy tắc xấu riêng thì sau 20 phiên kém các mã còn lại khoảng 1,3 điểm %, sau 60 phiên khoảng 2,6 điểm %; so riêng với mã cùng xu hướng thì kém khoảng 1 và 1,5 điểm %. Các quy tắc lại được chọn trên chính dữ liệu đó, nên số thật yếu hơn: "
  + "chọn bằng dữ liệu trước tháng 7/2021 rồi thử trên giai đoạn sau thì còn khoảng 0,9 điểm % sau 20 phiên, sau 60 phiên không còn rõ. Từ 0 đến 4 quy tắc thì ở giai đoạn thử chưa thấy nhiều hơn là kém hơn.";

/** One ticker's matches: its own by side, how many of the bad ones count towards MANY_OWN (those of the course it was measured with), and how many it shares with half of the list. */
export function split(row: Pick<Row, "matches">, rules: Record<string, ClearRule>) {
  const own = row.matches.filter((m) => !rules[m.id].common);
  const worse = own.filter((m) => rules[m.id].way === "worse");
  return { better: own.filter((m) => rules[m.id].way === "better"), worse, counted: worse.filter((m) => rules[m.id].counted !== false).length, shared: row.matches.length - own.length };
}

/** A ticker's own rules in one line; null when it has none. */
export function ownCount(s: { worse: readonly unknown[]; counted: number; better: readonly unknown[] }): string | null {
  const other = s.worse.length - s.counted;
  const worse = s.counted > 0 ? `${s.counted} xấu${other > 0 ? `, thêm ${other} không tính vào mức ${MANY_OWN}` : ""}` : other > 0 && `${other} xấu không tính vào mức ${MANY_OWN}`;
  return [worse, s.better.length > 0 && `${s.better.length} tốt`].filter(Boolean).join(" · ") || null;
}

/** The same for a narrow line: every bad one together; the open list marks those outside the count. */
export const shortCount = (s: { worse: readonly unknown[]; better: readonly unknown[] }): string =>
  [s.worse.length > 0 && `${s.worse.length} xấu`, s.better.length > 0 && `${s.better.length} tốt`].filter(Boolean).join(" · ") || "không có quy tắc riêng";

/** Changes of one side by rule, only the tickers the filter keeps. */
export function changeLines(side: Record<string, string[]>, rules: Record<string, ClearRule>, keep: (symbol: string) => boolean) {
  return Object.values(rules).flatMap((r) => { const who = (side[r.id] ?? []).filter(keep); const old = fadedText(r); return who.length ? [{ id: r.id, text: old ? `${r.text} (${old})` : r.text, way: r.way, who }] : []; });
}

type Line = { id: string; text: string; way: string; who: string[] };
function ChangeLine({ verb, line }: { verb: string; line: Line }) {
  return <li>{verb} ({line.way === "worse" ? "xấu" : "tốt"}) {line.text}: {line.who.map((s, i) => <span key={s}>{i > 0 && ", "}<ChartLink symbol={s} /></span>)}</li>;
}

function ChangeLines({ came, gone }: { came: Line[]; gone: Line[] }) {
  return <ul>{came.map((l) => <ChangeLine key={l.id} verb="Thêm" line={l} />)}{gone.map((l) => <ChangeLine key={`gone-${l.id}`} verb="Hết" line={l} />)}</ul>;
}

/** The changes of the tickers' own rules; those of the rules half the list matches, which tell of the market, are folded. */
function ChangeList({ changes, rules, keep }: { changes: Changes; rules: Record<string, ClearRule>; keep: (symbol: string) => boolean }) {
  const came = changeLines(changes.came, rules, keep), gone = changeLines(changes.gone, rules, keep);
  const own = (l: Line) => !rules[l.id].common, market = (l: Line) => rules[l.id].common;
  const mine = came.filter(own).length + gone.filter(own).length, shared = came.length + gone.length - mine;
  return (
    <div role="group" aria-label="Thay đổi quy tắc từ phiên trước">
      <p><strong>Thay đổi so với phiên {dmy(changes.since)}</strong></p>
      {mine > 0 ? <ChangeLines came={came.filter(own)} gone={gone.filter(own)} /> : <p className="caption">{shared > 0 ? "Không có thay đổi nào ở quy tắc riêng của từng mã." : "Không có thay đổi nào."}</p>}
      {shared > 0 && <details><summary>{shared} thay đổi của quy tắc chung cả thị trường</summary><ChangeLines came={came.filter(market)} gone={gone.filter(market)} /></details>}
    </div>
  );
}

const NOTES: Record<string, string> = { ell_edge_hot: "khác với vượt đỉnh cũ lúc RSI từ 70, vốn hơn thường", ell_week_edge: "mới có ít lần, không phải lý do để mua; khung Ngày thì ngược lại" };
export const noteText = (id: string): string | null => NOTES[id] ?? null;
function List({ found, rules }: { found: Match[]; rules: Record<string, ClearRule> }) {
  if (found.length === 0) return <span className="muted">không có</span>;
  return <>{found.map((m) => <div key={m.id}>{rules[m.id].text}
    <div className="caption">{gapText(rules[m.id])}{!rules[m.id].as_told && `; kết quả trái với ${againstWhat(rules[m.id])}`}{fadedText(rules[m.id]) && `; ${fadedText(rules[m.id])}`}{noteText(m.id) && `; ${noteText(m.id)}`}; {whenText(rules[m.id], m)}{rules[m.id].way === "worse" && rules[m.id].counted === false && `; không tính vào mức ${MANY_OWN} quy tắc`}</div></div>)}</>;
}

type Own = { s: ReturnType<typeof split>; rules: Record<string, ClearRule> };
function OwnList({ s, rules }: Own) {
  return <>{s.worse.length > 0 && <div><strong>Xấu:</strong> <List found={s.worse} rules={rules} /></div>}{s.better.length > 0 && <div><strong>Tốt:</strong> <List found={s.better} rules={rules} /></div>}</>;
}

/** The count of a ticker's own rules, the rules on a tap. */
function OwnCell({ s, rules, open }: Own & { open: boolean }) {
  const count = ownCount(s);
  if (!count) return <span className="muted">không có</span>;
  return <details open={open}><summary>{count}</summary><OwnList s={s} rules={rules} /></details>;
}

/** Mã theo dõi theo các quy tắc có kết quả rõ (27/12/2026): the measured rules each watched ticker matches now. No score, no advice. */
export function ClearRules() {
  const [board, setBoard] = useState<Board | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [mode, setMode] = useState<HeldMode>("all");
  const [whole, setWhole] = useState(false);
  useEffect(() => {
    let live = true;
    patient(() => api<Board>("trend/clear-rules"), () => live).then((v) => { if (live) setBoard(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const rules = board?.rules ?? {}, all = Object.values(rules), common = all.filter((r) => r.common), faded = all.filter((r) => r.faded_from);
  const shown = board?.rows.filter((r) => inHeld(r.symbol, board.held, mode)) ?? [];
  return (
    <section className="surface" aria-label="Mã theo dõi theo các quy tắc có kết quả rõ">
      <h2>Mã theo dõi theo các quy tắc có kết quả rõ</h2>
      <p className="caption">Chỉ dùng những quy tắc mà Kiểm chứng quy tắc kỹ thuật đo thấy khác ngày thường rõ rệt. Tốt hay xấu xếp theo kết quả đo được, không theo lời bài học.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!board && !message && <p className="muted fx-loading" role="status">Đang tính, mất vài giây…</p>}
      {board && !board.month && <p className="notice">Chưa có kết quả Kiểm chứng quy tắc kỹ thuật. Lượt 08:30 tính mỗi tháng một lần.</p>}
      {board?.month && !board.date && <p className="notice">Kho giá dài hạn chưa có mã nào.</p>}
      {board?.month && board.date && <>
        <HeldFilter mode={mode} onChange={setMode} unknown={board.held == null} />
        {board.changes ? <ChangeList changes={board.changes} rules={rules} keep={(s) => inHeld(s, board.held, mode)} /> : <p className="caption">Chưa có bảng của phiên trước để so; bảng được lưu mỗi tối ở lượt 20:00.</p>}
        {common.length > 0 && <details data-testid="cr-common"><summary>{common.length} quy tắc đang khớp từ nửa số mã trở lên</summary>
          <p>Chúng nói về cả thị trường hơn là về từng mã, nên bảng dưới chỉ đếm:</p>
          <ul>{common.map((r) => <li key={r.id}>{r.text}: {r.matched} trong {board.rows.length} mã <span className="caption">({gapText(r)}{fadedText(r) && `; ${fadedText(r)}`})</span></li>)}</ul></details>}
        <Short text="phần lớn quy tắc chỉ chênh 1 đến 3 điểm % so với ngày thường; các quy tắc trùng nhau nhiều nên không cộng các con số lại" />
        {shown.length > 0 && <p><button type="button" className="btn" aria-pressed={whole} onClick={() => setWhole(!whole)}>{whole ? "Thu gọn" : "Mở tất cả"}</button></p>}
        {shown.length > 0 ? <RowList key={String(whole)} label="Quy tắc từng mã đang khớp" columns={[["Quy tắc riêng"], ["Quy tắc chung", true]]} rows={shown.map((r) => {
          const s = split(r, rules), shared = `${s.shared} trong ${common.length}`, open = whole || s.counted >= MANY_OWN;
          return { key: r.symbol, symbol: r.symbol, open, line: `${shortCount(s)} · chung ${shared}`, body: s.worse.length + s.better.length > 0 && <OwnList s={s} rules={rules} />,
            under: r.thin && <div className="caption">giao dịch dưới 10 tỷ đồng một phiên</div>, cells: [<OwnCell key="own" s={s} rules={rules} open={open} />, shared] };
        })} /> : <p>Không có mã nào khớp bộ lọc.</p>}
        <p className="caption">Tính đến phiên {dmy(board.date)}, giá đã điều chỉnh.{board.no_candles.length > 0 && ` Thiếu nến hoặc khối lượng nên chỉ xét quy tắc theo giá đóng cửa: ${board.no_candles.join(", ")}.`}
          {board.short.length > 0 && ` Chưa đủ 250 phiên: ${board.short.join(", ")}.`}{board.missing.length > 0 && ` Chưa có giá phiên này: ${board.missing.join(", ")}.`} Không phải tín hiệu mua bán.</p>
        <NotesButton>
        <p>Mã có từ {MANY_OWN} quy tắc xấu riêng đứng đầu bảng và mở sẵn, còn lại xếp theo tên. {COUNT_RECORD} Mức này đo với quy tắc của khóa trung cấp; quy tắc thêm sau (RSI) chỉ nêu, không tính vào.</p>
        <p>Con số là phần hơn kém trung bình so với ngày thường của các mã VN100 từ 2016, sau khi trừ VN-Index; phần lớn chỉ 1 đến 3 điểm %, và mỗi lần riêng lẻ lệch xa mức đó. Các quy tắc trùng nhau nhiều (giá dưới MA20 thường cũng là tuần giảm), nên không cộng các con số lại và khớp nhiều hơn không có nghĩa là chắc hơn.</p>
        <p>Dùng {all.length} quy tắc cổ phiếu có kết quả rõ, tính tháng {dmy(board.month)}. Trạng thái lấy ở phiên cuối; sự kiện tính trong số phiên mà kết quả còn rõ.{board.compared.length > 0 && ` Không xét được quy tắc phải so với cả nhóm VN100: ${board.compared.join("; ")}.`}
          {" "}Quy tắc đo trên VN100 và mã giao dịch từ 10 tỷ đồng một phiên; mã ngoài nhóm đó có thể khác.</p>
        {faded.length > 0 && <p>{faded.length} trong {all.length} quy tắc ghi “{fadedText(faded[0])}”: tính cả giai đoạn thì rõ, nhưng chỉ tính từ đó thì chưa thấy khác ngày thường rõ rệt. Phần lớn vẫn cùng chiều nhưng nhẹ hơn.
          Các quy tắc này vẫn được đếm như trước. Số của từng giai đoạn ở Kiểm chứng quy tắc kỹ thuật (trang Thống kê lịch sử).</p>}
        {common.length > 0 && <p>{SHARED_RECORD}</p>}
        </NotesButton>
      </>}
    </section>
  );
}

type OfTicker = { reason: "no_checks" | "no_price" | "short" } | { reason: null; symbol: string; of: number; candles: boolean; thin: boolean | null; matches: Match[]; rules: Record<string, ClearRule> };
const NOT_TOLD = { no_checks: "Chưa có kết quả Kiểm chứng quy tắc kỹ thuật nên chưa xét được quy tắc.", no_price: "Chưa có giá phiên mới nhất của mã này nên chưa xét được quy tắc.", short: "Chưa đủ 250 phiên giá để xét quy tắc." };

function useRulesOfTicker(symbol: string) {
  const [got, setGot] = useState<{ symbol: string; view?: OfTicker; error?: string } | null>(null);
  useEffect(() => {
    let live = true;
    patient(() => api<OfTicker>(`trend/clear-rules/${encodeURIComponent(symbol)}`), () => live).then((view) => { if (live) setGot({ symbol, view }); },
      (e) => { if (live) setGot({ symbol, error: e instanceof ApiError ? e.failure.message : "Chưa xét được quy tắc." }); });
    return () => { live = false; };
  }, [symbol]);
  const now = got?.symbol === symbol ? got : null, v = now?.view;
  const told = v && v.reason === null ? v : null;
  return { now, v, told, s: told && split(told, told.rules) };
}

/** The rules of its own a ticker matches, on the card of Sáu bước trước khi mua. */
export function RulesOfTicker({ symbol }: { symbol: string }) {
  const { now, v, told, s } = useRulesOfTicker(symbol);
  return (
    <div role="group" aria-label={`Quy tắc có kết quả rõ của ${symbol}`}>
      <p><strong>Quy tắc có kết quả rõ, riêng của mã</strong></p>
      {!now && <p className="caption fx-loading" role="status">Đang xét quy tắc, mất vài giây…</p>}
      {now?.error && <p className="caption">{now.error}</p>}
      {v && v.reason !== null && <p className="caption">{NOT_TOLD[v.reason]}</p>}
      {told && s && <>
        <div><strong>Xấu{s.counted > 0 && ` (${s.counted})`}:</strong> <List found={s.worse} rules={told.rules} /></div>
        <div><strong>Tốt:</strong> <List found={s.better} rules={told.rules} /></div>
        <p className="caption">{s.shared > 0 && `Ngoài ra khớp ${s.shared} quy tắc mà từ nửa trong ${told.of} mã theo dõi cũng đang khớp; chúng nói về cả thị trường nên không kể ở đây. `}Con số là phần hơn kém trung bình so với ngày thường, đã trừ VN-Index; các quy tắc trùng nhau nhiều nên không cộng lại.{s.counted >= MANY_OWN && ` ${COUNT_RECORD}`}
          {!told.candles && " Thiếu nến hoặc khối lượng nên chỉ xét quy tắc theo giá đóng cửa."}{told.thin && " Mã giao dịch dưới 10 tỷ đồng một phiên, ngoài nhóm đã đo."}</p>
      </>}
    </div>
  );
}

/** Before a buy: the bad rules of its own first. Those the lines above already said (`above`) are counted, not listed again. */
export function OwnRules({ symbol, above }: { symbol: string; above: ReadonlySet<string> }) {
  const { now, v, told, s } = useRulesOfTicker(symbol);
  const rest = s?.worse.filter((m) => !above.has(m.id)) ?? [], said = (s?.worse.length ?? 0) - rest.length;
  return (
    <div role="group" aria-label={`Quy tắc có kết quả rõ của ${symbol}`}>
      {!now && <p className="caption fx-loading" role="status">Đang xét quy tắc, mất vài giây…</p>}
      {now?.error && <p className="caption">{now.error}</p>}
      {v && v.reason !== null && <p className="caption">{NOT_TOLD[v.reason]}</p>}
      {told && s && <>
        <p><strong>{s.counted} quy tắc xấu riêng của mã</strong>{s.worse.length > s.counted && `, thêm ${s.worse.length - s.counted} quy tắc RSI không tính vào mức ${MANY_OWN}`}{said > 0 && `, trong đó ${said} quy tắc trùng với dấu hiệu nêu trên`}{rest.length > 0 ? ":" : "."}</p>
        {rest.length > 0 && <List found={rest} rules={told.rules} />}
        {s.better.length > 0 && <details><summary>{s.better.length} quy tắc tốt riêng của mã</summary><List found={s.better} rules={told.rules} /></details>}
        {(!told.candles || told.thin) && <p className="caption">{!told.candles && "Thiếu nến hoặc khối lượng nên chỉ xét quy tắc theo giá đóng cửa. "}{told.thin && "Mã giao dịch dưới 10 tỷ đồng một phiên, ngoài nhóm đã đo."}</p>}
        <details><summary>Số đo của các quy tắc</summary><p className="caption">Con số là phần hơn kém trung bình so với ngày thường, đã trừ VN-Index; các quy tắc trùng nhau nhiều nên không cộng lại.
          {s.shared > 0 && ` Ngoài ra khớp ${s.shared} quy tắc mà từ nửa trong ${told.of} mã theo dõi cũng đang khớp; chúng nói về cả thị trường nên không kể ở đây.`} {COUNT_RECORD}</p></details>
      </>}
    </div>
  );
}
