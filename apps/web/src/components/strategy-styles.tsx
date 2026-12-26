"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal } from "../lib/format";

type Fall = { deepest: string; peak: string; trough: string; now: string } | null;
type Record_ = { since: string | null; falls: Record<string, Fall> };
type FundYear = { year: number; index: string | null; funds: Record<string, string | null> };
type OwnYear = FundYear & { from: string; to: string; own: string };
export type Fit = { rows: { id: string; text: string; profiles: string[] }[]; votes: Record<string, number>; known: number; profiles: string[]; strategies: number[]; target: [number, number] | null };
type Check = { id: string; status: "ok" | "mismatch" | "unknown" | "info"; text: string };
export type Own = { strategy: number | null; traits: { id: string; text: string; points: number[] }[]; unknown: string[]; unpriced: string[] };
type View = { funds: Record_ & { years: FundYear[]; left_out: Record<string, string[]> }; against: Record_ & { years: OwnYear[] }; own: Own; fit: Fit; checks: Check[] };

/** The lesson's six: name, how it is done, who it names. The sixth is told, never matched. */
export const STYLES: Record<number, [string, string, string]> = {
  1: ["Cổ phiếu tăng trưởng vừa và nhỏ", "Chọn từng công ty từ dưới lên, chấp nhận giá biến động.", "Quỹ VESAF"],
  2: ["Năng động theo kịch bản thị trường", "Chủ động tăng, giảm tỷ trọng cổ phiếu; vòng quay từ 85% một năm.", "Quỹ DCDS"],
  3: ["Cổ phiếu đầu ngành, tái cấu trúc linh hoạt", "Mã lớn ở nhiều ngành; vòng quay khoảng 17% đến 50% một năm.", "VOF, VSAP: Fmarket không có giá"],
  4: ["Chuyên một, hai ngành", "Dồn vốn vào ngành mình hiểu sâu; rủi ro rất lớn nếu không có chuyên môn.", "VMIP: Fmarket không có giá"],
  5: ["Cân bằng", "Chia giữa cổ phiếu, trái phiếu, tiền gửi; bài kỳ vọng 10% đến 12% một năm.", "Quỹ VIBF"],
  6: ["Đặc biệt (bán khống, kinh doanh chênh lệch giá)", "Cần công cụ và quy mô của tổ chức; ứng dụng không đối chiếu.", "Bridgewater"],
};
const NAMES: Record<string, string> = { own: "Danh mục của bạn", DCDS: "DCDS (chiến lược 2)", VESAF: "VESAF (chiến lược 1)", VIBF: "VIBF (chiến lược 5)", index: "VN-Index (chưa gồm cổ tức)" };
const ORDER = ["own", "DCDS", "VESAF", "VIBF", "index"];
const UNKNOWN: Record<string, string> = { stocks: "cổ phiếu đang nắm", sectors: "ngành của mọi mã", mix: "tỷ trọng cổ phiếu", turnover: "vòng quay đủ một năm", size: "cỡ công ty" };
const FACT: Record<string, string> = { age: "Tuổi", risk: "Khẩu vị rủi ro", saving: "Tỷ lệ tích lũy", experience: "Kinh nghiệm", time: "Thời gian cho thị trường" };
const CHECK = { ok: ["Khớp", "good"], mismatch: ["Lệch", "bad"], unknown: ["Chưa rõ", ""], info: ["Số liệu", ""] } as const;
const dmy = (iso: string) => iso.split("-").reverse().join("/");
/** Rounded half up; formatRatio cuts, which would show a 42,09% fall as 42,0%. The figures come with four decimals, so two after the shift lose nothing. */
export const percent = (v: string) => `${formatDecimal((Number(v) * 100).toFixed(2), 1)}%`;
const signed = (v: string | null) => v === null ? "—" : `${Number(v) > 0 ? "+" : ""}${percent(v)}`;

export function ownText(own: Own): string {
  if (own.unknown.includes("stocks")) return own.unpriced.length ? "Cổ phiếu đang nắm chưa có giá nên chưa đối chiếu được." : "Bạn chưa nắm cổ phiếu nào nên chưa đối chiếu được.";
  const open = own.unknown.length ? ` Chưa biết ${own.unknown.map((k) => UNKNOWN[k]).join(", ")} nên kết quả có thể đổi.` : "";
  return own.strategy === null ? `Chưa kết luận được bạn đang làm giống chiến lược nào.${open.replace(" nên kết quả có thể đổi", "")}` : `Việc bạn đang làm giống nhất chiến lược ${own.strategy}: ${STYLES[own.strategy][0].toLowerCase()}.${open}`;
}

export function fitText(fit: Fit): string {
  if (fit.profiles.length === 0) return "Chưa có dữ kiện nào để đối chiếu với bảng nguồn lực của bài.";
  const of = `${fit.votes[fit.profiles[0]]}/${fit.known} dữ kiện đã có`;
  if (fit.profiles.length > 1) return `Nguồn lực của bạn nằm giữa nhà đầu tư ${fit.profiles.join(" và ")} của bài (mỗi bên khớp ${of}), nên chưa nghiêng hẳn về chiến lược nào.`;
  return `Nguồn lực của bạn gần nhà đầu tư ${fit.profiles[0]} của bài nhất (khớp ${of}): bài ưu tiên chiến lược ${fit.strategies.join(" hoặc ")}, lời kỳ vọng ${fit.target![0]}% đến ${fit.target![1]}% một năm.`;
}

function Falls({ record, name }: { record: Record_; name: string }) {
  const rows = ORDER.filter((k) => record.falls[k]);
  if (!record.since || rows.length === 0) return null;
  return (
    <table className="fv-table" aria-label={name}><thead><tr><th>Từ {dmy(record.since)}</th><th className="num">Giảm sâu nhất từ đỉnh</th><th>Từ đỉnh đến đáy</th><th className="num">Hiện dưới đỉnh</th></tr></thead>
      <tbody>{rows.map((k) => { const f = record.falls[k]!; return <tr key={k}><td data-label={`Từ ${dmy(record.since!)}`}>{NAMES[k]}</td><td data-label="Giảm sâu nhất từ đỉnh" className="num">{percent(f.deepest)}</td>
        <td data-label="Từ đỉnh đến đáy">{Number(f.deepest) ? `${dmy(f.peak)} đến ${dmy(f.trough)}` : "chưa giảm"}</td><td data-label="Hiện dưới đỉnh" className="num">{percent(f.now)}</td></tr>; })}</tbody></table>
  );
}

/** Sáu chiến lược của bài (My Portfolio buổi 3): what the funds that follow them earned and lost, and which one the owner's books and resources are nearest to. */
export function StrategyStyles() {
  const [view, setView] = useState<View | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("process/styles").then((v) => { if (live) setView(v); }, (e) => { if (live) setMessage(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const codes = view ? ["DCDS", "VESAF", "VIBF"].filter((c) => c in view.funds.falls) : [];
  return (
    <section className="surface" aria-label="Sáu chiến lược của bài">
      <h2>Sáu chiến lược của bài</h2>
      <p className="caption">Theo My Portfolio buổi 3: việc bạn đang làm giống chiến lược nào, nguồn lực của bạn hợp chiến lược nào, và các quỹ thật theo từng chiến lược đã lời lỗ ra sao.</p>
      {message && <p className="errors" role="alert">{message}</p>}
      {!view && !message && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && <>
        <p data-testid="ss-own"><strong>{ownText(view.own)}</strong></p>
        {view.own.traits.length > 0 && <ul className="bm-list" aria-label="Dấu hiệu trong sổ">{view.own.traits.map((t) => <li key={t.id}>{t.text}{t.points.length > 0 && ` Hợp chiến lược ${t.points.join(", ")}.`}</li>)}</ul>}
        <p data-testid="ss-fit"><strong>{fitText(view.fit)}</strong></p>
        <ul className="bm-list" aria-label="Nguồn lực">{view.fit.rows.map((r) => <li key={r.id}>{FACT[r.id]}: {r.text}{r.profiles.length > 0 && ` (nhà đầu tư ${r.profiles.join(", ")})`}</li>)}</ul>
        {view.checks.length > 0 && <ul className="co-list" aria-label="Đối chiếu chiến lược đã ghi">{view.checks.map((c) => <li key={c.id}><div className="row"><span className={`pill ${CHECK[c.status][1]}`}>{CHECK[c.status][0]}</span><span>{c.text}</span></div></li>)}</ul>}
        <details><summary>Sáu chiến lược là gì</summary><ul className="bm-list">{Object.entries(STYLES).map(([id, [name, how, who]]) => <li key={id}><strong>{id}. {name}.</strong> {how} <span className="muted">{who}.</span></li>)}</ul></details>
        {codes.length === 0 ? <p className="notice">Chưa có giá các quỹ đại diện; lượt 20:00 sẽ tải từ Fmarket.</p> : <>
          {view.against.years.length > 0 && <><h3>Bạn và các quỹ, cùng những ngày đó</h3>
            <table className="fv-table" aria-label="Bạn so với các quỹ đại diện"><thead><tr><th>Thời gian</th><th className="num">Bạn</th>{codes.map((c) => <th key={c} className="num">{c}</th>)}<th className="num">VN-Index</th></tr></thead>
              <tbody>{view.against.years.map((y) => <tr key={y.year}><td data-label="Thời gian">{dmy(y.from)} đến {dmy(y.to)}</td><td data-label="Bạn" className="num"><strong>{signed(y.own)}</strong></td>
                {codes.map((c) => <td key={c} data-label={c} className="num">{signed(y.funds[c])}</td>)}<td data-label="VN-Index" className="num">{signed(y.index)}</td></tr>)}</tbody></table>
            <Falls record={view.against} name="Mức giảm sâu nhất trong thời gian của bạn" /></>}
          <h3>Các quỹ qua từng năm</h3>
          <table className="fv-table" aria-label="Các quỹ qua từng năm"><thead><tr><th>Năm</th>{codes.map((c) => <th key={c} className="num">{c}</th>)}<th className="num">VN-Index</th></tr></thead>
            <tbody>{view.funds.years.map((y) => <tr key={y.year}><td data-label="Năm">{y.year}</td>{codes.map((c) => <td key={c} data-label={c} className="num">{signed(y.funds[c])}</td>)}<td data-label="VN-Index" className="num">{signed(y.index)}</td></tr>)}</tbody></table>
          <Falls record={view.funds} name="Mức giảm sâu nhất của các quỹ" />
          {Object.entries(view.funds.left_out).map(([c, days]) => <p key={c} className="caption">{c}: bỏ giá ngày {days.map(dmy).join(", ")} vì nguồn ghi giá nhảy quá 15% rồi quay về ngay.</p>)}
        </>}
        <p className="caption">Giá quỹ từ Fmarket, sau phí quản lý; chưa trừ phí mua bán và thuế. Kết quả của một quỹ là của quỹ đó, không phải của mọi người theo cùng chiến lược. Mốc vòng quay 85% là của buổi 3; mục Chiến lược đã
          chọn ở trên vẫn dùng mốc 200% của buổi 1. Ranh giới cân bằng là nửa đường giữa tỷ trọng cổ phiếu của VIBF và của quỹ cổ phiếu thấp nhất; mã VN30 từ nửa danh mục trở lên thì tính là cỡ lớn (cách chia của ứng dụng).
          Quỹ bạn giữ được tính phần cổ phiếu theo cơ cấu quỹ công bố. Đối chiếu, không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
