"use client";
import { useEffect, useState } from "react";
import { ApiError, api } from "../lib/api";
import { formatDecimal, formatVnd, percent } from "../lib/format";

type Run = { from: string; to: string; sessions: number; low: string; high: string; last: string; sideways: boolean };
type Turnover = { from: string; to: string; bought: string; sold: string; average: string; share: string; status: "under" | "within" | "over"; cost: string; orders: number; opening: boolean };
export type View = { run: Run | null; turnover: Turnover | null };
const NEEDED = 60;
const dmy = (iso: string) => iso.split("-").reverse().join("/");

export function runText(r: Run): string {
  const band = `VN-Index nằm giữa ${formatDecimal(r.low, 0)} và ${formatDecimal(r.high, 0)} điểm suốt ${r.sessions} phiên, từ ${dmy(r.from)}`;
  return r.sideways ? `Thị trường đang đi ngang: ${band}.` : `Chưa phải đi ngang: ${band}, chưa đủ ${NEEDED} phiên trong biên độ 10%.`;
}

export function turnoverText(t: Turnover, sideways: boolean): string {
  const said = t.orders === 0 ? "Bạn không mua bán lần nào trong đoạn này." : `Trong đoạn này bạn đã xoay ${percent(t.share)} danh mục qua ${t.orders} lần khớp, trả ${formatVnd(t.cost)} phí và thuế.`;
  if (!sideways) return said;
  const mark = { under: "dưới mức 5–10% của bài, đúng tinh thần ngồi yên", within: "trong mức 5–10% của bài", over: "vượt mức 5–10% của bài cho lúc thị trường đi ngang" }[t.status];
  return `${said} Như vậy là ${mark}.`;
}

/** Ngồi yên khi thị trường đi ngang (My Portfolio buổi 6). */
export function Sideways() {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("process/sideways").then((v) => { if (live) setView(v); }, (e) => { if (live) setError(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  const t = view?.turnover;
  return (
    <section className="surface" aria-label="Ngồi yên khi thị trường đi ngang">
      <h2>Ngồi yên khi thị trường đi ngang</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!view && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && !view.run && <p className="notice">Chưa có giá VN-Index trong kho.</p>}
      {view?.run && <>
        <p data-testid="sw-run"><strong>{runText(view.run)}</strong></p>
        {t ? <p data-testid="sw-turn" className={view.run.sideways && t.status === "over" ? "notice" : undefined}>{turnoverText(t, view.run.sideways)}</p> : <p className="muted">Sổ chưa có phiên nào tính được giá trị trong đoạn này.</p>}
        {t && t.orders > 0 && <p>Mua {formatVnd(t.bought)}, bán {formatVnd(t.sold)}, danh mục bình quân {formatVnd(t.average)}.</p>}
        {t?.opening && t.orders > 0 && <p className="caption">Sổ của bạn bắt đầu trong đoạn này, nên số trên gồm cả các lần mua để lập danh mục.</p>}
        <p className="caption">Bài khuyên lúc đi ngang chỉ đổi 5–10% danh mục: chốt bớt mã đã vượt định giá, bỏ mã có rủi ro riêng, hoặc bớt beta. Đi ngang là khi giá đóng cửa cao nhất không quá 10% so với thấp nhất trong ít nhất 60 phiên;
          hai số này do ứng dụng đặt, bài không ghi. Phần đã xoay là trung bình của mua và bán chia giá trị bình quân cả tiền mặt. Đối chiếu, không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
