import { expect, test } from "@playwright/test";
import { call, seedOwner, signIn } from "./helpers";

// Khoảng thiếu khi nghỉ hưu (spec 2026-12-26 WI buổi 4): the synthetic owner's own entries, kept after a reload.
test("the gap a pension leaves is worked out, kept, and fits a phone", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  const budget = await (await call(page, "GET", "equity-budget")).json();
  if (!budget.budget?.pyramid) expect((await call(page, "PUT", "equity-budget", { layers: { deposit: "600000000", bond: "0", gold: "50000000", crypto: "0" }, reserve: "0",
    expected_version: budget.version, request_id: `rg-eb-${Date.now()}` })).ok()).toBe(true);
  const goal = await (await call(page, "GET", "passive-income")).json();
  expect((await call(page, "PUT", "passive-income", { target: "10000000", rate: "7", inflation: "3", expected_version: goal.version, request_id: `rg-pi-${Date.now()}` })).ok()).toBe(true);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/profile?tab=dong-tien");
  const box = page.getByRole("region", { name: "Khoảng thiếu khi nghỉ hưu" });
  await box.getByLabel("Năm nghỉ hưu").fill("2045");
  await box.getByLabel("Lương hưu dự kiến mỗi tháng (đ)").fill("8000000");
  await box.getByLabel(/Chi tiêu khi nghỉ mỗi tháng/).fill("20000000");
  await box.getByLabel("Số năm cần chi trả").fill("25");
  await box.getByRole("button", { name: "Tính khoảng thiếu" }).click();
  await expect(box.getByTestId("rg-gap")).toContainText("Mỗi tháng thiếu 12.000.000 đ");
  await expect(box.getByTestId("rg-forever")).toHaveText("3.600.000.000 đ");  // 144 tr a year at 4% above inflation
  await expect(box.getByTestId("rg-years")).toContainText("2.27");
  await expect(box.getByTestId("rg-path")).toContainText("đi tới khoảng");
  await page.reload();
  await expect(box.getByLabel("Năm nghỉ hưu")).toHaveValue("2045");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await box.getByLabel("Lương hưu dự kiến mỗi tháng (đ)").fill("25000000");
  await box.getByRole("button", { name: "Tính khoảng thiếu" }).click();
  await expect(box.getByTestId("rg-gap")).toContainText("Lương hưu đủ cho chi tiêu");
});
