import { expect, test } from "@playwright/test";
import { onEachPage, signIn } from "./helpers";

test.beforeEach(async ({ context }) => signIn(context));
// Every page, on a phone and on a wide screen: no box that scrolls sideways (tables read as cards on a phone, bars wrap).
const PAGES = ["/", "/portfolio#tat-ca", "/profile", "/macro#tat-ca", "/market", "/trend#tat-ca", "/value-chains", "/sectors", "/watchlist", "/fair-value", "/earnings#tat-ca", "/events",
  "/funds", "/insights", "/reports", "/loan", "/building", "/journal", "/settings", "/research/FPT#tat-ca", "/thesis/FPT", "/monthly", "/review", "/process", "/allocation"];
for (const width of [375, 1440]) {
  test(`no sideways scroll at ${width}px`, async ({ context }) => {
    test.setTimeout(240000);
    const found: string[] = [];
    await onEachPage(context, { width, height: 900 }, PAGES, async (page, path) => {
      const boxes = await page.evaluate(() => [...document.querySelectorAll("main *")].filter((el) => {
        const s = getComputedStyle(el);
        return (s.overflowX === "auto" || s.overflowX === "scroll") && el.scrollWidth > el.clientWidth + 2 && !el.closest("svg, canvas, [data-sideways-ok]");
      }).map((el) => el.querySelector("table")?.getAttribute("aria-label") ?? el.className));
      const whole = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
      found.push(...boxes.map((b) => `${path}: ${b}`), ...(whole ? [`${path}: the page`] : []));
    });
    expect(found).toEqual([]);
  });
}
