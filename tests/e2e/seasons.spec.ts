import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Mùa vụ của một mã (Elliott, Bài 21; spec 2026-12-28-song-elliott-design.md).
test("a ticker's months are told year by year under what was measured, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  const months = Array.from({ length: 12 }, (_, i) => ({ month: i + 1, years: 14, up: 5, middle: -0.012, compared: 14, beat: 6, span_years: 13, span_up: 4 }));
  await page.route("**/api/internal/trend/seasons/*", (route) => route.fulfill({ json: { symbol: route.request().url().split("/").at(-1),
    seasons: route.request().url().endsWith("ZZZ") ? null : { since: "2013-02", to: "2026-11", months } } }));
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/trend#tham-khao");
  const box = page.getByRole("region", { name: "Mùa vụ của một mã" });
  await expect(box).toContainText("gần như chỉ là may rủi");
  await box.getByLabel("Mã cần tra").fill("drc");
  await box.getByRole("button", { name: "Tra mùa vụ" }).click();
  await expect(box.getByRole("row", { name: /Tháng 3/ })).toContainText("5/14 năm");
  await expect(box).toContainText("DRC từ 02/2013 đến 11/2026");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByLabel("Mã cần tra").fill("ZZZ");
  await box.getByRole("button", { name: "Tra mùa vụ" }).click();
  await expect(box).toContainText("chưa có đủ hai tháng liền nhau của ZZZ");
});
