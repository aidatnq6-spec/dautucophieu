"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";

type Check = { id: string; name: string; href: string; status: "todo" | "error" | "setup" | "ok"; text: string; key: string; ticked: boolean };
type Past = { month: string; closed_on: string; note: string; left: string[] };
export type View = { version: number; month: string; checks: Check[]; closed_on: string | null; note: string; past: Past[] };
const dmy = (iso: string) => iso.split("-").reverse().join("/");

export function leadText(v: Pick<View, "month" | "checks" | "closed_on">): string {
  const todo = v.checks.filter((c) => c.status === "todo"), left = todo.filter((c) => !c.ticked).length, month = dmy(v.month);
  if (v.closed_on) return `Lượt tháng ${month} đã xong ngày ${dmy(v.closed_on)}${left ? `, còn ${left} việc chưa xem` : ""}.`;
  if (todo.length === 0) return `Tháng ${month}: không có việc nào cần xem.`;
  return left ? `Tháng ${month}: còn ${left}/${todo.length} việc cần xem.` : `Tháng ${month}: đã xem hết ${todo.length} việc.`;
}

function Lines({ rows }: { rows: Check[] }) {
  return <ul>{rows.map((c) => <li key={c.id}><Link href={c.href}>{c.name}</Link>: {c.text}</li>)}</ul>;
}

/** Lượt xem hằng tháng (26/12/2026): only what needs a look, from the tools of My Portfolio. */
export function MonthCheck() {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let live = true;
    api<View>("monthly-check").then((v) => { if (live) setView(v); }, (e) => { if (live) setError(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  async function send(body: object) {
    setBusy(true); setError(null);
    try { setView(await api<View>("monthly-check", { method: "PUT", body: { ...body, expected_version: view!.version, request_id: requestId() } })); setNote(null); } catch (e) { setError(e instanceof ApiError ? e.failure.message : "Chưa lưu được."); }
    setBusy(false);
  }
  const of = (s: Check["status"]) => view!.checks.filter((c) => c.status === s);
  return (
    <>
      {error && <p className="errors" role="alert">{error}</p>}
      {!view && !error && <p className="muted fx-loading" role="status">Đang gom các mục…</p>}
      {view && <>
        <section className="surface" aria-label="Việc cần xem tháng này">
          <h2 data-testid="mc-lead">{leadText(view)}</h2>
          {of("todo").map((c) => <article key={c.id} aria-label={c.name}>
            <h3>{c.name}{c.ticked && <>{" "}<span className="pill good">Đã xem</span></>}</h3>
            <p>{c.text}</p>
            <div className="actions"><Link className="btn" href={c.href}>Mở mục này</Link>
              <button type="button" className="btn" disabled={busy} aria-label={`${c.ticked ? "Bỏ đánh dấu" : "Đã xem"} ${c.name}`} onClick={() => void send(c.ticked ? { action: "untick", id: c.id } : { action: "tick", id: c.id, key: c.key })}>{c.ticked ? "Bỏ đánh dấu" : "Đã xem"}</button></div>
          </article>)}
          {of("error").length > 0 && <div className="notice"><strong>Chưa đọc được</strong><Lines rows={of("error")} /></div>}
          {of("setup").length > 0 && <details><summary>{of("setup").length} mục bạn chưa đặt</summary><Lines rows={of("setup")} /></details>}
          {of("ok").length > 0 && <details><summary>{of("ok").length} mục đang ổn</summary><Lines rows={of("ok")} /></details>}
          <p className="caption">&quot;Đã xem&quot; chỉ giữ trong tháng này, và tự bỏ khi mục đó có điều mới. Mỗi dòng lấy đúng kết quả của trang gốc. Không phải khuyến nghị.</p>
        </section>
        <section className="surface" aria-label="Khép lượt tháng">
          <h2>Khép lượt tháng</h2>
          {view.closed_on ? <><p>{view.note ? `Bạn ghi: ${view.note}` : "Bạn không ghi chú gì."}</p><button type="button" className="btn" disabled={busy} onClick={() => void send({ action: "reopen" })}>Mở lại lượt này</button></>
            : <form onSubmit={(e) => { e.preventDefault(); void send({ action: "close", note: note ?? view.note }); }}>
              <label className="field">Tháng này bạn quyết định gì<textarea aria-label="Tháng này bạn quyết định gì" rows={2} maxLength={2000} value={note ?? view.note} onChange={(e) => setNote(e.target.value)} /></label>
              <div className="actions"><button type="submit" className="btn primary" disabled={busy}>Xong lượt tháng này</button></div></form>}
          {view.past.length > 0 && <details><summary>Các lượt đã khép ({view.past.length})</summary><ul>{view.past.map((p) => <li key={p.month}><strong>{dmy(p.month)}</strong>, xong ngày {dmy(p.closed_on)}{p.note && `: ${p.note}`}{p.left.length > 0 && `. Còn để lại: ${p.left.join(", ")}`}</li>)}</ul></details>}
          <p className="caption">Việc hằng ngày như luận điểm bị phá, sổ tiết kiệm đến hạn, báo cáo mới vẫn ở <Link href="/">Tổng quan</Link>, mục Việc cần xem. Muốn lưu giấy thì có <Link href="/monthly">bản tổng kết tháng để in</Link>.</p>
        </section>
      </>}
    </>
  );
}
