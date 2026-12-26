import { expect, test } from "@playwright/test";
import { call, seedOwner, signIn } from "./helpers";

// Kế hoạch và thực tế (spec 2026-12-26 WI buổi 2): the plan is fixed from today's capital, kept after a reload, and fixing it again keeps the old one.
test("the plan is fixed, survives a reload, keeps the earlier one and fits a phone", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  await page.goto("/profile?tab=dong-tien");
  const budget = await (await call(page, "GET", "equity-budget")).json();
  if (!budget.budget?.pyramid) expect((await call(page, "PUT", "equity-budget", { layers: { deposit: "600000000", bond: "0", gold: "50000000", crypto: "0" }, reserve: "0",
    expected_version: budget.version, request_id: `wp-eb-${Date.now()}` })).ok()).toBe(true);
  const goal = await (await call(page, "GET", "passive-income")).json();
  if (!goal.goal) expect((await call(page, "PUT", "passive-income", { target: "10000000", rate: "6", expected_version: goal.version, request_id: `wp-pi-${Date.now()}` })).ok()).toBe(true);
  await page.reload();
  const box = page.getByRole("region", { name: "Kế hoạch và thực tế" });
  const fix = async (rate: string) => {
    await box.getByRole("button", { name: /^Chốt (lại )?kế hoạch$/ }).click();
    await box.getByLabel("Góp mỗi tháng (đ)").fill("5000000");
    await box.getByLabel("Lợi suất kế hoạch (%/năm)").fill(rate);
    await box.getByRole("button", { name: "Lưu kế hoạch" }).click();
    await expect(box.getByTestId("wp-plan")).toContainText(`lợi suất giả định ${rate}%/năm`);
  };
  await fix("7");
  await expect(box.getByTestId("wp-plan")).toContainText("góp 5.000.000 đ/tháng");
  await expect(box.getByTestId("wp-headline")).toContainText("Chưa có tháng nào đã xong");
  await expect(box.getByRole("img")).toBeVisible();
  await page.reload();
  await fix("8,5");
  await expect(box.getByTestId("wp-plan")).toContainText(/Đã chốt lại \d+ lần; .*lợi suất 7%\/năm/);
  await page.setViewportSize({ width: 375, height: 900 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
