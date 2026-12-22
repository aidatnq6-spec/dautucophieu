"use client";
import { createContext, useContext, useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { ALL, TABS, placeOf, shownTabs, tabFromHash, type Block, type TabId } from "../lib/stock-tabs";

const OpenTab = createContext<TabId>(ALL);  // outside the tabs (the page failed to load its profile) every part shows

/** One block of a ticker's page: shown when its tab (or Tất cả) is open, in the tab's own order; Tất cả keeps the page order. */
export function TabPart({ block, children }: { block: Block; children: ReactNode }) {
  const open = useContext(OpenTab);
  const { tab, order } = placeOf(block);
  return <div className="tab-part" data-tab={tab} hidden={open !== ALL && open !== tab} style={open === ALL ? undefined : { order }}>{children}</div>;
}

const holder = (id: string) => (document.getElementById(id)?.closest<HTMLElement>("[data-tab]")?.dataset.tab as TabId | undefined) ?? null;

/** The tab bar and the panel of a ticker's page. The open tab is the hash, so a tab has its own address and Back returns to the tab
 * before; a hash naming a block opens the tab that holds it and scrolls to it. Tabs with no block on the page are left out of the bar. */
export function StockTabs({ symbol, children }: { symbol: string; children: ReactNode }) {
  const [open, setOpen] = useState<TabId>("tong-quan");
  const [target, setTarget] = useState<string | null>(null);
  const [filled, setFilled] = useState<ReadonlySet<string>>(new Set());
  const openRef = useRef(open);
  const panel = useRef<HTMLDivElement>(null);

  useEffect(() => { openRef.current = open; }, [open]);
  useEffect(() => {
    const read = () => {
      const hash = window.location.hash;
      const tab = tabFromHash(hash, holder, openRef.current);
      setOpen(tab);
      let id = "";
      try { id = decodeURIComponent(hash.replace(/^#/, "")); } catch { /* a malformed hash names no block: Tổng quan */ }
      setTarget(id && !TABS.some(([t]) => t === id) && document.getElementById(id) ? id : null);
    };
    read();
    window.addEventListener("hashchange", read);
    window.addEventListener("popstate", read);  // Back to an entry the tab bar pushed
    return () => { window.removeEventListener("hashchange", read); window.removeEventListener("popstate", read); };
  }, []);

  useEffect(() => {  // the block a hash names, once its tab is showing
    if (!target) return;
    const frame = window.requestAnimationFrame(() => document.getElementById(target)?.scrollIntoView({ block: "start" }));
    return () => window.cancelAnimationFrame(frame);
  }, [target, open]);

  useEffect(() => {  // blocks load at different times and some draw nothing (no data, another kind of company): follow the page
    const box = panel.current;
    if (!box) return;
    const scan = () => {
      const next = new Set(Array.from(box.querySelectorAll<HTMLElement>(":scope > [data-tab]")).filter((p) => p.childElementCount > 0).map((p) => p.dataset.tab!));
      setFilled((prev) => (prev.size === next.size && [...next].every((t) => prev.has(t)) ? prev : next));
    };
    scan();
    const observer = new MutationObserver(scan);
    observer.observe(box, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, []);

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
        {open !== ALL && !filled.has(open) && <p className="muted tab-empty">Tab {label(open)} chưa có khối nào cho mã này.</p>}
        <OpenTab.Provider value={open}>{children}</OpenTab.Provider>
      </div>
    </>
  );
}
