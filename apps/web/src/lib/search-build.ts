/** Builds the search index from the source of the interface (spec 2026-12-27-tim-kiem): from each page, through its components, every heading
 * with the page and tab it is shown on and the captions around it. Run by search-build.test.ts only; the application reads the stored file. */
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import ts from "typescript";
import { pageLabel } from "../components/app-nav";
import { EARNINGS_TABS } from "./earnings-tabs";
import { HISTORY_TABS } from "./history-tabs";
import { MACRO_TABS } from "./macro-tabs";
import { placeOf, type TabSet } from "./page-tabs";
import { PORTFOLIO_TABS } from "./portfolio-tabs";
import { PROCESS_TABS } from "./process-tabs";
import type { SearchEntry } from "./search";
import { STOCK_TABS } from "./stock-tabs";
import { TREND_TABS } from "./trend-tabs";

const APP = resolve("src/app/(private)");
const SETS: Record<string, TabSet> = { "/portfolio": PORTFOLIO_TABS, "/macro": MACRO_TABS, "/earnings": EARNINGS_TABS, "/process": PROCESS_TABS, "/trend": TREND_TABS, "/history": HISTORY_TABS, "/research/*": STOCK_TABS };
const SKIPPED = new Set(["/onboarding", "/research"]);  // setting up once, and the list of tickers reached from Theo dõi
const TEXT_AT_MOST = 700;

type Fn = ts.FunctionLikeDeclaration;
type Source = { file: string; functions: Map<string, Fn>; imports: Map<string, string>; constants: Map<string, string[][]> };
type Place = { page: string; tab?: string; tabLabel?: string; section: { entry?: SearchEntry; before: string[] }; props: Map<string, string>; source: Source; stack: ReadonlySet<Fn> };

const sources = new Map<string, Source>();

function read(file: string): Source {
  const known = sources.get(file);
  if (known) return known;
  const tree = ts.createSourceFile(file, readFileSync(file, "utf8"), ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  const out: Source = { file, functions: new Map(), imports: new Map(), constants: new Map() };
  for (const s of tree.statements) {
    if (ts.isImportDeclaration(s) && ts.isStringLiteral(s.moduleSpecifier) && s.moduleSpecifier.text.startsWith(".")) {
      const at = [".tsx", ".ts"].map((e) => resolve(dirname(file), (s.moduleSpecifier as ts.StringLiteral).text + e)).find((f) => existsSync(f));
      const names = s.importClause?.namedBindings;
      if (at && names && ts.isNamedImports(names)) for (const n of names.elements) out.imports.set(n.name.text, at);
    }
    if (ts.isFunctionDeclaration(s)) out.functions.set(s.name?.text ?? "default", s);
    if (ts.isFunctionDeclaration(s) && s.modifiers?.some((m) => m.kind === ts.SyntaxKind.DefaultKeyword)) out.functions.set("default", s);
    if (ts.isVariableStatement(s)) for (const d of s.declarationList.declarations) {
      if (!ts.isIdentifier(d.name) || !d.initializer) continue;
      if (ts.isArrowFunction(d.initializer)) out.functions.set(d.name.text, d.initializer);
      const list = ts.isAsExpression(d.initializer) ? d.initializer.expression : d.initializer;  // const TABS = [["id", "Label"], …] as const
      if (ts.isArrayLiteralExpression(list)) out.constants.set(d.name.text, list.elements.filter(ts.isArrayLiteralExpression)
        .map((e) => e.elements.filter(ts.isStringLiteral).map((x) => x.text)));
    }
  }
  sources.set(file, out);
  return out;
}

const HOLE = "\u0001";  // stands where a title has something known only while running
const tidy = (s: string) => s.replace(/&amp;/g, "&").replace(/&nbsp;/g, " ").replace(/&[lr]dquo;|&quot;/g, '"').replace(/&gt;/g, ">").replace(/&lt;/g, "<").normalize("NFC").replace(/\s+/g, " ").trim();
const attributes = (n: ts.JsxOpeningLikeElement) => new Map(n.attributes.properties.flatMap((a) => {
  if (!ts.isJsxAttribute(a) || !a.initializer) return [];
  const value = ts.isStringLiteral(a.initializer) ? a.initializer : ts.isJsxExpression(a.initializer) ? a.initializer.expression : undefined;
  return value && ts.isStringLiteralLike(value) ? [[a.name.getText(), value.text] as [string, string]] : [];
}));

/** What a heading always says: the part before anything known only while running, or its longest part; null when no part has two words. */
function named(text: string): string | null {
  const parts = text.split(HOLE).map((p) => p.replace(/^[^\p{L}\p{N}"]+/u, "").replace(/[\s:·—/(,]+$/u, "").trim());
  if (parts.length === 1) return parts[0] || null;
  const long = parts.filter((p) => (p.match(/[\p{L}\p{N}]+/gu) ?? []).length >= 2);
  return long.length ? (long[0] === parts[0] ? parts[0] : long.sort((a, b) => b.length - a.length)[0]) : null;
}

/** The words a reader sees in an element; with `holes`, a mark where something is known only while running. */
function words(node: ts.Node, props: Map<string, string>, holes: boolean): string {
  let out = "";
  const visit = (n: ts.Node): void => {
    if (ts.isJsxText(n)) { out += n.text; return; }
    if (ts.isJsxExpression(n)) {
      const e = n.expression;
      if (!e) return;  // a comment
      if (ts.isStringLiteralLike(e)) { out += e.text; return; }
      if (ts.isIdentifier(e) && props.has(e.text)) { out += props.get(e.text); return; }
      if (holes) { out += HOLE; return; }
      out += " ";
      e.forEachChild(function inner(c) { if (ts.isJsxText(c)) out += ` ${c.text} `; else c.forEachChild(inner); });
      return;
    }
    if (ts.isJsxAttributes(n) || (ts.isJsxElement(n) && n.openingElement.tagName.getText() === "button")) return;
    n.forEachChild(visit);
  };
  node.forEachChild(visit);
  return tidy(out);
}

export function buildIndex(): { entries: SearchEntry[]; unnamed: string[] } {
  const entries: SearchEntry[] = [], unnamed = new Set<string>();

  function add(title: string, level: 2 | 3, at: Place): SearchEntry {
    const same = entries.find((e) => e.title === title && e.page === at.page && e.tab === at.tab);
    if (same) return same;
    const entry: SearchEntry = { title, level, page: at.page, label: label(at.page), ...(at.tab ? { tab: at.tab, tabLabel: at.tabLabel } : {}), text: "" };
    entries.push(entry);
    return entry;
  }

  function visit(node: ts.Node, at: Place): void {
    const open = ts.isJsxElement(node) ? node.openingElement : ts.isJsxSelfClosingElement(node) ? node : null;
    if (!open) { node.forEachChild((c) => visit(c, at)); return; }
    const tag = open.tagName.getText(), attrs = attributes(open);
    if (tag === "h2" || tag === "h3") {
      const title = named(words(node, at.props, true));
      if (title === null) { unnamed.add(`${relative(resolve("src"), at.source.file).replace(/\\/g, "/")}: ${node.getText().replace(/\s+/g, " ").slice(0, 60)}`); return; }
      const entry = add(title, tag === "h2" ? 2 : 3, at);
      if (tag === "h2") { at.section.entry = entry; note(entry, at.section.before.splice(0).join(" ")); }
      return;
    }
    if (tag === "p" && /\b(caption|muted)\b/.test(attrs.get("className") ?? "")) {
      const text = words(node, at.props, false);
      if (at.section.entry) note(at.section.entry, text); else at.section.before.push(text);
      return;
    }
    let next = at;
    if (tag === "section") next = { ...at, section: { before: [] } };
    if (attrs.get("id")?.startsWith("panel-")) {  // Hồ sơ & rủi ro, Vay & bất động sản: the tab is in the query
      const id = attrs.get("id")!.slice(6), name = at.source.constants.get("TABS")?.find(([t]) => t === id)?.[1];
      next = { ...at, tab: `?tab=${id}`, tabLabel: name };
    }
    const set = SETS[at.page];
    if (tag === "TabPart" && set && attrs.has("block")) {
      const { tab } = placeOf(set, attrs.get("block")!);
      next = { ...at, tab: `#${tab}`, tabLabel: set.tabs.find(([t]) => t === tab)![1], section: { before: [] } };
    } else if (/^[A-Z]/.test(tag)) enter(tag, attrs, at);
    if (ts.isJsxElement(node)) node.children.forEach((c) => visit(c, next));
    open.attributes.forEachChild((c) => visit(c, next));  // a block handed over as an attribute
  }

  function enter(name: string, props: Map<string, string>, at: Place): void {
    const file = at.source.functions.has(name) ? at.source.file : at.source.imports.get(name);
    const source = file ? read(file) : undefined, fn = source?.functions.get(name);
    if (!source || !fn?.body || at.stack.has(fn)) return;
    const known = new Map(props);
    if (ts.isBlock(fn.body)) for (const s of fn.body.statements) if (ts.isVariableStatement(s)) for (const d of s.declarationList.declarations)
      if (ts.isIdentifier(d.name) && d.initializer && ts.isStringLiteral(d.initializer)) known.set(d.name.text, d.initializer.text);  // const title = "…"
    visit(fn.body, { ...at, source, props: known, stack: new Set([...at.stack, fn]) });
  }

  for (const file of pages(APP)) {
    const page = `/${relative(APP, dirname(file)).replace(/\\/g, "/")}`.replace(/\[[^\]]+\]/g, "*");
    if (SKIPPED.has(page)) continue;
    const source = read(file);
    if (/\bredirect\(/.test(readFileSync(file, "utf8")) && !/<h1/.test(readFileSync(file, "utf8"))) continue;  // an old address
    enter("default", new Map(), { page, section: { before: [] }, props: new Map(), source, stack: new Set() });
    entries.push({ title: label(page), level: 1, page, label: label(page), text: "" });
  }
  const order = (e: SearchEntry) => e.page + (e.tab ?? "");
  return { entries: entries.filter((e) => e.title).sort((a, b) => (order(a) < order(b) ? -1 : order(a) > order(b) ? 1 : 0)), unnamed: [...unnamed].sort() };
}

const OUTSIDE_MENU: Record<string, string> = { "/monthly": "Bản tổng kết tháng để in", "/research/*": "Trang mã", "/thesis/*": "Luận điểm 1 trang", "/reports/*": "Bản tin mới nhất" };
const label = (page: string) => OUTSIDE_MENU[page] ?? pageLabel(page);
const note = (entry: SearchEntry, text: string) => { if (text && !entry.text.includes(text)) entry.text = `${entry.text} ${text}`.trim().slice(0, TEXT_AT_MOST); };
const pages = (dir: string): string[] => readdirSync(dir).sort().flatMap((f) => { const p = join(dir, f); return statSync(p).isDirectory() ? pages(p) : f === "page.tsx" ? [p] : []; });
