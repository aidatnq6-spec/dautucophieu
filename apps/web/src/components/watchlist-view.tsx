"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatRatio, formatVnd, formatDay } from "../lib/format";
import { HeldFilter, type HeldMode, heldMatch } from "./held-filter";
import { priceSource } from "./labels";

type Row = { ticker: string; groups: string[]; held: boolean; close: string | null; date: string | null;
  change_1d: string | null; change_20d: string | null; stale: boolean };
type Watchlist = { provenance: string; groups_as_of: string | null; group_dates?: Record<string, string>; kept?: string[];
  group_sources?: Record<string, { source: string; period: string | null; effective: string | null }>;
  vn100_review?: { vn30_changed_on: string; vn100_as_of: string } | null; rows: Row[] };
const dmy = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)}`;

/** Each group's date: VN30 from VNDirect on that day; VN100 from HOSE's notice (its period and effective day); a kept group on the
 * day it was last taken. */
export function groupsCaption(w: Pick<Watchlist, "groups_as_of" | "group_dates" | "kept" | "group_sources">): string | null {
  const dates = w.group_dates ?? {};
  const parts = Object.keys(dates).sort((a, b) => a.length - b.length || a.localeCompare(b)).map((g) => {
    const hose = w.group_sources?.[g];
    if (hose?.source === "hose") return `${g}: theo thông báo HOSE kỳ ${hose.period ?? "?"}, hiệu lực ${dmy(hose.effective ?? dates[g])}`;
    return (w.kept ?? []).includes(g)
      ? `${g}: danh sách lưu ngày ${dmy(dates[g])} (chưa đọc được thông báo của HOSE, giữ danh sách cũ)`
      : `${g}: theo VNDirect ngày ${dmy(dates[g])}`;
  });
  if (parts.length) return `Thành phần ${parts.join("; ")}.`;
  return w.groups_as_of ? `Thành phần VN30/VN100 theo nguồn ngày ${w.groups_as_of}.` : null;
}

const FILTERS = [{ id: "all", label: "Tất cả" }, { id: "VN30", label: "VN30" }, { id: "VN100", label: "VN100" }];
const SORTS = [{ id: "ticker", label: "Mã (A–Z)" }, { id: "change_1d", label: "Thay đổi trong phiên" }, { id: "change_20d", label: "Thay đổi 20 phiên" }] as const;
type SortId = (typeof SORTS)[number]["id"];

export function Change({ value }: { value: string | null }) {
  if (value === null) return <>—</>;
  const down = value.startsWith("-");
  return <span className={down ? "negative" : "positive"}>{down ? "" : "+"}{formatRatio(value, 2)}</span>;
}

export function WatchlistView() {
  const [data, setData] = useState<Watchlist | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState("all");
  const [held, setHeld] = useState<HeldMode>("all");
  const [sort, setSort] = useState<SortId>("ticker");
  useEffect(() => { api<Watchlist>("watchlist").then(setData, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const rows = useMemo(() => {
    const kept = (data?.rows ?? []).filter((r) => (filter === "all" || r.groups.includes(filter)) && heldMatch(r.held, held));
    if (sort === "ticker") return kept;
    // Strings from the API are fixed four-place ratios, so Number() is only used to order them; missing values go last.
    return [...kept].sort((a, b) => (b[sort] === null ? -1 : a[sort] === null ? 1 : Number(b[sort]) - Number(a[sort])));
  }, [data, filter, held, sort]);
  if (error) return <p className="errors" role="alert">{error}</p>;
  if (!data) return <p className="muted fx-loading" role="status">Đang tải…</p>;
  if (!data.rows.length) return <p className="muted">Chưa có mã nào trong data\market-symbols.txt.</p>;
  return (
    <section className="surface" aria-label="Giá các mã theo dõi">
      <h2>Danh sách theo dõi</h2>
      <p className="notice">Chỉ là dữ liệu giá ({priceSource(data.provenance)}), không phải khuyến nghị mua bán.
        Mã chỉ được nghiên cứu để mua khi có dữ liệu 10 năm đã kiểm chứng.</p>
      <div className="actions" role="radiogroup" aria-label="Lọc theo nhóm">
        {FILTERS.map((f) => <label key={f.id} className="choice"><input type="radio" name="filter" checked={filter === f.id} onChange={() => setFilter(f.id)} />{f.label}</label>)}
        <label className="field">Sắp xếp<select value={sort} onChange={(e) => setSort(e.target.value as SortId)}>
          {SORTS.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}</select></label>
      </div>
      <HeldFilter mode={held} onChange={setHeld} />
      {rows.length === 0 ? <p className="muted">Không có mã nào khớp bộ lọc.</p> : <div className="tablewrap">
        <table className="wl-table" aria-label="Danh sách theo dõi">
          <thead><tr><th>Mã</th><th>Nhóm</th><th className="num">Giá đóng cửa (đ/cp)</th><th className="num">Trong phiên</th><th className="num">20 phiên</th></tr></thead>
          <tbody>{rows.map((r) => (
            <tr key={r.ticker}>
              <td><Link href={`/research/${r.ticker}`}><strong>{r.ticker}</strong></Link>{r.held && <> <span className="pill good">Đang nắm</span></>}</td>
              <td>{r.groups.join(", ") || "—"}</td>
              <td className="num">{r.close ? <>{formatVnd(r.close, { unit: false })} <span className="caption">({formatDay(r.date)}{r.stale ? ", giá cũ" : ""})</span></> : "Chưa có giá"}</td>
              <td className="num"><Change value={r.change_1d} /></td>
              <td className="num"><Change value={r.change_20d} /></td>
            </tr>))}
          </tbody>
        </table>
      </div>}
      {data.vn100_review && <p className="notice" role="note" data-testid="vn100-review">VN30 đổi thành phần ngày {dmy(data.vn100_review.vn30_changed_on)} (HOSE vừa
        xét lại rổ): danh sách VN100 lưu ngày {dmy(data.vn100_review.vn100_as_of)} có thể đã cũ. Hãy nhắn để cập nhật VN100 theo thông báo của HOSE.</p>}
      {groupsCaption(data) && <p className="caption" data-testid="groups-caption">{groupsCaption(data)}</p>}
    </section>
  );
}
