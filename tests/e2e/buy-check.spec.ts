import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// A buy is checked before it is saved: concentration and the asset pyramid after it, and a three-month run-up. It never blocks.
test.describe.configure({ mode: "serial" });
test.beforeEach(async ({ context }) => signIn(context));

test("a large buy shows the check with numbers and the question, and can still be saved", async ({ page }) => {
  await seedOwner(page);
  await page.goto("/portfolio#tat-ca");
  await page.getByRole("button", { name: "Ghi nhận giao dịch" }).click();
  const form = page.getByRole("form", { name: "Ghi nhận giao dịch" });
  await form.getByLabel("Loại giao dịch").selectOption("buy");
  await form.getByLabel("Mã cổ phiếu").fill("FPT");
  await form.getByLabel("Số lượng").fill("20000");
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("50000");  // 1 tỷ
  const check = form.getByRole("region", { name: "Kiểm tra trước khi mua" });
  await expect(check).toContainText(/FPT sẽ chiếm [\d,]+% (vốn dành cho cổ phiếu|vốn có thể đầu tư) \(ngưỡng 25%\)/);
  await expect(check).toContainText("Đây là quyết định đầu tư theo kế hoạch, hay mua vì sợ lỡ cơ hội?");
  const context = check.getByRole("group", { name: "Hai câu hỏi trước khi mua" });
  await expect(context).toContainText("1. Thị trường chung đang ở đâu?");
  await expect(context).toContainText("2. Giá đã đủ chiết khấu chưa?");
  await expect(form.getByRole("button", { name: "Ghi vào sổ" })).toBeEnabled();
});

test("the check is only for buys", async ({ page }) => {
  await page.goto("/portfolio#tat-ca");
  await page.getByRole("button", { name: "Ghi nhận giao dịch" }).click();
  const form = page.getByRole("form", { name: "Ghi nhận giao dịch" });
  await form.getByLabel("Loại giao dịch").selectOption("sell");
  await form.getByLabel("Mã cổ phiếu").fill("FPT");
  await form.getByLabel("Số lượng").fill("1");
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("50000");
  await expect(form.getByRole("region", { name: "Kiểm tra trước khi mua" })).toHaveCount(0);
});

test("a burst session is told with its half and base and what waiting did in the past, and fits a phone", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await page.route("**/api/internal/buy-check/**", (route) => route.fulfill({ json: { symbol: "FPT", amount: "50000", basis: null, momentum: null, burst: "seen",
    flags: [{ kind: "burst", on: "2026-12-18", sessions_ago: 5, change: "0.0650", volume_ratio: "2.3", close: "107000", half: "103500", base: "100000", last: "102000", last_on: "2026-12-25", place: "lower" },
      { kind: "far_week", on: "2026-12-25", close: "120.00", average: "102.00", away: "0.1765" }] } }));
  await page.goto("/portfolio#tat-ca");
  await page.getByRole("button", { name: "Ghi nhận giao dịch" }).click();
  const form = page.getByRole("form", { name: "Ghi nhận giao dịch" });
  await form.getByLabel("Loại giao dịch").selectOption("buy");
  await form.getByLabel("Mã cổ phiếu").fill("FPT");
  await form.getByLabel("Số lượng").fill("1");
  await form.getByLabel("Giá thực hiện (đ/cp)").fill("50000");
  const check = form.getByRole("region", { name: "Kiểm tra trước khi mua" });
  await expect(check).toContainText("nửa nến 103.500, chân nến 100.000");
  await expect(check).toContainText("Đã đo 1.235 phiên như vậy");
  await expect(check).toContainText("Đã đo 928 lần như vậy");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
