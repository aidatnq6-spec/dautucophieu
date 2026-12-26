"use client";
import { type FormEvent, useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatDecimal, parseMoneyInput, percent } from "../lib/format";

type Account = { date: string; peak: string; change: string; index: string; market_part: string | null; own_part: string | null; beta: string | null; hit: boolean; room: string; sessions: number };
type Past = { since: string | null; count: number; judged: number; higher: number; median: string | null; worst: string | null; rows: { date: string; after: string | null; lowest: string }[] };
export type View = { version: number; limit: string; account: Account | null; index: Past };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const signed = (v: string) => `${Number(v) > 0 ? "+" : ""}${percent(v)}`;
const limitText = (v: string) => `${formatDecimal(v, Number.isInteger(Number(v)) ? 0 : 1)}%`;

export function standText(v: View): string {
  const a = v.account!;
  if (Number(a.change) === 0) return `Cả danh mục đang ở mức cao nhất từ khi có sổ (${dmy(a.date)}).`;
  return `Cả danh mục đang thấp hơn đỉnh ngày ${dmy(a.peak)} ${percent(a.change.replace("-", ""))}; ${a.hit ? `đã qua ngưỡng ${limitText(v.limit)}` : `còn ${percent(a.room).replace("%", " điểm phần trăm")} nữa mới tới ngưỡng ${limitText(v.limit)}`}.`;
}

export function splitText(a: Account): string | null {
  if (Number(a.change) === 0) return null;
  if (a.market_part === null) return `VN-Index cùng thời gian ${signed(a.index)}. Chưa đủ beta các mã nên chưa tách được phần do thị trường.`;
  return `VN-Index cùng thời gian ${signed(a.index)}. Với beta cả tài khoản hiện nay ${formatDecimal(a.beta!, 2)}, thị trường giải thích ${signed(a.market_part)}; phần còn lại ${signed(a.own_part!)} do mã bạn chọn và các lần mua bán.`;
}

export function pastText(v: View): string {
  const p = v.index;
  return p.judged === 0 ? "Kho chưa có lần giảm nào như vậy để so." : `Từ ${dmy(p.since!)}, VN-Index giảm ${limitText(v.limit)} từ đỉnh một năm ${p.judged} lần có đủ 120 phiên sau đó: cao hơn ở ${p.higher} lần, trung vị ${signed(p.median!)}, lần xấu nhất ${signed(p.worst!)}.`;
}

/** Ngưỡng giảm của cả danh mục (My Portfolio buổi 6). */
export function FallWatch() {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [typed, setTyped] = useState<string | null>(null);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  useEffect(() => {
    let live = true;
    api<View>("portfolio-links/fall").then((v) => { if (live) setView(v); }, (e) => { if (live) setError(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  async function submit(e: FormEvent) {
    e.preventDefault();
    const limit = parseMoneyInput(typed ?? view!.limit.replace(".", ","));
    if (limit === null || Number(limit) < 5 || Number(limit) > 60) return setNote({ ok: false, text: "Ngưỡng từ 5% đến 60%." });
    try {
      setView(await api<View>("portfolio-links/fall", { method: "PUT", body: { limit, expected_version: view!.version, request_id: requestId() } }));
      setTyped(null); setNote({ ok: true, text: "Đã lưu ngưỡng." });
    } catch (x) { setNote({ ok: false, text: x instanceof ApiError ? x.failure.message : "Chưa lưu được." }); }
  }
  const split = view?.account && splitText(view.account);
  return (
    <section className="surface" aria-label="Ngưỡng giảm của cả danh mục">
      <h2>Ngưỡng giảm của cả danh mục</h2>
      {error && <p className="errors" role="alert">{error}</p>}
      {!view && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && <>
        {view.account ? <><p data-testid="fw-now" className={view.account.hit ? "notice" : undefined}><strong>{standText(view)}</strong></p>{split && <p data-testid="fw-split">{split}</p>}</> : <p className="notice">Sổ chưa có phiên nào tính được giá trị cả danh mục.</p>}
        <form className="formgrid" aria-label="Đặt ngưỡng giảm" onSubmit={(e) => void submit(e)}>
          <label className="field">Ngưỡng giảm từ đỉnh (%)<input aria-label="Ngưỡng giảm từ đỉnh (%)" inputMode="decimal" value={typed ?? view.limit.replace(".", ",")} onChange={(e) => { setTyped(e.target.value); setNote(null); }} /></label>
          <button type="submit" className="btn">Lưu ngưỡng</button>
        </form>
        {note && <p className={note.ok ? "caption" : "errors"} role={note.ok ? "status" : "alert"}>{note.text}</p>}
        <h3>Sau những lần giảm như vậy</h3>
        <p data-testid="fw-past">{pastText(view)}</p>
        {view.index.rows.length > 0 && <details><summary>Từng lần của VN-Index</summary>
          <table className="fv-table" aria-label="VN-Index sau mỗi lần giảm"><thead><tr><th>Ngày chạm ngưỡng</th><th className="num">Sau 120 phiên</th><th className="num">Giảm thêm nhiều nhất trong một năm</th></tr></thead>
            <tbody>{view.index.rows.map((r) => <tr key={r.date}><td data-label="Ngày chạm ngưỡng">{dmy(r.date)}</td><td data-label="Sau 120 phiên" className="num">{r.after ? signed(r.after) : "chưa đủ phiên"}</td><td data-label="Giảm thêm nhiều nhất" className="num">{signed(r.lowest)}</td></tr>)}</tbody></table></details>}
        <p className="caption">{view.version === 0 && "15% là ngưỡng cắt lỗ cả danh mục của My Portfolio buổi 6. "}Qua ngưỡng thì Telegram nhắc một lần cho mỗi đỉnh. Đây là lúc xem lại luận điểm từng mã, không phải lệnh bán: thử với các danh mục 6 mã VN100 từ 2012,
          sau khi giảm 15% từ đỉnh thì 120 phiên sau cao hơn ở 72% số lần (mẫu thiếu các mã đã rời VN100, nên kết quả đẹp hơn thực tế). Mức giảm bỏ tiền nộp và rút ra, tính cả tiền mặt trong sổ; phần do thị trường là ước tính theo beta hôm nay.</p>
      </>}
    </section>
  );
}
