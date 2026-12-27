import { expect, test } from "@playwright/test";
import { call, seedOwner, signIn } from "./helpers";

// Từng mã so với gửi tiết kiệm (spec 2026-12-26 WI buổi 3): the synthetic owner's FPT; other specs of the lane may have bought more of it.
test("each holding is set against a deposit, and the premium is kept", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  expect((await call(page, "POST", "macro/deposit_12m/observations", { date: "2026-04-30", value: "5,6" })).ok()).toBe(true);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/portfolio#tat-ca");
  const box = page.getByRole("region", { name: "Từng mã so với gửi tiết kiệm" });
  const premium = box.getByLabel("Phần bù rủi ro bạn đòi hỏi (điểm %/năm)");
  await expect(box.getByRole("row", { name: /FPT/ })).toContainText(/từ \d{2}\/\d{2}\/2026/);
  await expect(box.getByTestId("rh-counts")).toContainText(/mã/);
  await premium.fill("60");
  await box.getByRole("button", { name: "Lưu phần bù" }).click();
  await expect(box.getByRole("alert")).toContainText("từ 0 đến 50");
  await premium.fill("5,5");
  await box.getByRole("button", { name: "Lưu phần bù" }).click();
  await expect(box.locator('td[data-label="Mức bạn đòi hỏi"]')).toHaveCount(1);
  await page.reload();
  await expect(premium).toHaveValue("5,5");
  await expect(box).toContainText("Lãi tiền gửi 12 tháng 5,6%/năm");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
