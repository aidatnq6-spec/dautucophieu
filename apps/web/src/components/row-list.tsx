"use client";
import { type ReactNode, useSyncExternalStore } from "react";
import type { ChartPick } from "../lib/chart-pick";
import { ChartLink } from "./chart-link";

const QUERY = "(max-width:1050px)";  // where .fv-table turns its rows into cards (globals.css)
const listen = (changed: () => void) => {
  const m = window.matchMedia(QUERY);
  m.addEventListener("change", changed);
  return () => m.removeEventListener("change", changed);
};
const useNarrow = () => useSyncExternalStore(listen, () => window.matchMedia(QUERY).matches, () => false);

export type Column = readonly [title: string, num?: boolean];
/** cells: one per column after the ticker; under: a note below the ticker; line: the whole row in a few words; body: what a tap shows instead of the
 * cells, null when there is nothing more. */
export type ListRow = { key: string; symbol: string; line: ReactNode; cells: ReactNode[]; under?: ReactNode; body?: ReactNode; open?: boolean };

/** One row per ticker (spec 2026-12-28-mot-dong-moi-ma-design.md): a table on a wide screen; on a narrow one a single line, the rest on a tap. */
export function RowList({ label, columns, rows, interval }: { label: string; columns: readonly Column[]; rows: ListRow[]; interval?: ChartPick["interval"] }) {
  const narrow = useNarrow();
  if (narrow) return (
    <ul className="row-list" aria-label={label}>{rows.map((r) => {
      const body = r.body === undefined ? columns.map(([title], i) => <div key={title} className="row-cell"><span className="caption">{title}:</span> {r.cells[i]}</div>) : r.body;
      return <li key={r.key}><ChartLink symbol={r.symbol} interval={interval} />{body ? <details key={String(!!r.open)} open={!!r.open}><summary>{r.line}</summary>{r.under}{body}</details> : <div>{r.line}{r.under}</div>}</li>;
    })}</ul>
  );
  return (
    <table className="fv-table" aria-label={label}>
      <thead><tr><th>Mã</th>{columns.map(([title, num]) => <th key={title} className={num ? "num" : undefined}>{title}</th>)}</tr></thead>
      <tbody>{rows.map((r) => <tr key={r.key}><td><ChartLink symbol={r.symbol} interval={interval} />{r.under}</td>
        {columns.map(([title, num], i) => <td key={title} className={num ? "num" : undefined}>{r.cells[i]}</td>)}</tr>)}</tbody>
    </table>
  );
}
