import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Các lần MA50 cắt MA200 của VN-Index (DHE Bài 03, spec 2026-12-27).
test("the crosses stand beside the lesson's two laws, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.route("**/api/internal/history-stats/crosses", (route) => route.fulfill({ json: { reason: null, ...{ date: "2026-12-25", close: 1573.14, fast: 1690.37, slow: 1765.95, range: [18, 30], rows: [
      { kind: "up", on: "2025-02-21", close: 1296.75, open: false, months: 18.5, change: 0.4048, after: 0.4351 }, { kind: "down", on: "2026-09-07", close: 1821.64, open: true, months: 3.6, change: -0.1364, after: null }],
    up: { count: 14, done: 14, in_range: 3, shortest: 0.1, longest: 26, known: 14, rose: 11, median: 0.0785 }, down: { count: 14, done: 13, in_range: 0, shortest: 0.4, longest: 12.9, known: 13, rose: 12, median: 0.1339 },
    usual: { median: 0.0808, rose: 0.6749 }, falls: [{ from: "2009-10-22", to: "2009-12-17", downs: 0 }, { from: "2010-05-06", to: "2012-01-06", downs: 2 }] } } }));
  await page.goto("/history#chu-ky");
  const box = page.getByRole("region", { name: "Các lần MA50 cắt MA200 của VN-Index" });
  await expect(box.getByTestId("ix-now")).toContainText("ngày 07/09/2026");
  await expect(box.getByTestId("ix-laws")).toContainText("3/14 lần");
  await box.getByText("Xem 2 lần cắt").click();
  await expect(box.getByRole("table")).toContainText("chưa tới");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
