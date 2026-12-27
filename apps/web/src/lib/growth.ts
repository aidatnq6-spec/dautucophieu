import { formatRatio } from "./format";

const TIMES_ABOVE = 10;  // owner, 27/12/2026: +27.005% says less than "gấp 271 lần"

/** Growth against an earlier figure: "+19,8%", and "gấp 271 lần" (now over then) once it is above 1.000%. */
export function growthText(v: string | null): string {
  if (v === null) return "—";
  const n = Number(v);
  return n > TIMES_ABOVE ? `gấp ${Math.round(n + 1).toLocaleString("vi-VN")} lần` : `${n > 0 ? "+" : ""}${formatRatio(v, 1)}`;
}
