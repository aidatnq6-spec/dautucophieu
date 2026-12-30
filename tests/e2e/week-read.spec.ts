import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Đọc biểu đồ cuối tuần (Elliott, Bài 24, spec 2026-12-28-song-elliott-design.md).
test("only the tickers that changed in the finished week are listed, VN-Index first, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 1280, height: 900 });
  const row = { symbol: "FPT", week: "2026-12-21", close: 98.4, change: -0.031, layers: ["up", "open"], macd: ["pos_up", "pos_up"], high: null, low: null, fell: { floor: 0.1, top: 110, top_on: "2026-11-02" }, back: null, changed: true };
  await page.route("**/api/internal/trend/week", (route) => route.fulfill({ json: { week: "2026-12-21", checked: 59, missing: ["TCX"], held: ["FPT"], records: { week_up: null, week_down: null, high_closed: null, low_closed: null },
    index: { ...row, symbol: "VNINDEX", close: 1850.5, change: 0.012, layers: ["up", "up"], fell: null, changed: false }, rows: [row, { ...row, symbol: "HPG", fell: null }] } }));
  await page.goto("/trend#tham-khao");
  const box = page.getByRole("region", { name: "Đọc biểu đồ cuối tuần" });
  await expect(box).toContainText("Tuần 21/12 đến 25/12/2026");
  await expect(box).toContainText("VN-Index 1.850,50, tuần này +1,2%");
  await expect(box).toContainText("2 trong 59 mã có thay đổi");
  await expect(box.getByRole("row", { name: /FPT/ })).toContainText("lần đầu thấp hơn đỉnh 110,00 (02/11/2026) từ 10%");
  await box.getByRole("button", { name: "Đang nắm" }).click();
  await expect(box.getByRole("table")).not.toContainText("HPG");
  await page.setViewportSize({ width: 375, height: 900 });
  await expect(box.getByRole("listitem").filter({ hasText: "FPT" })).toContainText("tuần này −3,1%");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
