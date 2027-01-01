"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatRatio } from "../lib/format";

type Name = "under30" | "from30" | "from50";
type Group = { group: Name; buys: number; median: number | null; up50: number | null; loss30: number | null };
type Way = { days: number; groups: Group[] };
export type DeepView = { reason: null; from: string; date: string; index: number; once: Way; spread: Way; deeper_loses_more: boolean | null;
  falls: { date: string; index: number; groups: Group[] }[]; waiting: string[] };
type Missing = { reason: "no_prices" | "no_index" };
type Ticker = { reason: null; date: string; fall: number; group: Name; index: number; loss30: number | null; buys: number | null } | { reason: "short" } | Missing;

const dmy = (iso: string) => iso.split("-").reverse().join("/");
const pct = (v: number) => `${v > 0 ? "+" : ""}${formatRatio(String(v), 0)}`;
const whole = (v: number | null) => (v === null ? "—" : formatRatio(String(v), 0));
const size = (v: number) => formatRatio(String(Math.abs(v)), 1);
const tone = (v: number | null) => (v === null || v === 0 ? "" : v > 0 ? "positive" : "negative");
const NAMES: Record<Name, string> = { under30: "dưới 30%", from30: "từ 30% đến dưới 50%", from50: "từ 50%" };
const of = (w: Way, name: Name) => w.groups.find((g) => g.group === name)!;

export function deepRecord(v: DeepView): string {
  if (v.deeper_loses_more === null) return "Chưa đủ số để so ba nhóm.";
  if (!v.deeper_loses_more) return "Chưa thấy khác biệt: nhóm rơi sâu hơn không mất thêm từ 30% thường xuyên hơn ở cả hai cách mua.";
  const risk = (w: Way, name: Name) => whole(of(w, name).loss30);
  const better = [v.once, v.spread].map((w) => of(w, "from50").median! > of(w, "under30").median!);
  return `Rơi càng sâu thì càng hay mất thêm từ 30%: mua một lần, ${risk(v.once, "from50")} số lượt ở nhóm đã giảm từ 50% có lúc mất thêm từ 30%, nhóm giảm dưới 30% là ${risk(v.once, "under30")}; mua rải là ${risk(v.spread, "from50")} và ${risk(v.spread, "under30")}.${
    better[0] !== better[1] ? " Lời hơn hay không thì tùy cách mua, nên chưa kết luận được." : ""}`;
}

export function tickerText(t: Ticker): string {
  if (t.reason === "short") return "Chưa so được với đỉnh 1 năm: mã chưa đủ 200 phiên trên HOSE, hoặc kho chưa có giá phiên gần nhất.";
  if (t.reason) return "Chưa so được với đỉnh 1 năm: kho giá cả sàn chưa có số.";
  if (t.fall === 0) return `Đang ở đỉnh 1 năm (phiên ${dmy(t.date)}).`;
  const head = `Thấp hơn đỉnh 1 năm ${size(t.fall)} (phiên ${dmy(t.date)}), thuộc nhóm giảm ${NAMES[t.group]}.`;
  return t.loss30 === null ? head : `${head} Trước đây, khi VN-Index cũng thấp hơn đỉnh từ 15%, ${whole(t.loss30)} số lượt mua ở nhóm này có lúc mất thêm từ 30% trong 250 phiên sau.`;
}

/** One line on a ticker's page: how far it is under its own year's high, and what its group went through. */
export function DeepLine({ symbol }: { symbol: string }) {
  const [t, setT] = useState<Ticker | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    api<Ticker>(`history-stats/deep-stocks/${encodeURIComponent(symbol)}`).then((x) => { if (live) setT(x); }, () => { if (live) setFailed(true); });
    return () => { live = false; };
  }, [symbol]);
  if (failed) return <p className="caption" data-testid="deep-line">Không tải được mức giảm so với đỉnh 1 năm.</p>;
  return t && <p className="caption" data-testid="deep-line">{tickerText(t)}{!t.reason && <> <a href="/history#mua-luc-nay">Mã đã rơi sâu thì sau đó ra sao</a></>}</p>;
}

function Groups({ rows, label }: { rows: { key: string; name: string; note: string; groups: Group[] }[]; label: string }) {
  return (
    <table className="fv-table" aria-label={label}>
      <thead><tr><th>Lúc mua</th><th>Mã đã giảm</th><th className="num">Lượt mua</th><th className="num">Mức giữa sau 250 phiên</th><th className="num">Tăng từ 50%</th><th className="num">Có lúc mất thêm từ 30%</th></tr></thead>
      <tbody>{rows.flatMap((r) => r.groups.map((g) => <tr key={r.key + g.group}><td data-label="Lúc mua">{r.name}<div className="caption">{r.note}</div></td><td data-label="Mã đã giảm">{NAMES[g.group]}</td>
        <td data-label="Lượt mua" className="num">{g.buys.toLocaleString("vi-VN")}</td><td data-label="Mức giữa sau 250 phiên" className={`num ${tone(g.median)}`}>{g.median === null ? "—" : pct(g.median)}</td>
        <td data-label="Tăng từ 50%" className="num">{whole(g.up50)}</td><td data-label="Có lúc mất thêm từ 30%" className="num">{whole(g.loss30)}</td></tr>))}</tbody>
    </table>
  );
}

/** Mã đã rơi sâu thì sau đó ra sao (01/01/2027): whether the tickers that fell the most were the ones to buy when VN-Index was deep. */
export function DeepStocks() {
  const [view, setView] = useState<DeepView | Missing | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<DeepView | Missing>("history-stats/deep-stocks").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const v = view && view.reason === null ? view : null;
  return (
    <section className="surface" aria-label="Mã đã rơi sâu thì sau đó ra sao">
      <h2>Mã đã rơi sâu thì sau đó ra sao</h2>
      <p className="caption">Khi cả thị trường giảm mạnh, mã giảm nhiều nhất trông rẻ nhất. Phần này xem các mã như vậy trước đây đi tiếp thế nào so với mã giảm ít hơn.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {view?.reason && <p className="notice">{view.reason === "no_index" ? "Chưa đủ một năm lịch sử VN-Index." : "Kho giá chưa có mã nào."}</p>}
      {v && !v.once.days && <p className="notice">Kho chưa có đợt giảm nào đủ 150 mã và đủ 250 phiên sau đó để so.</p>}
      {v && v.once.days > 0 && <>
        <p data-testid="ds-record"><strong>{deepRecord(v)}</strong></p>
        <Groups label="Ba nhóm theo hai cách mua" rows={[{ key: "once", name: "Mua một lần", note: `${v.once.days} đợt giảm`, groups: v.once.groups }, { key: "spread", name: "Mua rải", note: `${v.spread.days} lần mua`, groups: v.spread.groups }]} />
        <details><summary>Từng đợt, mua một lần ({v.falls.length})</summary>
          <Groups label="Ba nhóm theo từng đợt" rows={v.falls.map((f) => ({ key: f.date, name: dmy(f.date), note: `VN-Index −${size(f.index)}`, groups: f.groups }))} /></details>
        <p data-testid="ds-quality">Chọn mã có ROE cao hoặc ít nợ vay chưa thấy giúp tránh mất thêm (đo ngày 01/01/2027, các mã đã giảm từ 30%, mua một lần): 38% số lượt có ROE từ 15% có lúc mất thêm từ 30%, các lượt còn lại là 31%; nợ vay dưới nửa vốn chủ là 35%, các lượt còn lại là 31%.</p>
        {v.waiting.length > 0 && <p>Chưa tính vì chưa đủ 250 phiên sau đó: {v.waiting.map(dmy).join(", ")}.</p>}
        <p className="caption">Tính từ {dmy(v.from)}, giá đã điều chỉnh. Mức giảm so với đỉnh 250 phiên của chính mã đó. Mua một lần: phiên đầu tiên VN-Index thấp hơn đỉnh 1 năm từ 15% trong mỗi đợt; đợt sau chỉ bắt đầu khi chỉ số đã về cách đỉnh dưới 5%. Mua rải: mỗi 20 phiên khi VN-Index còn thấp hơn đỉnh từ 15%, nên các lượt gối lên nhau.
          Thiếu các mã đã hủy niêm yết, nên nhóm giảm từ 50% trên thực tế có thể còn xấu hơn. Chưa trừ phí và thuế. ROE và nợ vay là số một lần đo, không tính lại mỗi ngày; nợ vay chỉ xét doanh nghiệp phi tài chính. Đây là mô tả quá khứ, không phải dự báo hay khuyến nghị.</p>
      </>}
    </section>
  );
}
