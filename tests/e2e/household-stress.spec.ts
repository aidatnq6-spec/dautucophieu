import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Thử sức chịu đựng cả nhà (spec 2026-12-26 WI buổi 2): the shock is tried on the page, refused when unreadable, and never kept.
test("a shock is tried, a bad figure is named, nothing is kept and it fits a phone", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  await page.goto("/profile?tab=tai-san");
  const box = page.getByRole("region", { name: "Thử sức chịu đựng cả nhà" });
  await expect(box.getByTestId("hs-result")).toContainText("Đang hiện số hiện tại");
  await box.getByLabel("VN-Index (%)").fill("abc");
  await box.getByRole("button", { name: "Thử cú sốc" }).click();
  await expect(box.getByRole("alert")).toContainText("VN-Index: nhập số phần trăm");
  await box.getByRole("button", { name: "VN-Index −20%" }).click();
  await box.getByLabel("Thu nhập (%)").fill("−50");
  await box.getByRole("button", { name: "Thử cú sốc" }).click();
  await expect(box.getByRole("alert")).toHaveCount(0);
  await expect(box.getByTestId("hs-result")).not.toContainText("Đang hiện số hiện tại");
  await page.reload();
  await expect(box.getByLabel("VN-Index (%)")).toHaveValue("");
  await page.setViewportSize({ width: 375, height: 900 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
