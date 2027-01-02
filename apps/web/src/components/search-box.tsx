"use client";
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Search, X } from "lucide-react";
import { api } from "../lib/api";
import { search, type SearchEntry, type SearchHit } from "../lib/search";
import { addressed, locate, MISSING } from "../lib/search-go";
import { loadIndex } from "../lib/search-load";
import { VoiceButton, type Heard } from "./voice-button";

const LAST = "last-ticker";

function lastTicker(): string | null {
  try { return window.localStorage.getItem(LAST); } catch { return null; }
}

const OPEN = "search-open";

/** The button that opens the search: wide above the page (SearchBox), short beside the app's name on a phone (layout.tsx). One of the two shows. */
export function SearchButton({ label }: { label: string }) {
  return (
    <button type="button" className="search-open" aria-label="Tìm trong phần mềm" aria-keyshortcuts="Control+K" onClick={() => window.dispatchEvent(new Event(OPEN))}>
      <Search size={18} aria-hidden="true" /><span>{label}</span><kbd>Ctrl K</kbd></button>
  );
}

/** Tìm kiếm: a bar that stays above every page (owner, 02/01/2027; before, a line of the menu) and Ctrl+K; finds a page, a block or a ticker by words and leads to it. */
export function SearchBox() {
  const router = useRouter(), path = usePathname();
  const dialog = useRef<HTMLDialogElement>(null);
  const [text, setText] = useState("");
  const [at, setAt] = useState(0);
  const [index, setIndex] = useState<SearchEntry[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [symbols, setSymbols] = useState<string[] | null>(null);  // null until the list has come, or has failed to
  const [entered, setEntered] = useState(false);  // Enter pressed while the index or the tickers were still coming
  const [last, setLast] = useState<string | null>(null);
  const [missing, setMissing] = useState<string | null>(null);
  const [shown, setShown] = useState(0);  // 0 while closed: closing the box also ends a recording
  const [note, setNote] = useState("");
  const [choices, setChoices] = useState<Heard["choices"]>([]);
  const input = useRef<HTMLInputElement>(null);

  const show = () => {
    if (!dialog.current || dialog.current.open) return;
    setText(""); setAt(0); setNote(""); setChoices([]); setShown((n) => n + 1); setMissing(null); setEntered(false); setLast(lastTicker()); setFailed(false);
    dialog.current.showModal();
    if (!index) loadIndex().then(setIndex, () => setFailed(true));
    if (!symbols?.length) api<{ rows: { ticker: string }[] }>("watchlist").then((w) => setSymbols(w.rows.map((r) => r.ticker)), () => setSymbols([]));  // blocks are found without it
  };
  const latest = useRef(show);
  useEffect(() => { latest.current = show; });
  useEffect(() => {
    const onKey = (e: globalThis.KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey || e.key.toLowerCase() !== "k") return;
      e.preventDefault();
      latest.current();
    };
    const onOpen = () => latest.current();
    const onMissing = (e: Event) => setMissing((e as CustomEvent<string>).detail);
    window.addEventListener("keydown", onKey);
    window.addEventListener(OPEN, onOpen);
    window.addEventListener(MISSING, onMissing);
    return () => { window.removeEventListener("keydown", onKey); window.removeEventListener(OPEN, onOpen); window.removeEventListener(MISSING, onMissing); };
  }, []);
  useEffect(() => {
    const symbol = /^\/(?:research|thesis)\/([A-Z0-9]+)$/.exec(path)?.[1];
    if (symbol) try { window.localStorage.setItem(LAST, symbol); } catch { /* private window: the first watched ticker is used */ }
  }, [path]);

  const hits = useMemo(() => (index ? search(text, index, symbols ?? [], last ?? symbols?.[0] ?? null) : []), [text, index, symbols, last]);
  const chosen = Math.min(at, Math.max(0, hits.length - 1));
  const go = async (found: SearchHit) => {
    dialog.current?.close();
    const hit = await addressed(found);
    router.push(hit.href);
    locate(hit);
  };
  const coming = !failed && text.trim() !== "" && (!index || (!symbols && /^[a-z0-9]{3}(\s|$)/i.test(text.trim())));  // may be a ticker: wait for the list
  const kept = useRef(() => {});
  useEffect(() => { kept.current = () => { setEntered(false); if (hits[0]) void go(hits[0]); }; });
  useEffect(() => { if (entered && !coming) kept.current(); }, [entered, coming]);
  const onKey = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.nativeEvent.isComposing) return;  // a Vietnamese keyboard still putting the word together
    if (e.key === "Enter") { e.preventDefault(); if (coming) setEntered(true); else if (hits[chosen]) void go(hits[chosen]); return; }
    const step = e.key === "ArrowDown" ? 1 : e.key === "ArrowUp" ? -1 : 0;
    if (!step || !hits.length) return;
    e.preventDefault();
    setAt((chosen + step + hits.length) % hits.length);
  };
  const put = (words: string) => { setText(words); setAt(0); setEntered(false); setNote(""); setChoices([]); input.current?.focus(); };
  return (
    <>
      <div className="top-bar"><SearchButton label="Tìm mã, trang hoặc khối…" /></div>
      <dialog ref={dialog} className="search-box" aria-label="Tìm trong phần mềm" onClose={() => setShown(0)} onClick={(e) => { if (e.target === e.currentTarget) e.currentTarget.close(); }}>
        <div className="search-in">
          <div className="search-line"><Search size={18} aria-hidden="true" />
            <input ref={input} autoFocus role="combobox" aria-label="Từ khóa" aria-expanded={hits.length > 0} aria-controls="search-hits" aria-autocomplete="list"
              aria-activedescendant={hits.length ? `search-hit-${chosen}` : undefined} autoComplete="off" spellCheck={false} maxLength={80}
              placeholder="TARA, tồn kho, HPG…" value={text} onChange={(e) => { setText(e.target.value); setAt(0); setEntered(false); setNote(""); setChoices([]); }} onKeyDown={onKey} />
            {shown > 0 && <VoiceButton key={shown} label="Nói để tìm" onNote={setNote} onHeard={(h) => { put(h.text.slice(0, 80)); setChoices(h.choices); }} />}
            <button type="button" className="btn text" aria-label="Đóng tìm kiếm" onClick={() => dialog.current?.close()}><X size={18} aria-hidden="true" /></button></div>
          {choices.length > 0 && <div className="actions voice-choices" role="group" aria-label="Chọn mã bạn đã nói"><span>Chưa nghe rõ mã, bạn nói mã nào?</span>
            {choices.map((c) => <button key={c.symbol} type="button" className="btn" onClick={() => put(c.text)}>{c.symbol}</button>)}</div>}
          <ul id="search-hits" role="listbox" aria-label="Kết quả">
            {hits.map((h, i) => <li key={`${h.href}|${h.title}`} id={`search-hit-${i}`} role="option" aria-selected={i === chosen}
              onMouseMove={() => { if (i !== chosen) setAt(i); }} onClick={() => void go(h)}>
              <strong>{h.title}</strong><span className="search-where">{h.where}</span>{h.snippet && <span className="search-snippet">{h.snippet}</span>}</li>)}
          </ul>
          <p className="muted search-note" role="status">{note || (failed ? "Chưa tải được danh mục tìm kiếm; tải lại trang rồi thử lại."
            : !text.trim() ? "Gõ tên khối, từ khóa hoặc mã. Không cần dấu."
            : coming && (entered || !index) ? "Đang tải danh mục…" : hits.length || choices.length ? "" : "Không thấy khối nào có từ này.")}</p>
        </div>
      </dialog>
      {missing && <div className="search-missing" role="status"><p>Khối “{missing}” đang không hiện trên trang này, thường vì chưa có số liệu.</p>
        <button type="button" className="btn text" aria-label="Đóng thông báo" onClick={() => setMissing(null)}><X size={16} aria-hidden="true" /></button></div>}
    </>
  );
}
