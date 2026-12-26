"use client";
import { type FormEvent, useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";

type Cell = "avoid" | "transfer" | "reduce" | "accept";
type Light = "green" | "yellow" | "red";
type Look = { kind: "light"; name: string; before: Light | null; now: Light } | { kind: "day"; day: string };
export type Risk = { id: string; name: string; symbol: string | null; likely: boolean; heavy: boolean; action: string; light: string | null; review_on: string | null; marked_on: string; cell: Cell;
  light_now: Light | null; light_name: string | null; marks: { on: string; cell: Cell }[]; look: Look[] };
type View = { version: number; risks: Risk[]; lights: { id: string; name: string; level: string }[] };
type Form = { id: string; name: string; symbol: string; likely: boolean; heavy: boolean; action: string; light: string; review_on: string };

const CELL: Record<Cell, { name: string; when: string; do: string }> = {
  avoid: { name: "Tránh", when: "dễ xảy ra, ảnh hưởng lớn", do: "Bài: hạ tỷ trọng cổ phiếu cả danh mục theo lộ trình, không bán hết trong một phiên." },
  transfer: { name: "Chuyển giao", when: "khó xảy ra, ảnh hưởng lớn", do: "Bài: đổi dần từ mã beta cao sang mã beta thấp trước khi nó xảy ra. Thử trước ở Danh mục, mục Thử tái cơ cấu." },
  reduce: { name: "Giảm bớt", when: "dễ xảy ra, ảnh hưởng nhỏ", do: "Bài: giảm nhẹ riêng các mã chịu ảnh hưởng, không cần đổi cả danh mục." },
  accept: { name: "Chấp nhận", when: "khó xảy ra, ảnh hưởng nhỏ", do: "Bài: giữ nguyên, khỏi tốn phí giao dịch." },
};
const ORDER: Cell[] = ["avoid", "transfer", "reduce", "accept"];
const LIGHT: Record<Light, string> = { green: "bình thường", yellow: "cảnh báo", red: "nguy hiểm" };
const dmy = (iso: string) => iso.split("-").reverse().join("/");
const blank = (): Form => ({ id: "", name: "", symbol: "", likely: false, heavy: true, action: "", light: "", review_on: "" });

export function lookText(l: Look): string {
  return l.kind === "day" ? `đến ngày xem lại ${dmy(l.day)}` : `đèn ${l.name} đổi từ ${l.before ? LIGHT[l.before] : "chưa có số"} sang ${LIGHT[l.now]}`;
}

/** Where the risk stood before, when it has moved between cells. */
export function moveText(r: Risk): string | null {
  const last = r.marks[r.marks.length - 1], before = r.marks[r.marks.length - 2];
  return before ? `Chuyển từ ô ${CELL[before.cell].name} sang ô ${CELL[last.cell].name} ngày ${dmy(last.on)}.` : null;
}

export function readForm(f: Form): { error: string } | Record<string, unknown> {
  const symbol = f.symbol.trim().toUpperCase();
  if (!f.name.trim()) return { error: "Ghi tên rủi ro." };
  if (symbol && !/^[A-Z0-9]{3,10}$/.test(symbol)) return { error: "Mã cổ phiếu không hợp lệ; để trống nếu là rủi ro chung của thị trường." };
  return { name: f.name.trim(), symbol: symbol || null, likely: f.likely, heavy: f.heavy, action: f.action.trim(), light: f.light || null, review_on: f.review_on || null };
}

/** Sổ rủi ro TARA (My Portfolio buổi 6). */
export function RiskBook() {
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState<Form | null>(null);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let live = true;
    api<View>("risk-book").then((v) => { if (live) setView(v); }, (e) => { if (live) setError(e instanceof ApiError ? e.failure.message : "Lỗi tải."); });
    return () => { live = false; };
  }, []);
  async function send(body: object, done: string) {
    setBusy(true);
    try {
      setView(await api<View>("risk-book", { method: "PUT", body: { ...body, expected_version: view!.version, request_id: requestId() } }));
      setForm(null); setNote({ ok: true, text: done });
    } catch (e) { setNote({ ok: false, text: e instanceof ApiError ? e.failure.message : "Chưa lưu được." }); }
    setBusy(false);
  }
  const formOf = (r: Risk): Form => ({ id: r.id, name: r.name, symbol: r.symbol ?? "", likely: r.likely, heavy: r.heavy, action: r.action, light: r.light ?? "", review_on: r.review_on ?? "" });
  function submit(e: FormEvent) {
    e.preventDefault();
    const read = readForm(form!);
    if ("error" in read) return setNote({ ok: false, text: String(read.error) });
    void send({ risk: { ...read, id: form!.id || requestId().replace(/[^A-Za-z0-9]/g, "").slice(0, 16) } }, "Đã lưu.");
  }
  const edit = (c: Partial<Form>) => { setForm({ ...form!, ...c }); setNote(null); };
  return (
    <section className="surface" id="so-rui-ro" aria-label="Sổ rủi ro">
      <h2>Sổ rủi ro</h2>
      <p className="caption">Ma trận TARA của My Portfolio buổi 6: ghi trước những gì có thể xảy ra, chấm khả năng và mức ảnh hưởng, rồi viết sẵn việc bạn sẽ làm.</p>
      {error && <p className="errors" role="alert">{error}</p>}
      {!view && !error && <p className="muted fx-loading" role="status">Đang tải…</p>}
      {view && <>
        {view.risks.length === 0 && <p>Sổ chưa có rủi ro nào. Ví dụ của bài: lạm phát và lãi suất tăng, tỷ giá căng, kinh tế Mỹ suy giảm mạnh, nợ xấu của một công ty bạn đang nắm.</p>}
        {ORDER.filter((c) => view.risks.some((r) => r.cell === c)).map((c) => <article key={c} aria-label={`Ô ${CELL[c].name}`}>
          <h3>{CELL[c].name} <span className="muted">({CELL[c].when})</span></h3>
          <p className="caption">{CELL[c].do}</p>
          <ul>{view.risks.filter((r) => r.cell === c).map((r) => <li key={r.id}>
            <strong>{r.symbol && `${r.symbol}: `}{r.name}</strong>{r.look.length > 0 && <>{" "}<span className="pill warn">Nên chấm lại</span></>}
            {r.look.length > 0 && <p>Vì {r.look.map(lookText).join("; ")}.</p>}
            <p>{r.action ? `Việc sẽ làm: ${r.action}` : "Chưa ghi việc sẽ làm."}</p>
            <p className="muted">Chấm ngày {dmy(r.marked_on)}{r.light_name && `; theo đèn ${r.light_name}${r.light_now ? `, đang ${LIGHT[r.light_now]}` : ", chưa có số mới"}`}{r.review_on && `; xem lại ngày ${dmy(r.review_on)}`}. {moveText(r)}</p>
            <div className="actions"><button type="button" className="btn" aria-label={`Chấm lại ${r.name}`} onClick={() => { setForm(formOf(r)); setNote(null); }}>Chấm lại</button>
              <button type="button" className="btn" disabled={busy} aria-label={`Xóa ${r.name}`} onClick={() => { if (window.confirm(`Xóa rủi ro "${r.name}"?`)) void send({ remove: r.id }, "Đã xóa."); }}>Xóa</button></div>
          </li>)}</ul>
        </article>)}
        {!form && <div className="actions"><button type="button" className="btn primary" onClick={() => { setForm(blank()); setNote(null); }}>Ghi một rủi ro</button></div>}
        {form && <form aria-label="Chấm rủi ro" onSubmit={submit}>
          <div className="formgrid">
            <label className="field">Rủi ro<input aria-label="Rủi ro" maxLength={150} value={form.name} onChange={(e) => edit({ name: e.target.value })} /></label>
            <label className="field">Riêng một mã (để trống nếu là chung)<input aria-label="Riêng một mã" maxLength={10} value={form.symbol} onChange={(e) => edit({ symbol: e.target.value })} /></label>
            <label className="field">Khả năng xảy ra<select aria-label="Khả năng xảy ra" value={form.likely ? "1" : "0"} onChange={(e) => edit({ likely: e.target.value === "1" })}><option value="0">Thấp</option><option value="1">Cao</option></select></label>
            <label className="field">Mức ảnh hưởng<select aria-label="Mức ảnh hưởng" value={form.heavy ? "1" : "0"} onChange={(e) => edit({ heavy: e.target.value === "1" })}><option value="0">Nhỏ</option><option value="1">Lớn</option></select></label>
            <label className="field">Theo đèn tín hiệu<select aria-label="Theo đèn tín hiệu" value={form.light} onChange={(e) => edit({ light: e.target.value })}><option value="">Không theo đèn nào</option>{view.lights.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}</select></label>
            <label className="field">Ngày xem lại<input aria-label="Ngày xem lại" type="date" value={form.review_on} onChange={(e) => edit({ review_on: e.target.value })} /></label>
          </div>
          <label className="field">Nếu xảy ra, bạn làm gì<textarea aria-label="Nếu xảy ra, bạn làm gì" rows={2} maxLength={500} value={form.action} onChange={(e) => edit({ action: e.target.value })} /></label>
          <div className="actions"><button type="submit" className="btn primary" disabled={busy}>Lưu rủi ro</button><button type="button" className="btn" onClick={() => setForm(null)}>Đóng</button></div>
        </form>}
        {note && <p className={note.ok ? "caption" : "errors"} role={note.ok ? "status" : "alert"}>{note.text}</p>}
        <p className="caption">Bạn tự chấm, ứng dụng không chấm thay. Khi đèn đang theo đổi mức hoặc đến ngày xem lại, Telegram nhắc bạn một lần. Lưu lại là đã xem lại. Không phải khuyến nghị.</p>
      </>}
    </section>
  );
}
