"use client";
import { type ReactNode, useState } from "react";

/** A chain's row: on a phone one line (its name and the cell marked `cr-key`) until it is tapped; on a wider screen the whole row, without the button. */
export function ChainRow({ id, name, count, note, children }: { id: string; name: string; count: string; note: string | null; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <tr data-testid={id} className={open ? "cr-open" : undefined}>
      <td data-label="Chuỗi"><strong>{name}</strong> <span className="caption">{count}</span>{note && <div className="caption cr-note">{note}</div>}
        <button type="button" className="cr-more" aria-expanded={open} aria-label={`Đủ số của ${name}`} onClick={() => setOpen(!open)} /></td>
      {children}
    </tr>
  );
}
