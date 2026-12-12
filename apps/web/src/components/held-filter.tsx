"use client";

/** Lọc theo mã đang nắm (owner, 12/12/2026): one row of buttons on each Theo dõi section, combined ("và") with the section's own
 * filters; starts at Tất cả and is not remembered across reloads, like the other filters. */
export type HeldMode = "all" | "held" | "not_held";
export const HELD_MODES: [HeldMode, string][] = [["all", "Tất cả"], ["held", "Đang nắm"], ["not_held", "Chưa nắm"]];

export const heldMatch = (held: boolean, mode: HeldMode) => mode === "all" || held === (mode === "held");

export function HeldFilter({ mode, onChange }: { mode: HeldMode; onChange: (m: HeldMode) => void }) {
  return (
    <div className="chips" role="group" aria-label="Lọc theo mã đang nắm">
      {HELD_MODES.map(([id, label]) => <button key={id} type="button" className={`chip${mode === id ? " on" : ""}`} aria-pressed={mode === id}
        onClick={() => onChange(id)}>{label}</button>)}
    </div>
  );
}
