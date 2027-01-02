import { expect, test } from "@playwright/test";
import { onEachPage, signIn } from "./helpers";

test.beforeEach(async ({ context }) => signIn(context));
// The robot and the two arrows float over the page; on a computer none may lie over something to press, wherever the page is scrolled.
for (const width of [1280, 1440, 1920]) {
  test(`no round button covers a control at ${width}px`, async ({ context }) => {
    test.setTimeout(120000);
    const found: string[] = [];
    await onEachPage(context, { width, height: 900 }, ["/", "/fair-value", "/watchlist", "/macro", "/settings", "/allocation"], async (page, path) => {
      found.push(...(await page.evaluate(() => {
        const round = [...document.querySelectorAll(".as-fab, .to-top, .to-bottom")].map((b) => b.getBoundingClientRect());
        return [...document.querySelectorAll("main :is(button, a, input, select)")].filter((c) => {
          const r = c.getBoundingClientRect();  // the page scrolls up and down only, so sharing any width means meeting at some point
          return r.width > 0 && round.some((b) => r.right > b.left && r.left < b.right);
        }).map((c) => (c.textContent || c.getAttribute("aria-label") || c.tagName).trim().slice(0, 30));
      })).map((c) => `${path}: ${c}`));
    });
    expect(found).toEqual([]);
  });
}
test("on a phone the end of the page stays clear of the round buttons", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/fair-value");
  await page.waitForLoadState("networkidle");
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  const gap = await page.evaluate(() => document.querySelector(".as-fab")!.getBoundingClientRect().top - Math.max(...[...document.querySelectorAll("main section")].map((s) => s.getBoundingClientRect().bottom)));
  expect(gap).toBeGreaterThanOrEqual(0);
});
