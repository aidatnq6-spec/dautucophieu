"use client";
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";

const MIN_SECTIONS = 3;

function headings(main: HTMLElement): HTMLHeadingElement[] {
  return Array.from(main.querySelectorAll<HTMLHeadingElement>("h2")).filter((h) => !h.closest(".page-jumps") && h.textContent?.trim() && h.offsetParent !== null)  // not the parts of a page that are hidden
    .map((h) => ({ h, top: h.getBoundingClientRect().top })).sort((a, b) => a.top - b.top).map(({ h }) => h);  // as laid out: a tab orders its blocks itself
}

const FOLLOW_MS = 10_000, SETTLED_MS = 1000;

/** Sections above the target can still be loading while the page scrolls to it and push it down (or up) by the time the scroll
 * stops: once the page has stood still for a few frames, jump again if the target moved; done once it has stayed put for a second,
 * after ten seconds, or as soon as the reader scrolls by themselves. */
export function follow(target: HTMLElement, settledMs = SETTLED_MS): () => void {
  const started = Date.now();
  const at = () => target.getBoundingClientRect().top + window.scrollY;
  let aimed = at(), last = -1, still = 0, frame = 0, settled = Date.now();
  const stop = () => {
    window.cancelAnimationFrame(frame);
    for (const e of ["wheel", "touchstart", "keydown"] as const) window.removeEventListener(e, stop);
  };
  const check = () => {
    const now = Date.now();
    if (now - started > FOLLOW_MS) return stop();
    still = window.scrollY === last ? still + 1 : 0;
    last = window.scrollY;
    const moved = Math.abs(at() - aimed) > 2;
    if (still === 0 || moved) settled = now;
    else if (now - settled > settledMs) return stop();
    if (still >= 3 && moved) {
      target.scrollIntoView({ behavior: "auto", block: "start" });
      aimed = at();
      still = 0;
    }
    frame = window.requestAnimationFrame(check);
  };
  for (const e of ["wheel", "touchstart", "keydown"] as const) window.addEventListener(e, stop, { passive: true, once: true });
  frame = window.requestAnimationFrame(check);
  return stop;
}

/**
 * Shortcuts to the sections of the current page, read from its h2 headings (sections load at different times, so the list
 * follows the page as it fills in). Shown only on pages with at least three sections.
 */
export function PageJumps() {
  const path = usePathname();
  const [titles, setTitles] = useState<string[]>([]);
  const [current, setCurrent] = useState(-1);
  const ref = useRef<HTMLElement | null>(null);
  useEffect(() => {
    const main = document.getElementById("main");
    if (!main) return;
    let timer: number | undefined;
    const scan = () => {
      const next = headings(main).map((h) => h.textContent!.trim());
      setTitles((prev) => (prev.length === next.length && prev.every((t, i) => t === next[i]) ? prev : next));
    };
    scan();
    const observer = new MutationObserver((records) => {
      if (records.every((r) => ref.current?.contains(r.target))) return;  // our own strip changing is not a page change
      window.clearTimeout(timer);
      timer = window.setTimeout(scan, 150);
    });
    observer.observe(main, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["hidden"] });
    return () => { observer.disconnect(); window.clearTimeout(timer); };
  }, [path]);
  useEffect(() => {  // the section being read: the last heading that has reached the top of the window (below the strip)
    const main = document.getElementById("main");
    if (!main || titles.length < MIN_SECTIONS) return;
    let frame = 0;
    const update = () => {
      frame = 0;
      const line = (ref.current?.getBoundingClientRect().bottom ?? 0) + 24;
      const list = headings(main);
      let at = -1;
      list.forEach((h, i) => { if (h.getBoundingClientRect().top <= line) at = i; });
      setCurrent(at);
      const button = at >= 0 ? ref.current?.querySelectorAll("button")[at] : undefined;
      const strip = ref.current;
      if (button && strip && strip.scrollWidth > strip.clientWidth) {  // keep the highlighted shortcut in view on a long strip
        const left = button.offsetLeft - strip.offsetLeft;
        if (left < strip.scrollLeft || left + button.offsetWidth > strip.scrollLeft + strip.clientWidth) strip.scrollLeft = left - 16;
      }
    };
    const onScroll = () => { if (!frame) frame = window.requestAnimationFrame(update); };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => { window.removeEventListener("scroll", onScroll); if (frame) window.cancelAnimationFrame(frame); };
  }, [titles]);
  const shown = titles.length >= MIN_SECTIONS;
  useEffect(() => {  // one or two rows of shortcuts stay at the top: a heading scrolled to stops below them, not under them
    const strip = ref.current, root = document.documentElement;
    if (!shown || !strip) return;
    const measure = () => root.style.setProperty("--strip", `${strip.offsetHeight}px`);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(strip);
    return () => { observer.disconnect(); root.style.removeProperty("--strip"); };
  }, [shown]);
  if (!shown) return null;
  function go(index: number) {
    // by name, not by place: a section that has just loaded above can add headings before the strip has caught up with them
    const main = document.getElementById("main");
    const title = titles[index];
    const nth = titles.slice(0, index).filter((t) => t === title).length;
    const target = main ? headings(main).filter((h) => h.textContent!.trim() === title)[nth] : undefined;
    if (!target) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    target.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
    follow(target);
  }
  return (
    <nav className="page-jumps" aria-label="Trên trang này" ref={ref}>
      {titles.map((t, i) => <button key={`${i}-${t}`} type="button" aria-current={i === current ? "true" : undefined} onClick={() => go(i)}>{t}</button>)}
    </nav>
  );
}
