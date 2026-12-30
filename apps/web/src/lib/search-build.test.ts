import { describe, expect, it } from "vitest";
import { buildIndex } from "./search-build";
import { search, type SearchEntry } from "./search";
import { WORDS } from "./search-words";

const { entries, unnamed } = buildIndex();
const index: SearchEntry[] = entries;

describe("the search index", () => {
  it("is the one built from the interface as it is now (after adding or moving a block: npm run search-index)", async () => {
    await expect(`${JSON.stringify(entries, null, 1)}\n`).toMatchFileSnapshot("./search-index.json");
  });

  it("names the headings known only while running, so a new one is looked at", () => {
    expect(unnamed).toMatchInlineSnapshot(`
      [
        "components/accumulation.tsx: <h3>{plan.name}</h3>",
        "components/brief-market.tsx: <h3>{proprietaryHead(market.proprietary)}</h3>",
        "components/building-tool.tsx: <h2>{name ?? "Phương án chưa lưu"}</h2>",
        "components/chart-notes.tsx: <h3>{title}</h3>",
        "components/commitment-book.tsx: <h3>Năm {y.year} <span className="caption">· {y.source}</spa",
        "components/decision-summary.tsx: <h2 id="decision-title" style={{ fontSize: 24, margin: "12px",
        "components/divergence-board.tsx: <h3>{title}</h3>",
        "components/forward-valuation.tsx: <h3>Năm {y.year}: EPS {formatVnd(y.eps)} · BVPS {formatVnd(y",
        "components/history-stats.tsx: <h3>{lg.name} {lg.today && <span className="caption">· hôm n",
        "components/idea-board.tsx: <h3>{col.label} <span className="muted">({col.cards.length})",
        "components/index-delay.tsx: <h3>{r.kind === "low" ? "Đáy" : "Đỉnh"} {dmy(r.on)}, {format",
        "components/indicator-groups.tsx: <h3>{group.ten}</h3>",
        "components/indirect-notes.tsx: <h3>{d.tieu_de} <span className="caption">· {day(d.ngay)}{d.",
        "components/month-check.tsx: <h2 data-testid="mc-lead">{leadText(view)}</h2>",
        "components/month-check.tsx: <h3>{c.name}{c.ticked && <>{" "}<span className="pill good">",
        "components/old-levels.tsx: <h3>{title} ({rows.length})</h3>",
        "components/old-levels.tsx: <h3>{title}</h3>",
        "components/operating-figures.tsx: <h3>{g.name} <span className="caption">— {g.unit} · theo {KI",
        "components/portfolio-process.tsx: <h3>Năm {y.year}{y.partial ? \` (\${dmy(y.from)} đến \${dmy(y.t",
        "components/related-receivables.tsx: <h3>Năm {y.year} <span className="caption">— {y.source}</spa",
        "components/related-receivables.tsx: <h3>{view.years.some((y) => y.year === year.trim()) ? \`Sửa n",
        "components/risk-book.tsx: <h3>{CELL[c].name} <span className="muted">({CELL[c].when})<",
        "components/segment-note.tsx: <h3>{view.tieu_de ?? \`BCTC năm \${view.nam}\`}{view.nguon && <",
        "components/thesis-one-pager.tsx: <h3>{n + 1} · {title}</h3>",
        "components/trend-view.tsx: <h2>{g.label}</h2>",
        "components/trend-view.tsx: <h3>{row.label}</h3>",
        "components/value-chains.tsx: <h3>{chain.name} <span className="caption">({chain.icb})</sp",
        "components/wave-board.tsx: <h3>{title}</h3>",
        "components/week-read.tsx: <h3>{weekText(board.week)}</h3>",
      ]
    `);
  });

  it("holds every title that has other words", () => {
    const titles = new Set(entries.map((e) => e.title));
    expect(Object.keys(WORDS).filter((t) => !titles.has(t))).toEqual([]);
  });

  it("finds each block by its own name, first or among the first when several share it", () => {
    const lost = index.filter((e) => e.level < 3).filter((e) => !search(e.title, index, ["AAA"], "AAA").some((h) => h.title === e.title));
    expect(lost.map((e) => `${e.page} ${e.title}`)).toEqual([]);
  });
});
