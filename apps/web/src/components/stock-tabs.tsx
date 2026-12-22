"use client";
import { createContext, useCallback, useContext, useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { ALL, TABS, placeOf, rendersPart, shownTabs, tabFromHash, type Block, type TabId } from "../lib/stock-tabs";

const OpenTab = createContext<TabId>(ALL);  // outside the tabs (the page failed to load its profile) every part shows
const Present = createContext<(tab: TabId, step: 1 | -1) => void>(() => {});

/** One block of a ticker's page: shown when its tab (or Tất cả) is open, in the tab's own order; Tất cả keeps the page order. Its
 * contents are drawn, and load their numbers, only while shown, unless `eager` (a block that loads nothing of its own). */
export function TabPart({ block, eager = false, children }: { block: Block; eager?: boolean; children: ReactNode }) {
  const open = useContext(OpenTab);
  const present = useContext(Present);
  const { tab, order } = placeOf(block);
  useEffect(() => { present(tab, 1); return () => present(tab, -1); }, [present, tab]);  // the bar shows a tab while one of its blocks is on the page
  return <div className="tab-part" data-tab={tab} hidden={open !== ALL && open !== tab} style={open === ALL ? undefined : { order }}>
    {rendersPart(open, tab, eager) && children}</div>;
}

const holder = (id: string) => (document.getElementById(id)?.closest<HTMLElement>("[data-tab]")?.dataset.tab as TabId | undefined) ?? null;
const WAIT_MS = 10_000;

/** The tab bar and the panel of a ticker's page. The open tab is the hash, so a tab has its own address and Back returns to the tab
 * before; a hash naming a block opens the tab that holds it and scrolls to it once it has loaded. Tabs with no block are left out of the bar. */
export function StockTabs({ symbol, children }: { symbol: string; children: ReactNode }) {
  const [open, setOpen] = useState<TabId>("tong-quan");
  const [target, setTarget] = useState<string | null>(null);
  const [counts, setCounts] = useState<Readonly<Record<string, number>>>({});
  const openRef = useRef(open);
  const panel = useRef<HTMLDivElement>(null);
  const present = useCallback((tab: TabId, step: 1 | -1) => setCounts((c) => ({ ...c, [tab]: (c[tab] ?? 0) + step })), []);

  useEffect(() => { openRef.current = open; }, [open]);
  useEffect(() => {
    const read = () => {
      const hash = window.location.hash;
      setOpen(tabFromHash(hash, holder, openRef.current));
      let id = "";
      try { id = decodeURIComponent(hash.replace(/^#/, "")); } catch { /* a malformed hash names no block: Tổng quan */ }
      setTarget(id && !TABS.some(([t]) => t === id) ? id : null);
    };
    read();
    window.addEventListener("hashchange", read);
    window.addEventListener("popstate", read);  // Back to an entry the tab bar pushed
    return () => { window.removeEventListener("hashchange", read); window.removeEventListener("popstate", read); };
  }, []);

  useEffect(() => {  // the block a hash names, once its tab is showing and the block has loaded (for ten seconds at most)
    const box = panel.current;
    if (!target || !box) return;
    let frame = 0;
    const land = () => {
      const el = document.getElementById(target);
      if (!el || el.offsetParent === null) return false;
      frame = window.requestAnimationFrame(() => el.scrollIntoView({ block: "start" }));
      return true;
    };
    if (land()) return () => window.cancelAnimationFrame(frame);
    const observer = new MutationObserver(() => { if (land()) observer.disconnect(); });
    observer.observe(box, { childList: true, subtree: true });
    const timer = window.setTimeout(() => observer.disconnect(), WAIT_MS);
    return () => { observer.disconnect(); window.clearTimeout(timer); window.cancelAnimationFrame(frame); };
  }, [target, open]);

  const filled = new Set(Object.entries(counts).filter(([, n]) => n > 0).map(([t]) => t));
  const shown = shownTabs(filled, open);
  const label = (id: TabId) => TABS.find(([t]) => t === id)![1];
  const go = (id: TabId) => {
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
    document.getElementById(`stock-tab-${next}`)?.focus();
  }
  return (
    <>
      <div className="tabs stock-tabs" data-sideways-ok role="tablist" aria-label={`Các phần của trang ${symbol}`} onKeyDown={onKey}>
        {shown.map((id) => <button key={id} type="button" role="tab" id={`stock-tab-${id}`} aria-controls="stock-tab-panel"
          aria-selected={open === id} tabIndex={open === id ? 0 : -1} onClick={() => go(id)}>{label(id)}</button>)}
      </div>
      <div role="tabpanel" id="stock-tab-panel" className="tab-panel" aria-labelledby={`stock-tab-${open}`} ref={panel}>
        {open !== ALL && Object.keys(counts).length > 0 && !filled.has(open) && <p className="muted tab-empty">Tab {label(open)} chưa có khối nào cho mã này.</p>}
        <Present.Provider value={present}><OpenTab.Provider value={open}>{children}</OpenTab.Provider></Present.Provider>
      </div>
    </>
  );
}
