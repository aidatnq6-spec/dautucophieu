"use client";

/** Lọc theo mã đang nắm (owner, 12/12/2026): one row of buttons on each Theo dõi and Xu hướng section, combined ("và") with the
 * section's own filters; starts at Tất cả and is not remembered across reloads, like the other filters. */
export type HeldMode = "all" | "held" | "not_held";
export const HELD_MODES: [HeldMode, string][] = [["all", "Tất cả"], ["held", "Đang nắm"], ["not_held", "Chưa nắm"]];

export const heldMatch = (held: boolean, mode: HeldMode) => mode === "all" || held === (mode === "held");

/** By the ledger's tickers; null (the ledger could not be read) keeps every ticker, since nothing is guessed. */
export const inHeld = (symbol: string, held: string[] | null | undefined, mode: HeldMode) =>
  !held || heldMatch(held.includes(symbol), mode);

export function HeldFilter({ mode, onChange, unknown = false }: { mode: HeldMode; onChange: (m: HeldMode) => void; unknown?: boolean }) {
  return (
    <div className="chips" role="group" aria-label="Lọc theo mã đang nắm">
      {HELD_MODES.map(([id, label]) => <button key={id} type="button" className={`chip${mode === id && !unknown ? " on" : ""}`}
        aria-pressed={mode === id && !unknown} disabled={unknown} onClick={() => onChange(id)}>{label}</button>)}
      {unknown && <span className="caption">Chưa đọc được sổ lệnh nên chưa lọc được theo mã đang nắm.</span>}
    </div>
  );
}
