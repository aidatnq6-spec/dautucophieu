"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatRatio } from "../lib/format";

type Group = { tickers: number; change: string; median: string; up: number; down: number };
type Mover = { symbol: string; change: string; weight: string; points: string };
type Period = "quarter" | "two_quarters" | "year" | "two_years";
export type WithoutView = { reason: string | null; start: string; end: string; vnindex: string | null; not_read: number; older_shares: number; left_out: number;
  all: Group; without: Group | null; vin: Mover[]; groups: (Group & { group: string })[]; pulled_up: Mover[]; pulled_down: Mover[] };

const PERIODS: [Period, string][] = [["year", "Từ đầu năm nay"], ["quarter", "Từ đầu quý này"], ["two_quarters", "Từ đầu quý trước"], ["two_years", "Từ đầu năm trước"]];
const GROUP: Record<string, string> = { top30: "30 mã lớn nhất", next70: "Mã lớn thứ 31 đến 100", rest: "Các mã còn lại" };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const signed = (v: string) => (Number(v) > 0 ? `+${formatRatio(v, 1)}` : formatRatio(v, 1));
const tone = (v: string) => (Number(v) > 0 ? "positive" : Number(v) < 0 ? "negative" : "");
/** A share of the whole market's move, in percentage points: "0.0679" → "+6,8". */
export const points = (v: string) => { const n = (Number(v) * 100).toFixed(1); return `${Number(n) > 0 ? "+" : ""}${formatDecimal(n, 1)}`; };

export function withoutLead(v: WithoutView): string {
  if (!v.without) return "Kho chưa có mã nào ngoài nhóm Vingroup để so.";
  const gap = Number(v.all.change) - Number(v.without.change);
  const how = Math.abs(gap) < 0.0005 ? "gần như không làm thay đổi kết quả chung" : `${gap > 0 ? "kéo cả sàn lên" : "kéo cả sàn xuống"} ${formatDecimal(Math.abs(gap * 100).toFixed(1), 1)} điểm %`;
  return `Cả sàn ${signed(v.all.change)}; bỏ nhóm Vingroup thì ${signed(v.without.change)}. Riêng ${v.vin.length} mã Vingroup ${how}.`;
}

function Movers({ title, rows }: { title: string; rows: Mover[] }) {
  return (
    <table className="fv-table" aria-label={title}>
      <thead><tr><th>{title}</th><th className="num">Giá đổi</th><th className="num">Tỷ trọng đầu kỳ</th><th className="num">Đóng góp (điểm %)</th></tr></thead>
      <tbody>{rows.map((r) => <tr key={r.symbol}><td data-label="Mã">{r.symbol}</td><td data-label="Giá đổi" className={`num ${tone(r.change)}`}>{signed(r.change)}</td>
        <td data-label="Tỷ trọng đầu kỳ" className="num">{formatRatio(r.weight, 1)}</td><td data-label="Đóng góp (điểm %)" className={`num ${tone(r.points)}`}>{points(r.points)}</td></tr>)}</tbody>
    </table>
  );
}

/** VN-Index khi bỏ nhóm Vingroup (26/12/2026): how much of the market's move a few very large tickers made. */
export function IndexWithout() {
  const [period, setPeriod] = useState<Period>("year");
  const [loaded, setLoaded] = useState<{ period: Period; view: WithoutView } | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<WithoutView>(`market/without-vingroup/${period}`).then((view) => { if (live) { setLoaded({ period, view }); setMessage(null); } },
      (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, [period]);
  const v = loaded?.period === period ? loaded.view : null;
  const line = (name: string, g: Group) => <tr key={name}><td data-label="Nhóm">{name}</td><td data-label="Tính theo vốn hóa" className={`num ${tone(g.change)}`}>{signed(g.change)}</td>
    <td data-label="Mã đứng giữa" className={`num ${tone(g.median)}`}>{signed(g.median)}</td><td data-label="Tăng / giảm" className="num">{g.up} / {g.down}</td></tr>;
  return (
    <section className="surface" aria-label="VN-Index khi bỏ nhóm Vingroup">
      <h2>VN-Index khi bỏ nhóm Vingroup</h2>
      <p className="caption">Mã càng lớn càng kéo chỉ số mạnh. Phần này cho thấy chỉ số nói đúng đến đâu về phần còn lại của sàn.</p>
      <div className="chips" role="radiogroup" aria-label="Khoảng thời gian">
        {PERIODS.map(([id, label]) => <button key={id} type="button" role="radio" aria-checked={period === id} className={`chip${period === id ? " on" : ""}`} onClick={() => setPeriod(id)}>{label}</button>)}
      </div>
      {message && <p className="errors" role="alert">{message}</p>}
      {!v && !message && <p className="muted fx-loading" role="status">Đang tính…</p>}
      {v?.reason && <p className="notice">{v.reason === "no_index" ? "Chưa có lịch sử VN-Index." : "Kho giá chưa có mã nào đủ giá và số cổ phiếu cho khoảng này."}</p>}
      {v && !v.reason && <>
        <p data-testid="iw-lead"><strong>{withoutLead(v)}</strong></p>
        <p>Từ {dmy(v.start)} đến {dmy(v.end)}{v.vnindex && <>, VN-Index thật <span className={tone(v.vnindex)}>{signed(v.vnindex)}</span></>}.</p>
        <table className="fv-table" aria-label="Mức đổi theo nhóm">
          <thead><tr><th>Nhóm</th><th className="num">Tính theo vốn hóa</th><th className="num">Mã đứng giữa</th><th className="num">Tăng / giảm</th></tr></thead>
          <tbody>{line("Cả sàn", v.all)}{v.without && line("Bỏ nhóm Vingroup", v.without)}{v.groups.map((g) => line(GROUP[g.group] ?? g.group, g))}</tbody>
        </table>
        <details><summary>Mã kéo lên và kéo xuống nhiều nhất</summary>
          {v.pulled_up.length > 0 && <Movers title="Kéo lên nhiều nhất" rows={v.pulled_up} />}
          {v.pulled_down.length > 0 && <Movers title="Kéo xuống nhiều nhất" rows={v.pulled_down} />}
        </details>
        <p className="caption">Tự tính từ giá đã điều chỉnh của từng mã nên gồm cả cổ tức, vì vậy lệch nhẹ so với VN-Index thật. Nhóm Vingroup: VIC, VHM, VRE, VPL. Xếp lớn nhỏ theo vốn hóa đầu kỳ. Khoảng thời
          gian dừng ở phiên mới nhất mà mọi mã đều đã có giá, thường là phiên gần nhất vì lượt 20:00 cộng thêm phiên mới cho mọi mã.
          {v.left_out > 0 && ` ${v.left_out} mã chưa có giá hoặc số cổ phiếu lúc đầu kỳ nên không tính.`}
          {v.older_shares > 0 && ` ${v.older_shares} mã chưa công bố số cổ phiếu của quý đó, dùng số của quý trước.`}
          {v.not_read > 0 && ` ${v.not_read} mã lâu chưa đọc được giá nên không tính.`}</p>
      </>}
    </section>
  );
}
