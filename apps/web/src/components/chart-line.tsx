"use client";
import type { ReactNode } from "react";
import { Short } from "./chart-notes";

/** One line of text under the chart (spec 2026-12-28-gom-chu-bieu-do-design.md): a state in a few words, what was measured of it, and the whole story on a
 * tap. waiting: still read; trouble: why there is nothing to tell. */
export function ChartLine({ name, label, waiting, trouble, summary, short, testId, children }: { name: string; label: string; waiting: boolean; trouble?: string | null | false; summary?: ReactNode; short?: string | null; testId?: string; children?: ReactNode }) {
  return (
    <div className="tb-channels tb-line" role="group" aria-label={name}>
      <span className="caption">{label}</span>
      {waiting && <span className="caption fx-loading" role="status">Đang tính…</span>}
      {trouble && <span className="caption">{trouble}</span>}
      {!waiting && !trouble && summary && <><details data-testid={testId}><summary>{summary}</summary>{children}</details>
        <Short text={short ?? null} /></>}
    </div>
  );
}

export type Switch = { label: string; on: boolean; choose: (v: boolean) => void };
/** What is drawn on the chart. Switched off, a drawing and its line of text go together; each choice is kept on this browser by its own hook. */
export function ChartSwitches({ switches }: { switches: Switch[] }) {
  return switches.length > 0 && (
    <div className="tb-channels" role="group" aria-label="Vẽ trên biểu đồ">
      <span className="caption">Vẽ trên biểu đồ</span>
      {switches.map((s) => <button key={s.label} type="button" className={`btn ${s.on ? "primary" : ""}`} aria-pressed={s.on} onClick={() => s.choose(!s.on)}>{s.label}</button>)}
    </div>
  );
}
