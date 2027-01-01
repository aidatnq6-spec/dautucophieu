/** Tìm kiếm (spec 2026-12-27-tim-kiem): finds a page, a block or a ticker by words, without accents, from the stored index of the
 * interface. No AI, nothing leaves the machine. */
import { plain } from "./assistant";
import { WORDS } from "./search-words";

export type SearchEntry = { title: string; level: 1 | 2 | 3; page: string; label: string; tab?: string; tabLabel?: string; text: string };
export type SearchHit = { title: string; where: string; href: string; snippet: string | null; heading: { title: string; level: 1 | 2 | 3 } | null };

const AT_MOST = 8, AROUND = 60;
const REPEATS = new Set(["/monthly", "/thesis/*"]);  // pages for printing that repeat blocks of other pages: after them
const ofTicker = (e: SearchEntry) => e.page === "/research/*" || e.page === "/thesis/*";
/** Said around the thing looked for: "TARA nằm ở đâu", "mở trang định giá". */
const FILLER = /(^| )(o dau|nam o|o tab nao|tab nao|muc nao|tim|mo|di toi|xem|muc|trang)(?= |$)/g;

export function wanted(query: string): string {
  const q = plain(query).replace(/[?!.,;:"“”]/g, " ").replace(/\s+/g, " ").trim();
  let last = "", out = q;
  while (out !== last) { last = out; out = out.replace(FILLER, " ").replace(/\s+/g, " ").trim(); }
  return out || q;
}

const escaped = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const starts = (text: string, word: string) => new RegExp(`(^|[^a-z0-9])${escaped(word)}`).exec(text);  // a word beginning with it
const whole = (text: string, word: string) => new RegExp(`(^|[^a-z0-9])${escaped(word)}($|[^a-z0-9])`).test(text);

type Ready = { e: SearchEntry; title: string; text: string; place: string; also: string[] };
const prepared = new WeakMap<SearchEntry[], Ready[]>();
function ready(index: SearchEntry[]): Ready[] {
  const known = prepared.get(index);
  if (known) return known;
  const out = index.map((e) => ({ e, title: plain(e.title), text: plain(e.text), place: plain(`${e.label} ${e.tabLabel ?? ""}`), also: (WORDS[e.title] ?? []).map(plain) }));
  prepared.set(index, out);
  return out;
}

function score(r: Ready, q: string, tokens: string[]): number {
  const level = (r.e.level === 3 ? -4 : 0) + (REPEATS.has(r.e.page) ? -3 : 0);  // a part of a block after the blocks themselves
  if (r.title === q) return 100 + level;
  if (r.also.includes(q)) return 90 + level;
  if (r.title.startsWith(q)) return 80 + level;
  if (whole(r.title, q)) return 72 + level;
  if (starts(r.title, q)) return 66 + level;
  if (r.also.some((w) => starts(w, q))) return 60 + level;
  if (tokens.every((t) => starts(r.title, t))) return 54 + level;
  const near = `${r.title} ${r.also.join(" ")} ${r.place}`;
  if (tokens.every((t) => starts(near, t))) return 40 + level;
  if (whole(r.text, q)) return 30 + level;
  if (tokens.every((t) => whole(`${near} ${r.text}`, t))) return 20 + level;
  return 0;
}

function snippet(r: Ready, q: string, tokens: string[]): string | null {
  if (tokens.every((t) => starts(`${r.title} ${r.also.join(" ")} ${r.place}`, t))) return null;
  const m = starts(r.text, q) ?? tokens.map((t) => starts(r.text, t)).find(Boolean);
  if (!m) return null;
  const at = m.index + m[1].length;  // plain() keeps one letter for one letter, so places match the text as written
  let from = Math.max(0, at - AROUND), to = Math.min(r.e.text.length, at + q.length + AROUND);
  if (from > 0) from = r.e.text.indexOf(" ", from) + 1;
  if (to < r.e.text.length) to = r.e.text.lastIndexOf(" ", to);
  return `${from > 0 ? "…" : ""}${r.e.text.slice(from, to)}${to < r.e.text.length ? "…" : ""}`;
}

/** Best first. `symbols`: the watched tickers; `lately`: the ticker a block of the ticker page opens on when none is typed. */
export function search(query: string, index: SearchEntry[], symbols: string[], lately: string | null): SearchHit[] {
  let q = wanted(query);
  if (!q) return [];
  const named = q.split(" ").map((t) => t.toUpperCase()).find((t) => symbols.includes(t)) ?? null;
  const hits: SearchHit[] = [];
  const rest = named ? q.split(" ").filter((t) => t.toUpperCase() !== named).join(" ") : q;
  const page = (s: string): SearchHit => ({ title: s, where: "Trang mã", href: `/research/${s}`, snippet: null, heading: null });
  if (named && !rest) hits.push(page(named));
  if (!named && q.length <= 3) hits.push(...symbols.filter((s) => s.toLowerCase().startsWith(q)).slice(0, 3).map(page));
  const only = named !== null && rest !== "";
  if (only) q = rest;
  const tokens = q.split(" "), symbol = named ?? lately, typed = plain(query).trim();  // "Trang mã" is a name, though "trang" alone is filler
  const found = ready(index).filter((r) => (ofTicker(r.e) ? symbol !== null : !only)).map((r) => ({ r, s: r.title === typed ? 101 : score(r, q, tokens) }))
    .filter((x) => x.s > 0).sort((a, b) => b.s - a.s || a.r.title.length - b.r.title.length);
  for (const { r } of found) {
    const e = r.e, path = ofTicker(e) ? e.page.replace("*", symbol!) : e.page;
    hits.push({ title: e.title, where: [ofTicker(e) ? `${e.label} ${symbol}` : e.label, e.tabLabel].filter(Boolean).join(" › "),
      href: `${path}${e.tab ?? ""}`, snippet: snippet(r, q, tokens), heading: e.level === 1 ? null : { title: e.title, level: e.level } });
  }
  if (only && !hits.length) hits.push(page(named!));
  return hits.slice(0, AT_MOST);
}
