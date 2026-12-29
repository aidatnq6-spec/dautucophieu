"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { ALL, isTab, placeOf, rendersPart, shownTabs, tabFromHash, type TabSet } from "../lib/page-tabs";
import { follow } from "./page-jumps";

const Tabs = createContext<{ set: TabSet; open: string; keep: boolean } | null>(null);  // outside the tabs (the page failed to load) every part shows
const Present = createContext<(tab: string, step: 1 | -1) => void>(() => {});

/** One block of a page: shown when its tab (or Tất cả) is open, in the tab's own order; Tất cả keeps the page order. Its contents are
 * drawn, and load their numbers, only once shown, unless `eager` (a block that loads nothing of its own). */
export function TabPart({ block, eager = false, children }: { block: string; eager?: boolean; children: ReactNode }) {
  const tabs = useContext(Tabs);
  return tabs ? <PlacedPart {...tabs} block={block} eager={eager}>{children}</PlacedPart> : <div className="tab-part">{children}</div>;
}

function PlacedPart({ set, open, keep, block, eager, children }: { set: TabSet; open: string; keep: boolean; block: string; eager: boolean; children: ReactNode }) {
  const present = useContext(Present);
  const { tab, order } = placeOf(set, block);
  const drawn = rendersPart(open, tab, eager);
  const [seen, setSeen] = useState(drawn);
  if (drawn && !seen) setSeen(true);
  useEffect(() => { present(tab, 1); return () => present(tab, -1); }, [present, tab]);  // the bar shows a tab while one of its blocks is on the page
  return <div className="tab-part" data-tab={tab} hidden={open !== ALL && open !== tab} style={open === ALL ? undefined : { order }}>
    {(drawn || (keep && seen)) && children}</div>;
}

/** Something several tabs share, such as a choice their blocks all follow: shown above the blocks while one of those tabs (or Tất cả) is open. */
export function TabShared({ tabs, children }: { tabs: readonly string[]; children: ReactNode }) {
  const at = useContext(Tabs);
  return <div className="tab-part" hidden={!!at && at.open !== ALL && !tabs.includes(at.open)}>{children}</div>;
}

const holder = (id: string) => document.getElementById(id)?.closest<HTMLElement>("[data-tab]")?.dataset.tab ?? null;
const WAIT_MS = 10_000;

/** The tab bar and the panel of a page. The open tab is the hash, so a tab has its own address and Back returns to the tab
 * before; a hash naming a block opens the tab that holds it and scrolls to it once it has loaded. Tabs with no block are left
 * out of the bar. `keep`: a block once drawn stays when its tab is left, so what is being typed in it is not lost. */
export function PageTabs({ set, name, label: barLabel, empty, keep = false, children }: { set: TabSet; name: string; label: string; empty?: string; keep?: boolean; children: ReactNode }) {
  const [open, setOpen] = useState<string>(set.tabs[0][0]);
  const [target, setTarget] = useState<string | null>(null);
  const [counts, setCounts] = useState<Readonly<Record<string, number>>>({});
  const openRef = useRef(open);
  const panel = useRef<HTMLDivElement>(null);
  const present = useCallback((tab: string, step: 1 | -1) => setCounts((c) => ({ ...c, [tab]: (c[tab] ?? 0) + step })), []);

  useEffect(() => { openRef.current = open; }, [open]);
  useEffect(() => {
    const read = () => {
      const hash = window.location.hash;
      setOpen(tabFromHash(set, hash, holder, openRef.current));
      let id = "";
      try { id = decodeURIComponent(hash.replace(/^#/, "")); } catch { /* a malformed hash names no block: Tổng quan */ }
      setTarget(id && !isTab(set, id) ? id : null);
    };
    read();
    window.addEventListener("hashchange", read);
    window.addEventListener("popstate", read);  // Back to an entry the tab bar pushed
    const nav = (window as { navigation?: EventTarget }).navigation;  // a Next link to another tab of the open page changes the hash with no hashchange
    const later = () => window.setTimeout(read);  // fired while React is applying the navigation: state is set just after
    nav?.addEventListener("currententrychange", later);
    return () => { window.removeEventListener("hashchange", read); window.removeEventListener("popstate", read); nav?.removeEventListener("currententrychange", later); };
  }, [set]);

  useEffect(() => {  // the block a hash names, once its tab is showing and the block has loaded (for ten seconds at most)
    const box = panel.current;
    if (!target || !box) return;
    let frame = 0, stop = () => {};
    const land = () => {
      const el = document.getElementById(target);
      if (!el || el.offsetParent === null) return false;
      frame = window.requestAnimationFrame(() => { el.scrollIntoView({ block: "start" }); stop = follow(el); });  // blocks above still load and push it
      return true;
    };
    if (land()) return () => { window.cancelAnimationFrame(frame); stop(); };
    const observer = new MutationObserver(() => { if (land()) observer.disconnect(); });
    observer.observe(box, { childList: true, subtree: true });
    const timer = window.setTimeout(() => observer.disconnect(), WAIT_MS);
    return () => { observer.disconnect(); window.clearTimeout(timer); window.cancelAnimationFrame(frame); stop(); };
  }, [target, open]);

  const value = useMemo(() => ({ set, open, keep }), [set, open, keep]);
  const filled = new Set(Object.entries(counts).filter(([, n]) => n > 0).map(([t]) => t));
  const shown = shownTabs(set, filled, open);
  const label = (id: string) => set.tabs.find(([t]) => t === id)![1];
  const go = (id: string) => {
    if (id === open && window.location.hash === `#${id}`) return;
    window.history.pushState(null, "", `#${id}`);  // a history entry of its own, so Back returns to the tab before
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  };
  function onKey(e: KeyboardEvent<HTMLDivElement>) {
    const at = shown.indexOf(open);
    const next = e.key === "ArrowRight" ? shown[(at + 1) % shown.length] : e.key === "ArrowLeft" ? shown[(at + shown.length - 1) % shown.length]
      : e.key === "Home" ? shown[0] : e.key === "End" ? shown[shown.length - 1] : null;
    if (!next) return;
    e.preventDefault();
    go(next);
    document.getElementById(`${name}-${next}`)?.focus();
  }
  return (
    <>
      <div className="tabs stock-tabs" data-sideways-ok role="tablist" aria-label={barLabel} onKeyDown={onKey}>
        {shown.map((id) => <button key={id} type="button" role="tab" id={`${name}-${id}`} aria-controls={`${name}-panel`}
          aria-selected={open === id} tabIndex={open === id ? 0 : -1} onClick={() => go(id)}>{label(id)}</button>)}
      </div>
      <div role="tabpanel" id={`${name}-panel`} className="tab-panel" aria-labelledby={`${name}-${open}`} ref={panel}>
        {open !== ALL && Object.keys(counts).length > 0 && !filled.has(open) && <p className="muted tab-empty">Tab {label(open)} chưa có khối nào{empty ? ` ${empty}` : ""}.</p>}
        <Present.Provider value={present}><Tabs.Provider value={value}>{children}</Tabs.Provider></Present.Provider>
      </div>
    </>
  );
}
