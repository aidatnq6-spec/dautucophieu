"use client";
import type { ReactNode } from "react";
import { OwnRules } from "./clear-rules";
import { FLAT_RECORD, flatText } from "./flat-board";
import { HINGE_RULE, hingeRecord, hingeText, type HingeView } from "./hinge-candle";
import { OneEvidence } from "./one-evidence";
import type { StepsRead } from "./six-steps";
import { CAVEAT, SIGN, signsRecord, signsText, type Steps } from "./six-steps-text";

const SIGNS = new Set(["narrow_room", "near_low"]), TOLD = new Set(["burst", "far_week"]);
/** Warnings turn the box; a narrow room and a near low are two of the four signs; a burst and a far week did no worse than usual, so they are only told. */
export function flagParts<F extends { kind: string }>(flags: F[]) {
  return { warnings: flags.filter((f) => !SIGNS.has(f.kind) && !TOLD.has(f.kind)), signs: flags.filter((f) => SIGNS.has(f.kind)), told: flags.filter((f) => TOLD.has(f.kind)) };
}

const RULE_OF: Record<keyof typeof SIGN, string> = { week_down: "week_down", under_ma50: "ma50_below", near_low: "low_near", narrow: "room_narrow" };
/** The measured rules that say what the lines above already say. */
export function toldRules(d: Pick<Steps, "signs" | "count" | "flat"> | null, hinge: boolean): Set<string> {
  const told = new Set<string>();
  if (d) for (const [sign, rule] of Object.entries(RULE_OF)) if (d.signs[sign as keyof typeof SIGN]) told.add(rule);
  if (d && d.count >= 3) told.add("signs_three");
  if (d?.flat?.flat) told.add("flat60");
  if (hinge) for (const rule of ["hinge_in", "hinge_up"]) told.add(rule);
  return told;
}

export const moreTitle = (told: { kind: string }[]) =>
  ["Xem thêm: dư địa giá", "sáu bước", ...(told.some((f) => f.kind === "burst") ? ["phiên bùng nổ"] : []), ...(told.some((f) => f.kind === "far_week") ? ["xa MA10 tuần"] : [])].join(", ");

type HingeRead = { data?: HingeView; error?: string } | null;
/** Dấu hiệu đã đo, in Kiểm tra trước khi mua: what was measured to do worse than usual, each thing told once. `children`: the two price levels,
 * shown only while the four signs cannot be read. */
export function BuySigns({ symbol, steps, hinge, children }: { symbol: string; steps: StepsRead; hinge: HingeRead; children?: ReactNode }) {
  const d = steps?.steps ?? null, h = hinge?.data?.hinge ? hinge.data : null;
  return (
    <div role="group" aria-label="Dấu hiệu đã đo">
      <strong>Dấu hiệu đã đo</strong>
      {!steps && <p className="caption fx-loading" role="status">Đang đọc giá…</p>}
      {steps?.error && <p className="caption">{steps.error}</p>}
      {steps && !steps.error && !d && <p className="caption">Kho giá dài hạn chưa có {symbol} nên chưa xét được bốn dấu hiệu xấu.</p>}
      {steps && !d && children}
      {d && <>
        <p><strong>{signsText(d)}</strong></p>
        <details><summary>Số đo của bốn dấu hiệu</summary><p className="caption">{signsRecord(d)} {CAVEAT}</p></details>
        {d.flat?.flat && <><p>{flatText(d.flat)}</p><details><summary>Số đo khi đi ngang</summary><p className="caption">{FLAT_RECORD}</p></details></>}
      </>}
      {h && <div role="group" aria-label="Nến bản lề tuần"><p>{hingeText(h)}</p><details><summary>Số đo của nến bản lề</summary><p className="caption">{hingeRecord(h)} {HINGE_RULE}</p></details></div>}
      {hinge?.error && <p className="caption">Nến bản lề tuần: {hinge.error}</p>}
      {hinge?.data?.reason && <p className="caption">Nến bản lề tuần: {hinge.data.reason}.</p>}
      <OwnRules symbol={symbol} above={toldRules(d, h !== null)} />
      <OneEvidence />
    </div>
  );
}
