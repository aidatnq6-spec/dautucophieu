import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Synthetic owner holds FPT; the fixture has weekday closes for FPT and VN-Index from 02/2026.
test.describe.configure({ mode: "serial" });
test.beforeEach(async ({ context }) => signIn(context));

test("Danh mục shows the deepest fall, the fall now and price against cost for VN-Index and each holding", async ({ page }) => {
  await seedOwner(page);
  await page.goto("/portfolio#tat-ca");
  const box = page.getByRole("region", { name: "Kế hoạch sụt giảm" });
  const table = box.getByRole("table", { name: "Sụt giảm theo mã" });
  await expect(table.getByRole("row", { name: /VN-Index/ })).toBeVisible();
  await expect(table.getByRole("row", { name: /FPT/ })).toContainText(/[+−]\d+,\d%/);
  await expect(box).toContainText("mức chung 30%");
  await expect(table.getByRole("row", { name: /FPT/ })).toContainText("ngưỡng mức chung: 30%");
  await expect(box).toContainText("không phải khuyến nghị");
});

test("the watched tickers are listed apart, folded until opened", async ({ page }) => {
  await page.goto("/portfolio#tat-ca");
  const box = page.getByRole("region", { name: "Kế hoạch sụt giảm" });
  const more = box.getByText(/^Các mã đang theo dõi \(\d+\)$/);
  await expect(more).toBeVisible();
  await expect(box.getByRole("table", { name: "Sụt giảm các mã đang theo dõi" })).toBeHidden();
  await more.click();
  await expect(box.getByRole("table", { name: "Sụt giảm các mã đang theo dõi" })).toBeVisible();
});

test("the threshold is set in Cài đặt", async ({ page }) => {
  await page.goto("/settings");
  await expect(page.getByLabel("Kế hoạch sụt giảm, mức chung: nhắc khi giá thấp hơn giá vốn (%)")).toHaveValue("30");
});

test("no horizontal scroll with the drawdown block at 375px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/portfolio#tat-ca");
  await expect(page.getByRole("region", { name: "Kế hoạch sụt giảm" })).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});
