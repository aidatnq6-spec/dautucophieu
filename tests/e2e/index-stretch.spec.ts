import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Các đợt Stochastic tháng cao của VN-Index (DHE cao cấp, Bài 03, spec 2026-12-28).
test("the spells of a high monthly Stochastic stand beside the lesson, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.route("**/api/internal/history-stats/stretch", (route) => route.fulfill({ json: { reason: null, since: "2001-10", month: "2026-11", now: 91.2, line: 85, count: 2, longest: 22,
    spells: [{ from: "2016-07", to: "2018-04", open: false, months: 22, change: 0.6103, after3: 0.0361, after12: 0.2013 }, { from: "2026-10", to: "2026-11", open: true, months: 2, change: 0.01, after3: null, after12: null }],
    hot: { n: 86, median: 0.0192, rose: 0.5814 }, usual: { n: 299, median: 0.0123, rose: 0.5619 } } }));
  await page.goto("/history#chu-ky");
  const box = page.getByRole("region", { name: "Các đợt Stochastic tháng cao của VN-Index" });
  await expect(box.getByTestId("is-now")).toContainText("trong vùng từ 85 đã 2 tháng");
  await expect(box.getByTestId("is-texts")).toContainText("1/1 đợt");
  await box.getByText("Xem 2 đợt").click();
  await expect(box.getByRole("table")).toContainText("10/2026 đến nay");
  await expect(box.getByRole("table")).toContainText("chưa tới");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
