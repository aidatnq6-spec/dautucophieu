import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Chu kỳ VN-Index bằng ngày thật (DHE Bài 02, spec 2026-12-27).
test("the index's large rises and falls stand with their dates and today's place, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.route("**/api/internal/history-stats/cycles", (route) => route.fulfill({ json: { reason: null, turn: 0.25, low_gaps: [32],
    legs: [{ kind: "rise", from: { date: "2020-03-24", close: 659.21 }, to: { date: "2022-01-06", close: 1528.57 }, change: 1.3188, months: 21 },
      { kind: "fall", from: { date: "2022-01-06", close: 1528.57 }, to: { date: "2022-11-15", close: 911.9 }, change: -0.4034, months: 10 }],
    spread: { rise: { count: 1, shortest: 21, longest: 21 }, fall: { count: 1, shortest: 10, longest: 10 } },
    now: { kind: "rise", from: { date: "2022-11-15", close: 911.9 }, extreme: { date: "2026-05-18", close: 1927.94 }, date: "2026-12-25", close: 1573.14, months: 49, change: 0.7251, off: -0.184, ends_at: 1445.96 } } }));
  await page.goto("/history#chu-ky");
  const box = page.getByRole("region", { name: "Chu kỳ VN-Index bằng ngày thật" });
  await expect(box.getByTestId("ic-now")).toContainText("đã được 49 tháng");
  await expect(box.getByTestId("ic-spread")).toContainText("Quá ít lần");
  await expect(box.getByRole("table")).toContainText("+132%");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
