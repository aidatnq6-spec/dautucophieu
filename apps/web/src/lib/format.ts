/** Display helpers for decimal strings from the API. Never parse money through binary floats. */

export function formatVnd(value: string | null | undefined, { unit = true }: { unit?: boolean } = {}): string {
  if (value === null || value === undefined || value === "") return "—";
  const negative = value.startsWith("-");
  const [intPart, frac = ""] = (negative ? value.slice(1) : value).split(".");
  // Round half up to whole VND on the decimal string itself.
  let digits = intPart.replace(/^0+(?=\d)/, "");
  if (frac && frac[0] >= "5") digits = (BigInt(digits) + BigInt(1)).toString();
  const grouped = digits.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const sign = negative && grouped !== "0" ? "−" : "";
  return `${sign}${grouped}${unit ? " đ" : ""}`;
}

/** A ratio as a percentage, rounded half up on the string itself; a float so small that it is written with an exponent is read first. */
export function formatRatio(value: string | null | undefined, digits = 1): string {
  if (value === null || value === undefined || value === "") return "—";
  const plain = /e/i.test(value) ? Number(value).toFixed(12) : value;
  if (!/^-?\d+(\.\d*)?$/.test(plain)) return "—";
  const negative = plain.startsWith("-");
  const [i, f = ""] = (negative ? plain.slice(1) : plain).split(".");
  const kept = 2 + digits;
  let scaled = BigInt(i + f.padEnd(kept, "0").slice(0, kept));
  if ((f[kept] ?? "0") >= "5") scaled += BigInt(1);
  const text = scaled.toString().padStart(digits + 1, "0");
  const sign = negative && scaled > BigInt(0) ? "−" : "";
  return `${sign}${text.slice(0, text.length - digits)}${digits ? `,${text.slice(-digits)}` : ""}%`;
}

/** A kept ratio for an input that takes percents, nothing lost: "0.1255" → "12,55"; percentToRatio() gives it back. */
export function ratioToInput(ratio: string): string {
  const [i, f = ""] = ratio.split("."), d = f.padEnd(2, "0");
  const frac = d.slice(2).replace(/0+$/, "");
  return `${(i + d.slice(0, 2)).replace(/^0+(?=\d)/, "")}${frac ? `,${frac}` : ""}`;
}

/** A ratio with at most four decimals as a percentage with one, rounded half up; it also groups thousands. */
export const percent = (v: string) => `${formatDecimal((Number(v) * 100).toFixed(2), 1)}%`;

/** A non-money decimal string (e.g. index points) with Vietnamese grouping, rounded half up to `digits` places on the string. */
export function formatDecimal(value: string | null | undefined, digits: number): string {
  if (value === null || value === undefined || value === "") return "—";
  const negative = value.startsWith("-");
  const [i, f = ""] = (negative ? value.slice(1) : value).split(".");
  let scaled = BigInt((i + (f + "0".repeat(digits + 1)).slice(0, digits)).replace(/^0+(?=\d)/, ""));
  if ((f[digits] ?? "0") >= "5") scaled += BigInt(1);
  const text = scaled.toString().padStart(digits + 1, "0");
  const whole = text.slice(0, text.length - digits).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const frac = digits ? `,${text.slice(-digits)}` : "";
  return `${negative && /[1-9]/.test(text) ? "−" : ""}${whole}${frac}`;
}

/** Calendar date (YYYY-MM-DD) in Asia/Ho_Chi_Minh, the timezone of trading sessions. */
export function hanoiDate(at: Date = new Date()): string {
  return at.toLocaleDateString("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" });
}

/** Accept "500.000.000", "500 000 000" or "1234,5" from inputs; returns a canonical decimal string or null. */
export function parseMoneyInput(raw: string): string | null {
  const cleaned = raw.trim().replace(/[\s.]/g, "").replace(",", ".");
  if (!/^(0|[1-9]\d*)(\.\d+)?$/.test(cleaned)) return null;
  return cleaned;
}

/** "0,15" (percent) → "0.0015" (ratio), by moving the decimal point on the string; null when invalid or above 100%. */
export function percentToRatio(raw: string): string | null {
  const v = parseMoneyInput(raw);
  if (v === null) return null;
  const [i, f = ""] = v.split(".");
  const digits = (i.padStart(3, "0") + f);
  const whole = digits.slice(0, digits.length - f.length - 2).replace(/^0+(?=\d)/, "") || "0";
  const frac = (digits.slice(digits.length - f.length - 2)).replace(/0+$/, "");
  if (Number(whole) > 1 || (whole === "1" && frac)) return null;
  return frac ? `${whole}.${frac}` : whole;
}

/** Whole-đồng input as typed: keep digits only and group thousands with dots ("1000000" → "1.000.000"). */
export function groupDigitsInput(raw: string): string {
  const digits = raw.replace(/\D/g, "").replace(/^0+(?=\d)/, "");
  return digits.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}

/** An ISO day written day first, "23/10/2026"; anything else (a year, a day already written so) as it is. */
export const formatDay = (iso: string | null | undefined): string => !iso ? "—" : /^\d{4}-\d{2}-\d{2}$/.test(iso) ? iso.split("-").reverse().join("/") : iso;

/** A session, "2026-12-25", or an hour of one, "2026-12-25T14:00:00", as the chart lines tell it: "25/12/2026", "14:00 25/12/2026". */
export const shortWhen = (iso: string) => `${iso.length > 10 ? `${iso.slice(11, 16)} ` : ""}${iso.slice(0, 10).split("-").reverse().join("/")}`;
/** The same in a sentence: "ngày 25/12/2026", "lúc 14:00 ngày 25/12/2026". */
export const longWhen = (iso: string) => `${iso.length > 10 ? `lúc ${iso.slice(11, 16)} ` : ""}ngày ${shortWhen(iso.slice(0, 10))}`;
