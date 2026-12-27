/** Leads the reader to the block a search result names, after the page and tab it is on have opened (spec 2026-12-27-tim-kiem). */
import { follow } from "../components/page-jumps";
import { api } from "./api";
import type { SearchHit } from "./search";

const WAIT_MS = 10_000, LOOK_MS = 120, LIT_MS = 2000, STAY_MS = 3000;
export const MISSING = "search-missing";  // window event: the block named in `detail` is not on the page

/** A block of the after-session report opens on the latest one, whose address is known only while running. */
export async function addressed(hit: SearchHit): Promise<SearchHit> {
  if (!hit.href.startsWith("/reports/*")) return hit;
  const id = await api<{ reports: { report_id: string }[] }>("reports").then((r) => r.reports[0]?.report_id, () => undefined);
  return id ? { ...hit, href: `/reports/${id}` } : { ...hit, href: "/reports", heading: null };  // no report yet: the page that says so
}

const said = (s: string | null) => (s ?? "").normalize("NFC").replace(/\s+/g, " ").trim();

/** How well a heading on the page matches a title of the index, whose words known only while running are left out: 3 the same,
 * 2 begins with it, 1 has its words in order, 0 another heading. */
export function matches(shown: string, title: string): 0 | 1 | 2 | 3 {
  const text = said(shown), wanted = said(title);
  if (text === wanted) return 3;
  if (text.startsWith(wanted)) return 2;
  let from = 0;
  const words = text.split(" ");
  return wanted.split(" ").every((w) => { const at = words.indexOf(w, from); from = at + 1; return at >= 0; }) ? 1 : 0;
}

function inTab(h: HTMLElement, url: URL): boolean {
  const tab = url.searchParams.get("tab");
  if (tab) return h.closest(`#panel-${CSS.escape(tab)}`) !== null;
  const part = h.closest<HTMLElement>("[data-tab]")?.dataset.tab;
  return !url.hash || !part || `#${part}` === url.hash;
}

function find(hit: SearchHit, url: URL): HTMLElement | null {
  const main = document.getElementById("main");
  if (!main || !hit.heading) return null;
  const { title, level } = hit.heading;
  let best: HTMLElement | null = null, score = 0;
  for (const h of main.querySelectorAll<HTMLElement>(`h${level}`)) {
    const s = matches(h.textContent ?? "", title);
    if (s <= score || !inTab(h, url)) continue;
    for (let d = h.closest("details"); d; d = d.parentElement?.closest("details") ?? null) if (!h.closest("summary")) d.open = true;
    if (h.offsetParent === null) continue;
    best = h; score = s;
  }
  return best;
}

let stop = () => {};
const BY_HAND = ["wheel", "touchstart", "pointerdown", "keydown"] as const;  // the reader has taken over: nothing moves the page any more

/** Waits (ten seconds at most) for the block, scrolls to it and lights it up; says so when it does not show. */
export function locate(hit: SearchHit): void {
  stop();
  if (!hit.heading) return;
  const url = new URL(hit.href, window.location.href), started = Date.now();
  let arrived = false, unfollow = () => {}, landed: HTMLElement | null = null, until = started + WAIT_MS;
  const timer = window.setInterval(() => {
    const here = window.location.pathname === url.pathname;
    if (arrived && !here) return mine();  // the reader has gone on to another page
    arrived ||= here;
    if (landed?.isConnected) { if (Date.now() > until) mine(); return; }  // a block still loading may be drawn anew: then find it again
    const h = here ? find(hit, url) : null;
    if (h) {
      unfollow();
      if (!landed) for (const e of BY_HAND) window.addEventListener(e, mine, { passive: true, once: true });
      landed = h;
      until = Date.now() + STAY_MS;
      h.tabIndex = -1;
      h.focus({ preventScroll: true });
      h.scrollIntoView({ block: "start" });
      unfollow = follow(h, STAY_MS);
      const block = h.closest<HTMLElement>("section, .surface") ?? h;
      block.classList.add("search-lit");
      window.setTimeout(() => block.classList.remove("search-lit"), LIT_MS);
    } else if (Date.now() > until) {
      mine();
      if (!landed) window.dispatchEvent(new CustomEvent(MISSING, { detail: hit.title }));
    }
  }, LOOK_MS);
  const mine = () => { window.clearInterval(timer); unfollow(); for (const e of BY_HAND) window.removeEventListener(e, mine); };
  stop = mine;
}
