"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";

type Part = { id: string; direction: string | null; latest: { date: string; value: string }; from: string; change: string; short_history: boolean; stale: boolean; span_days?: number; long_span?: boolean };
type Node = { id: string; direction: string | null; effect: "pressure" | "support" | "neutral" | "missing"; latest: { date: string; value: string } | null;
  from?: string | null; change?: string | null; short_history?: boolean; span_days?: number; long_span?: boolean; stale: boolean; sessions?: number; parts?: Part[];
  omo?: { date: string; inject: string; absorb: string; net: string | null } | null };
type Chain = { nodes: Node[]; pressure: string[]; support: string[]; missing: string[]; rate_sensitive?: { symbol: string; sector: string }[] | null;
  cash_rich?: { symbol: string; net_cash_to_cap: string; quarter: string }[] };

const NAME: Record<string, string> = { oil: "Giá dầu (WTI)", fuel: "Giá xăng trong nước (E10 RON95-III)", inflation: "Lạm phát Việt Nam", liquidity: "Thanh khoản và chênh lệch VND–USD",
  rates: "Lãi suất Việt Nam", foreign: "Khối ngoại", vnindex: "VN-Index" };
const SHORT: Record<string, string> = { oil: "giá dầu", fuel: "giá xăng", inflation: "lạm phát", liquidity: "chênh lệch lãi suất VND–USD", rates: "lãi suất",
  foreign: "khối ngoại", vnindex: "VN-Index" };
const RATE_NAME: Record<string, string> = { vn_interbank_on: "Liên ngân hàng qua đêm", vn10y: "TPCP 10 năm" };
const MOVE: Record<string, string> = { up: "Tăng", down: "Giảm", flat: "Đi ngang", buy: "Mua ròng", sell: "Bán ròng" };
const EFFECT: Record<string, [string, string]> = { pressure: ["tạo áp lực", "bad"], support: ["hỗ trợ", "good"], neutral: ["trung tính", ""],
  missing: ["chưa có số", "warn"] };

const day = (iso: string) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;
const num = (v: string | number, digits = 2) => Number(v).toLocaleString("vi-VN", { maximumFractionDigits: digits });
const signed = (v: string, digits = 2) => `${Number(v) > 0 ? "+" : Number(v) < 0 ? "−" : ""}${num(Math.abs(Number(v)), digits)}`;
/** The base of a link's move; one further back than 45 days is said with its distance (owner, 21/12/2026). */
export const since = (n: { from: string; short_history?: boolean; span_days?: number; long_span?: boolean }) =>
  n.short_history ? `chỉ có số từ ${day(n.from)}` : n.long_span ? `so với ${day(n.from)}, cách ${n.span_days} ngày` : `so với ${day(n.from)}`;

function Omo({ o }: { o: NonNullable<Node["omo"]> }) {
  return <p className="caption">Thị trường mở {day(o.date)}: bơm {num(o.inject, 0)} tỷ đ{Number(o.absorb) > 0 ? `, hút ${num(o.absorb, 0)} tỷ đ` : ""}
    {o.net !== null ? ` (ròng ${signed(o.net, 0)} tỷ đ)` : ""}</p>;
}

function Figure({ n }: { n: Node }) {
  if (n.effect === "missing") return <><p className="muted">Chưa có số liệu{(n.id === "inflation" || n.id === "fuel") && <>, nhập tay ở <Link href="/macro#tong-quan">bảng Chỉ số vĩ mô</Link></>}.</p>
    {n.omo && <Omo o={n.omo} />}</>;
  const l = n.latest;
  switch (n.id) {
    case "fuel":
      return <p><strong>{num(l!.value, 0)} đ/lít</strong> <span className="caption">giá trần kỳ {day(l!.date)}
        {n.change != null ? ` (${signed(String(Number(n.change) * 100), 1)}% ${since({ ...n, from: n.from! })})` : ""}</span></p>;
    case "oil": case "vnindex":
      return <p><strong>{num(l!.value)}{n.id === "oil" ? " USD/thùng" : " điểm"}</strong>
        <span className="caption"> ({signed(String(Number(n.change) * 100), 1)}% {since({ ...n, from: n.from! })})</span></p>;
    case "inflation":
      return <p><strong>{num(l!.value)}%</strong> <span className="caption">so cùng kỳ, tháng {l!.date.slice(5, 7)}/{l!.date.slice(0, 4)}
        {n.change !== null && n.change !== undefined ? ` (${signed(n.change)} điểm % so với tháng trước)` : ""}</span></p>;
    case "liquidity":
      return <><p><strong>{signed(l!.value)} điểm %</strong> <span className="caption">VND qua đêm − USD qua đêm
        {n.change ? ` (${signed(n.change)} điểm % ${since({ ...n, from: n.from! })})` : ""}</span></p>{n.omo && <Omo o={n.omo} />}</>;
    case "foreign":
      return <p><strong>{n.direction === "sell" ? "Bán" : "Mua"} ròng {num(Math.abs(Number(l!.value)), 0)} tỷ đ</strong>
        <span className="caption"> ({n.sessions} phiên từ {day(n.from!)})</span></p>;
    default:
      return <ul className="chain-parts">{n.parts!.map((p) => <li key={p.id}>{RATE_NAME[p.id] ?? p.id} <strong>{num(p.latest.value)}%</strong>
        <span className="caption"> ({signed(p.change)} điểm % {since(p)})</span></li>)}</ul>;
  }
}

/** Oil → inflation → rates → foreign flows → VN-Index: each link's direction over about a month and whether it weighs on stocks. */
export function MacroChain() {
  const [c, setC] = useState<Chain | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api<Chain>("macro/chain").then(setC, (e) => setError(e instanceof ApiError ? e.failure.message : "Lỗi tải.")); }, []);
  const list = (ids: string[]) => ids.map((i) => SHORT[i]).join(", ");
  return (
    <section className="surface" aria-label="Chuỗi tác động vĩ mô">
      <h2>Chuỗi tác động vĩ mô</h2>
      <p className="caption">Giá dầu đi vào giá xăng trong nước rồi đẩy lạm phát, lạm phát kéo lãi suất; thanh khoản dồi dào và chênh lệch lãi suất VND–USD dương cho lãi suất dư địa giảm;
        lãi suất ảnh hưởng dòng vốn ngoại, rồi đến VN-Index. Mỗi ô so số mới nhất với khoảng
        1 tháng trước; đỏ là đang tạo áp lực lên cổ phiếu, xanh là đang hỗ trợ. Chỉ mô tả dữ liệu, không phải khuyến nghị.</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!c && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {c && <>
        <ol className="chain" aria-label="Các mắt xích, từ giá dầu đến VN-Index">
          {c.nodes.map((n) => {
            const [word, tone] = EFFECT[n.effect];
            return (
              <li key={n.id} data-testid={`chain-${n.id}`} className={`chain-node chain-${n.effect}`}>
                <div className="chain-head"><strong>{NAME[n.id]}</strong><span className={`pill ${tone}`}>{word}</span></div>
                {n.direction && n.effect !== "missing" && <p className="chain-move">{MOVE[n.direction]}</p>}
                <Figure n={n} />
                {n.stale && n.latest && <p className="caption">Số cũ: ngày {day(n.latest.date)}</p>}
              </li>
            );
          })}
        </ol>
        <p data-testid="chain-summary">
          {c.pressure.length > 0 && <><strong>Đang tạo áp lực:</strong> {list(c.pressure)}. </>}
          {c.support.length > 0 && <><strong>Đang hỗ trợ:</strong> {list(c.support)}. </>}
          {c.missing.length > 0 && <><strong>Chưa có số:</strong> {list(c.missing)}.</>}
          {c.pressure.length + c.support.length + c.missing.length === 0 && "Các mắt xích đều đi ngang."}
        </p>
        {c.rate_sensitive && c.rate_sensitive.length > 0 && <p data-testid="chain-held">
          <strong>Mã bạn đang nắm nhạy với lãi suất</strong> (ngân hàng, bất động sản, chứng khoán):{" "}
          {c.rate_sensitive.map((h) => `${h.symbol} (${h.sector.toLowerCase()})`).join(", ")}.</p>}
        {c.cash_rich && c.cash_rich.length > 0 && <p data-testid="chain-cash-rich">
          <strong>Hưởng lợi khi lãi suất tăng</strong> (tiền ròng từ 20% vốn hóa, thu lãi tiền gửi nhiều hơn):{" "}
          {c.cash_rich.map((r) => `${r.symbol} (${Math.round(Number(r.net_cash_to_cap) * 100)}%)`).join(", ")}. <Link href="/sectors#kho-tien">Xem kho tiền</Link></p>}
      </>}
    </section>
  );
}
