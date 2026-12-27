import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Lượt xem hằng tháng: a risk past its day is one line to look at, ticked, and the month closed.
test("the month's lines are ticked and the month is closed", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/macro#tat-ca");
  const book = page.getByRole("region", { name: "Sổ rủi ro" });
  await book.getByRole("button", { name: "Ghi một rủi ro" }).click();
  await book.getByLabel("Rủi ro", { exact: true }).fill("Rủi ro đến hạn");
  await book.getByLabel("Ngày xem lại").fill("2026-01-02");
  await book.getByRole("button", { name: "Lưu rủi ro" }).click();
  await expect(book.getByText("Nên chấm lại")).toBeVisible();
  await page.goto("/review");
  const box = page.getByRole("region", { name: "Việc cần xem tháng này" }), line = box.getByRole("article", { name: "Sổ rủi ro" });
  await expect(line).toContainText("Rủi ro đến hạn");
  await line.getByRole("button", { name: "Đã xem Sổ rủi ro" }).click();
  await expect(line.locator(".pill")).toHaveText("Đã xem");
  const close = page.getByRole("region", { name: "Khép lượt tháng" });
  await close.getByLabel("Tháng này bạn quyết định gì").fill("giữ nguyên danh mục");
  await close.getByRole("button", { name: "Xong lượt tháng này" }).click();
  await expect(close).toContainText("Bạn ghi: giữ nguyên danh mục");
  await expect(box.getByTestId("mc-lead")).toContainText("đã xong ngày");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT, fullPage: true });
  await close.getByRole("button", { name: "Mở lại lượt này" }).click();
  await expect(close.getByRole("button", { name: "Xong lượt tháng này" })).toBeVisible();
});
