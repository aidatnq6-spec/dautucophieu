"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDay, shortWhen } from "../lib/format";

type Price = { id: string; label: string; unit: string; before: { date: string; value: string } | null; value: string | null; at: string | null; live: boolean;
  change_pct: string | null; reason: string | null };
type Kind = { label: string; papers: number };
type Headline = { title: string; url: string; source: string; published: string; kinds: Kind[] };
type Measure = { n: number; excess: string; above: number; clear: boolean } | null;
type Way = { shocks: number; rows: { id: string; week: Measure; month: Measure }[]; };
type OilGroup = { month: string; to: string; up: Way; down: Way; others: { tests: number; beyond: number; as_many: string | null } };
type Data = { oil_group: OilGroup | null; read_at: string | null; late: boolean; unread: string[]; prices: Price[]; headlines: Headline[] };

const FIRST = 8;
const RELOAD_MS = 5 * 60_000;
const number = (v: string) => Number(v).toLocaleString("vi-VN", { maximumFractionDigits: 2 });

export function priceMove(p: Price): string {
  if (p.change_pct === null) return p.reason ?? "—";
  const pct = Number(p.change_pct) * 100;
  return `${pct > 0 ? "+" : pct < 0 ? "−" : ""}${Math.abs(pct).toLocaleString("vi-VN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`;
}

export const kindText = (k: Kind) => `${k.label} · ${k.papers > 1 ? `${k.papers} báo` : "mới 1 báo"}`;

export function readText(readAt: string | null, late: boolean, unread: string[]): string {
  if (readAt === null) return "Chưa đọc tin lần nào: tác vụ InvestmentAgent-WarNews chưa chạy.";
  return `Đọc tin lần cuối ${shortWhen(readAt)}${late ? ", đã quá 30 phút: tin mới hơn có thể chưa có ở đây" : ""}.${unread.length ? ` Không đọc được: ${unread.join(", ")}.` : ""}`;
}

export function measureText(m: Measure): string {
  if (!m) return "dưới 8 lần, không tính";
  const v = Number(m.excess) * 100;
  return `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toLocaleString("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} điểm %`;
}

export function othersText({ tests, beyond, as_many }: OilGroup["others"]): string {
  if (!tests || as_many === null) return "Các ngành khác: chưa đủ số lần để đo.";
  const share = Number(as_many);
  const counts = `Các ngành khác: ${beyond} trong ${tests} phép đo ở mức "rõ". Dời ngày sốc ngẫu nhiên thì ${(share * 100).toLocaleString("vi-VN", { maximumFractionDigits: 0 })}% trường hợp cũng có từ ngần ấy`;
  return share >= 0.05 ? `${counts}, nên chưa đủ để nói ngành nào khác phản ứng riêng với dầu.` : `${counts}: nhiều hơn may rủi, cần đo riêng từng ngành.`;
}

function OilWay({ way, title }: { way: Way; title: string }) {
  return <><h4>{title} ({way.shocks} lần)</h4><div className="tablewrap"><table className="fv-table" aria-label={title}>
    <thead><tr><th scope="col">Mã</th><th scope="col" className="num">Tuần dầu chạy</th><th scope="col" className="num">Đến khoảng 20 phiên sau</th></tr></thead>
    <tbody>{way.rows.map((r) => <tr key={r.id}><th scope="row">{r.id === "sector" ? "Ngành Dầu khí" : r.id}</th>
      {[r.week, r.month].map((m, i) => <td key={i} className="num" style={{ whiteSpace: "normal" }}>{m?.clear ? <strong>{measureText(m)}</strong> : <span className="muted">{measureText(m)}</span>}
        {m && <><br /><span className="caption">{m.clear ? "rõ" : "chưa rõ"}, hơn sàn {m.above}/{m.n} lần</span></>}</td>)}</tr>)}</tbody>
  </table></div></>;
}

function OilGroupPart({ group }: { group: OilGroup | null }) {
  return <><h3>Nhóm dầu khí khi dầu biến động mạnh</h3>
    {!group ? <p className="muted">Chưa tính: lượt 08:30 tính mỗi tháng một lần.</p> : <>
      <p className="caption">Mức chênh so với mức giữa của cả sàn HOSE, đã trừ mức chênh ngày thường, khi Brent đổi từ 10% trong 5 phiên. Số đến {formatDay(group.to)}.</p>
      <OilWay way={group.up} title="Dầu tăng mạnh" /><OilWay way={group.down} title="Dầu giảm mạnh" />
      <p>{othersText(group.others)}</p>
      <p className="caption">&quot;Rõ&quot;: dời cả loạt ngày sốc sang ngày khác thì dưới 5% trường hợp cho mức chênh lớn như vậy. Phản ứng xảy ra cùng lúc dầu chạy, nên khi nhận tin thì một phần đã qua.
        Tính mọi cú sốc dầu từ 2012, không riêng chiến tranh; không có mã đã hủy niêm yết. Không phải dự báo hay khuyến nghị.</p></>}</>;
}

/** Chiến sự (02/01/2027): sorted headlines beside prices against their last figure before 01/01/2027; reloads every five minutes while open. */
export function WarBoard() {
  const [d, setD] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [all, setAll] = useState(false);
  useEffect(() => {
    const load = () => api<Data>("macro/war").then((v) => { setD(v); setError(null); }, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải."));
    void load();
    const timer = setInterval(load, RELOAD_MS);
    return () => clearInterval(timer);
  }, []);
  return (
    <section id="chien-su" className="surface" aria-label="Chiến sự Trung Đông">
      <h2>Chiến sự Trung Đông</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!d && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {d && <>
        <h3>Giá so với trước 01/01/2027</h3>
        <div className="tablewrap"><table className="fv-table" aria-label="Giá so với trước 01/01/2027">
          <thead><tr><th scope="col">Giá</th><th scope="col" className="num">Trước đó</th><th scope="col" className="num">Mới nhất</th><th scope="col" className="num">Thay đổi</th></tr></thead>
          <tbody>{d.prices.map((p) => <tr key={p.id}><th scope="row">{p.label}<br /><span className="caption">{p.unit}</span></th>
            <td className="num">{p.before ? <>{number(p.before.value)}<br /><span className="caption">{formatDay(p.before.date)}</span></> : "—"}</td>
            <td className="num">{p.value !== null && p.at ? <>{number(p.value)}<br /><span className="caption">{shortWhen(p.at)}</span></> : "—"}</td>
            <td className="num" style={{ whiteSpace: "normal" }}>{p.change_pct === null ? <span className="muted">{priceMove(p)}</span> : <strong>{priceMove(p)}</strong>}</td></tr>)}</tbody>
        </table></div>
        <p className="caption">Dầu là giá cuối OilPrice ghi được trong ngày, đọc ba lượt một ngày, không phải giá thanh toán chính thức; dầu đã tăng mạnh ngay ngày 31/12 nên
          mốc có thể đã gồm một phần. Chênh lệch giá không chứng minh chiến sự là nguyên nhân.</p>
        <OilGroupPart group={d.oil_group} />
        <h3>Dòng thời gian</h3>
        <p className="caption">{readText(d.read_at, d.late, d.unread)}</p>
        {d.headlines.length === 0 ? d.read_at && <p className="muted">Chưa có tiêu đề nào thuộc các loại được theo dõi.</p>
          : <ul className="co-list" aria-label="Tin chiến sự, mới nhất trước">{(all ? d.headlines : d.headlines.slice(0, FIRST)).map((h) => <li key={h.url}>
            <span className="caption">{shortWhen(h.published)} · {h.source}</span>
            <a href={h.url} target="_blank" rel="noopener noreferrer">{h.title}</a>
            <span className="row">{h.kinds.map((k) => <span key={k.label} className={`pill${k.papers > 1 ? " warn" : ""}`}>{kindText(k)}</span>)}</span></li>)}</ul>}
        {d.headlines.length > FIRST && <button type="button" className="btn" aria-expanded={all} onClick={() => setAll(!all)}>{all ? "Thu gọn" : `Xem cả ${d.headlines.length} tin`}</button>}
        <p className="caption">Lọc theo từ khóa trong tiêu đề của BBC, France 24, NPR, Tuổi Trẻ, Thanh Niên. Số báo đếm trong 6 giờ trước và sau; các báo có thể cùng dẫn một hãng tin.</p>
      </>}
    </section>
  );
}
