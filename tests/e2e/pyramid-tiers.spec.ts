import { expect, test } from "@playwright/test";
import { call, seedOwner, signIn } from "./helpers";

// Tháp 5 tầng (spec 2026-12-26 WI buổi 2): all that is owned on five tiers, with a verdict or the reason there is none.
test("the tiers show with a verdict or what is missing, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  await page.goto("/profile?tab=tai-san");
  const budget = await (await call(page, "GET", "equity-budget")).json();
  if (!budget.budget?.pyramid) expect((await call(page, "PUT", "equity-budget", { layers: { deposit: "600000000", bond: "0", gold: "50000000", crypto: "0" }, reserve: "0",
    expected_version: budget.version, request_id: `at-eb-${Date.now()}` })).ok()).toBe(true);
  await page.reload();
  const box = page.getByRole("region", { name: "Tháp 5 tầng" });
  await expect(box.getByTestId("at-verdict")).toHaveText(/^(Tháp đang lộn ngược|Tháp đứng vững|Chưa kết luận được): /);
  const table = box.getByRole("table", { name: "Tài sản theo 5 tầng" });
  await expect(table.locator("tbody tr")).toHaveCount(5);
  await expect(table.getByRole("row", { name: /3\. Mang lại thu nhập/ })).toContainText("tiền gửi");
  await page.setViewportSize({ width: 375, height: 900 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
