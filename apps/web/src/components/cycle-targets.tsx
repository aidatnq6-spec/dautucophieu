"use client";
import { useEffect, useState } from "react";
import { ApiError, api, requestId } from "../lib/api";
import { formatRatio, formatVnd, parseMoneyInput } from "../lib/format";

const LAYERS = [["deposit", "Tiền gửi"], ["bond", "Trái phiếu"], ["gold", "Vàng"], ["stocks", "Cổ phiếu"], ["crypto", "Tiền số"]] as const;
const PHASES = [["up", "Lãi suất tăng"], ["down", "Lãi suất giảm"], ["flat", "Lãi suất đi ngang"]] as const;
type Layer = (typeof LAYERS)[number][0];
type Phase = (typeof PHASES)[number][0];
type Mix = Record<Layer, string>;
type Row = { id: Layer; held: string; share: string | null; target: string; gap: string | null };
type Change = { phase: Phase; before: Mix | null; after: Mix | null };
type Figure = { id: string; label: string; unit: string; date: string; value: string; now: { date: string; value: string } | null };
type Reason = { id: string; on: string; reason: string; changes: Change[]; phase: Phase | null; figures: Figure[]; missing: string[]; reviews: { on: string; holds: boolean; note: string }[];
  status: "waiting" | "due" | "no_longer" | "replaced"; due_on: string | null };
type View = { reasons: Reason[]; reasons_version: number; version: number; targets: Record<Phase, Mix | null>; phase: Phase | null; basis: "vietnam" | "us_reference" | null; reason: string | null; rows: Row[] };
type Grid = Record<Phase, Record<Layer, string>>;

const REASON: Record<string, string> = { no_phase: "Chưa đủ dữ liệu để đọc giai đoạn lãi suất, nên chưa so được.", no_total: "Chưa có Tháp tài sản: nhập Sổ tài sản hoặc các lớp bên trên.",
  no_risk: "Tháp tài sản chưa tính được vì chưa có nhóm rủi ro.", no_layers: "Tháp tài sản đang dùng một con số tổng, chưa có từng lớp để so.", no_target: "Chưa đặt mục tiêu cho giai đoạn này." };
const NAME = Object.fromEntries(LAYERS) as Record<Layer, string>;

function toGrid(targets: View["targets"]): Grid {
  const grid = {} as Grid;
  for (const [phase] of PHASES) grid[phase] = Object.fromEntries(LAYERS.map(([l]) => [l, targets[phase]?.[l]?.replace(".", ",") ?? ""])) as Record<Layer, string>;
  return grid;
}

/** Each phase's mix to the API's shape: a row left blank is unset; a row part filled, unreadable or not at 100% is refused with its name. */
export function gridPayload(grid: Grid): { ok: Record<Phase, Mix | null> } | { error: string } {
  const ok = {} as Record<Phase, Mix | null>;
  for (const [phase, title] of PHASES) {
    const cells = LAYERS.map(([l]) => grid[phase][l].trim());
    if (cells.every((c) => c === "")) { ok[phase] = null; continue; }
    const values = cells.map((c) => parseMoneyInput(c));
    if (values.some((v) => v === null)) return { error: `${title}: nhập đủ 5 lớp bằng số, lớp không có thì ghi 0.` };
    const hundredths = values.reduce((sum, v) => sum + Math.round(Number(v) * 100), 0);
    if (hundredths !== 10000) return { error: `${title}: tổng đang là ${String(hundredths / 100).replace(".", ",")}%, cần đúng 100%.` };
    ok[phase] = Object.fromEntries(LAYERS.map(([l], i) => [l, values[i]])) as Mix;
  }
  return { ok };
}

const PHASE_NAME = Object.fromEntries(PHASES) as Record<Phase, string>;
const STATUS = { waiting: ["Chờ xem lại", ""], due: ["Đến hạn xem lại", "warn"], no_longer: ["Không còn đúng", "bad"], replaced: ["Đã đổi tiếp", ""] } as const;
const dmy = (iso: string) => (/^\d{4}-\d{2}-\d{2}$/.test(iso) ? iso.split("-").reverse().join("/") : iso);
const share = (v: string) => `${String(Number(v)).replace(".", ",")}%`;
const sameMix = (a: Mix | null, b: Mix | null) => (a === null || b === null ? a === b : LAYERS.every(([l]) => Number(a[l]) === Number(b[l])));

/** Whether saving this grid changes a mix already set (a reason is needed), only sets a first one (it may go without), or changes nothing. */
export function reasonWanted(before: Record<Phase, Mix | null>, after: Record<Phase, Mix | null>): "needed" | "optional" | null {
  const moved = PHASES.filter(([p]) => !sameMix(before[p], after[p]));
  return moved.length === 0 ? null : moved.some(([p]) => before[p] !== null) ? "needed" : "optional";
}

export function changeText({ phase, before, after }: Change): string {
  if (!after) return `${PHASE_NAME[phase]}: xóa mục tiêu`;
  if (!before) return `${PHASE_NAME[phase]}: đặt lần đầu, ${LAYERS.map(([l, name]) => `${name.toLowerCase()} ${share(after[l])}`).join(", ")}`;
  return `${PHASE_NAME[phase]}: ${LAYERS.filter(([l]) => Number(before[l]) !== Number(after[l])).map(([l, name]) => `${name.toLowerCase()} ${share(before[l])} → ${share(after[l])}`).join(", ")}`;
}

export function figureText(value: string, unit: string): string {
  const [whole, frac = ""] = value.split(".");
  const kept = frac.slice(0, 2).replace(/0+$/, "");
  const text = `${whole.replace(/^-/, "−").replace(/\B(?=(\d{3})+(?!\d))/g, ".")}${kept ? `,${kept}` : ""}`;
  return unit.startsWith("%") ? `${text}${unit}` : `${text} ${unit}`.trim();
}

/** Lý do vĩ mô của từng lần đổi: that day's figures beside today's, and the owner's own answer after six months. */
function Reasons({ view, onView }: { view: View; onView: (v: View) => void }) {
  const [note, setNote] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function answer(id: string, holds: boolean) {
    setBusy(true); setError(null);
    try { onView(await api<View>("cycle-targets/review", { method: "POST", body: { id, holds, note: note[id] ?? "", expected_version: view.reasons_version, request_id: requestId() } })); }
    catch (e) { setError(e instanceof ApiError ? e.failure.message : "Lỗi lưu."); } finally { setBusy(false); }
  }
  if (!view.reasons.length) return null;
  return (
    <>
      <h3>Lý do các lần đặt tỷ trọng</h3>
      {error && <p className="errors" role="alert">{error}</p>}
      <ul className="co-list" aria-label="Lý do các lần đặt tỷ trọng">{view.reasons.map((r) => <li key={r.id}>
        <div className="row"><span className={`pill ${STATUS[r.status][1]}`}>{STATUS[r.status][0]}</span><strong>{dmy(r.on)}: {r.reason}</strong></div>
        {r.changes.map((c) => <div key={c.phase}>{changeText(c)}</div>)}
        {r.reviews.map((v) => <div key={v.on} className="caption">Xem lại {dmy(v.on)}: {v.holds ? "còn đúng" : "không còn đúng"}{v.note ? `. ${v.note}` : ""}</div>)}
        {r.status === "waiting" && r.due_on && <div className="caption">Xem lại từ {dmy(r.due_on)}.</div>}
        <details open={r.status === "due"}><summary>Số vĩ mô lúc đó và hôm nay</summary>
          <table className="fv-table" aria-label={`Số vĩ mô ngày ${dmy(r.on)} và hôm nay`}><thead><tr><th>Chỉ báo</th><th className="num">Lúc đó</th><th className="num">Hôm nay</th></tr></thead>
            <tbody>{r.figures.map((f) => <tr key={f.id}><td data-label="Chỉ báo">{f.label}</td><td data-label="Lúc đó" className="num">{figureText(f.value, f.unit)} <span className="caption">({dmy(f.date)})</span></td>
              <td data-label="Hôm nay" className="num">{f.now ? <>{figureText(f.now.value, f.unit)} <span className="caption">({dmy(f.now.date)})</span></> : "chưa có số"}</td></tr>)}</tbody></table>
          {r.missing.length > 0 && <p className="caption">Lúc đó kho chưa có: {r.missing.join(", ")}.</p>}</details>
        {r.status === "due" && <div><label className="field">Ghi chú khi xem lại<input value={note[r.id] ?? ""} maxLength={1000} onChange={(e) => setNote({ ...note, [r.id]: e.target.value })} /></label>
          <div className="actions"><button type="button" className="btn" disabled={busy} onClick={() => void answer(r.id, true)}>Lý do còn đúng</button>
            <button type="button" className="btn" disabled={busy} onClick={() => void answer(r.id, false)}>Không còn đúng</button></div></div>}
      </li>)}</ul>
    </>
  );
}

/** Phân bổ mục tiêu theo chu kỳ: the owner's own mix for each phase of rates, and how far the layers held now are from the current phase's. Suggests nothing. */
export function CycleTargets({ refresh }: { refresh?: string } = {}) {
  const [view, setView] = useState<View | null>(null);
  const [grid, setGrid] = useState<Grid | null>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const fail = (e: unknown, fallback: string) => setError(e instanceof ApiError ? e.failure.message : fallback);
  // A change elsewhere on the page reloads the comparison; what is being typed in the grid stays.
  useEffect(() => { api<View>("cycle-targets").then((v) => { setView(v); setGrid((current) => current ?? toGrid(v.targets)); }, (e) => fail(e, "Lỗi tải.")); }, [refresh]);
  async function save() {
    if (!view || !grid) return;
    setSaved(false);
    const r = gridPayload(grid);
    if ("error" in r) { setError(r.error); return; }
    if (reasonWanted(view.targets, r.ok) === "needed" && !reason.trim()) { setError("Bạn đang đổi tỷ trọng đã đặt: hãy ghi lý do vĩ mô."); return; }
    setBusy(true); setError(null);
    try {
      const next = await api<View>("cycle-targets", { method: "PUT", body: { ...r.ok, reason: reason.trim(), expected_version: view.version, request_id: requestId() } });
      setView(next); setGrid(toGrid(next.targets)); setReason(""); setSaved(true);
    } catch (e) { fail(e, "Lỗi lưu."); } finally { setBusy(false); }
  }
  const typed = grid ? gridPayload(grid) : null;
  const wanted = view && typed && "ok" in typed ? reasonWanted(view.targets, typed.ok) : null;
  const phaseName = view?.phase ? PHASES.find(([p]) => p === view.phase)![1] : null;
  return (
    <section className="surface" aria-label="Phân bổ mục tiêu theo chu kỳ">
      <h2>Phân bổ mục tiêu theo chu kỳ</h2>
      <p className="caption wrap">Bạn tự đặt tỷ trọng mong muốn cho từng giai đoạn lãi suất, phần mềm so với các lớp đang có. Tỷ trọng tính trên phần sau quỹ dự phòng, tiền gửi gồm cả tiền mặt, cổ phiếu theo thị giá như Tháp. Không ảnh hưởng mục tiêu của Tháp hay phần chia tiền mới. Phép so trên số bạn đặt, không phải dự báo hay khuyến nghị.</p>
      {view && phaseName && <p><strong>Giai đoạn hiện tại: {phaseName.toLowerCase()}</strong>{view.basis === "us_reference" ? " (tạm theo lãi suất Mỹ, chưa đủ dữ liệu Việt Nam)" : ""}, theo Mốc chu kỳ lãi suất ở trang Vĩ mô.</p>}
      {view?.reason && <p className="notice pv-note" data-testid="ct-reason">{REASON[view.reason]}</p>}
      {view && view.rows.length > 0 && <div className="tablewrap"><table aria-label="Chênh lệch so với mục tiêu của giai đoạn">
        <thead><tr><th>Lớp</th><th className="num">Đang có</th><th className="num">Tỷ trọng</th><th className="num">Mục tiêu</th><th className="num">Chênh lệch</th></tr></thead>
        <tbody>{view.rows.map((r) => <tr key={r.id}><td>{NAME[r.id]}</td><td className="num">{formatVnd(r.held)}</td><td className="num">{r.share === null ? "—" : formatRatio(r.share, 1)}</td><td className="num">{formatRatio(r.target, 1)}</td>
          <td className="num" data-testid={`ct-gap-${r.id}`}>{r.gap === null ? "—" : r.gap === "0" ? "đúng mục tiêu" : Number(r.gap) > 0 ? `thiếu ${formatVnd(r.gap)}` : `vượt ${formatVnd(r.gap.slice(1))}`}</td></tr>)}</tbody>
      </table></div>}
      <h3>Mục tiêu của bạn (%)</h3>
      {grid && <form onSubmit={(e) => { e.preventDefault(); void save(); }}>
        {PHASES.map(([phase, title]) => <fieldset key={phase}><legend>{title}{view?.phase === phase ? " · đang ở giai đoạn này" : ""}</legend>
          <div className="ct-row">{LAYERS.map(([l, name]) => <label key={l} className="field">{name}<input inputMode="decimal" aria-label={`${title}: ${name} (%)`} value={grid[phase][l]}
            onChange={(e) => { setSaved(false); setGrid({ ...grid, [phase]: { ...grid[phase], [l]: e.target.value } }); }} /></label>)}</div></fieldset>)}
        {wanted && <label className="field">Lý do vĩ mô{wanted === "optional" ? " (không bắt buộc khi đặt lần đầu)" : ""}<input value={reason} maxLength={1000} placeholder="ví dụ: lạm phát tăng, lãi suất huy động bắt đầu lên"
          onChange={(e) => setReason(e.target.value)} /></label>}
        {wanted && <p className="caption">Ứng dụng lưu lý do cùng số vĩ mô hôm nay, và sau 6 tháng nhắc bạn xem lý do còn đúng không.</p>}
        {error && <p className="errors" role="alert">{error}</p>}
        <div className="actions"><button type="submit" className="btn primary" disabled={busy}>Lưu mục tiêu</button>{saved && <span role="status" className="caption">Đã lưu.</span>}</div>
      </form>}
      {view && <Reasons view={view} onView={setView} />}
      {!grid && error && <p className="errors" role="alert">{error}</p>}
    </section>
  );
}
