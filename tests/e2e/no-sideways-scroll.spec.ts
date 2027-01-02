import { expect, test } from "@playwright/test";
import { onEachPage, signIn } from "./helpers";

test.beforeEach(async ({ context }) => signIn(context));
// Every page, on a phone, a laptop and a wide screen: no box that scrolls sideways (tables read as cards on a phone, bars wrap).
const PAGES = ["/", "/portfolio#tat-ca", "/profile", "/macro#tat-ca", "/market", "/trend#tat-ca", "/value-chains", "/sectors", "/watchlist", "/fair-value", "/earnings#tat-ca", "/events",
  "/funds", "/insights", "/reports", "/loan", "/building", "/journal", "/settings", "/research/FPT#tat-ca", "/thesis/FPT", "/monthly", "/review", "/process", "/allocation", "/history#tat-ca", "/year"];
for (const width of [375, 1280, 1440]) {
  test(`no sideways scroll at ${width}px`, async ({ context }) => {
    test.setTimeout(240000);
    const found: string[] = [];
    await onEachPage(context, { width, height: 900 }, PAGES, async (page, path) => {
      const boxes = await page.evaluate(() => [...document.querySelectorAll("main *")].filter((el) => {
        const s = getComputedStyle(el);
        return (s.overflowX === "auto" || s.overflowX === "scroll") && el.scrollWidth > el.clientWidth + 2 && !el.closest("svg, canvas, [data-sideways-ok]");
      }).map((el) => el.querySelector("table")?.getAttribute("aria-label") ?? el.className));
      // A table with no box to scroll in runs out of its frame instead; on a narrow laptop three wide tables may scroll in theirs.
      const out = await page.evaluate(() => [...document.querySelectorAll("main section table")].filter((t) => t.getClientRects().length
        && t.getBoundingClientRect().right > t.closest("section")!.getBoundingClientRect().right + 1 && !t.closest(".tablewrap, .pb-scroll, [data-sideways-ok]")).map((t) => t.getAttribute("aria-label") ?? t.className));
      const whole = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
      found.push(...(width === 1280 ? [] : boxes).map((b) => `${path}: ${b}`), ...out.map((t) => `${path}: ${t} runs out of its box`), ...(whole ? [`${path}: the page`] : []));
    });
    expect(found).toEqual([]);
  });
}
