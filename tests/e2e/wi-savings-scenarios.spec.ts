import { expect, test } from "@playwright/test";
import { call, seedOwner, signIn } from "./helpers";

// Nếu trích thêm thì sao (spec 2026-12-26 WI buổi 3): the owner's own income at four shares; nothing is saved.
test("the four shares follow the years and the rate, and fit a phone", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  const budget = await (await call(page, "GET", "equity-budget")).json();
  if (!budget.budget?.pyramid) expect((await call(page, "PUT", "equity-budget", { layers: { deposit: "600000000", bond: "0", gold: "50000000", crypto: "0" }, reserve: "0",
    expected_version: budget.version, request_id: `ss-eb-${Date.now()}` })).ok()).toBe(true);
  const goal = await (await call(page, "GET", "passive-income")).json();
  if (!goal.goal) expect((await call(page, "PUT", "passive-income", { target: "10000000", rate: "6", expected_version: goal.version, request_id: `ss-pi-${Date.now()}` })).ok()).toBe(true);
  await page.route("**/api/internal/cashflow", async (route) => {
    const real = await (await route.fetch()).json();
    await route.fulfill({ json: { ...real, average: { months: ["2026-09", "2026-10", "2026-11"], income: "40000000", spending: "25000000", passive: "0", rate: "0.3750" } } });
  });
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/profile?tab=dong-tien");
  const box = page.getByRole("region", { name: "Nếu trích thêm thì sao" });
  const thirty = box.getByRole("row", { name: /30% thu nhập/ });
  await expect(thirty).toContainText("12.000.000 đ");
  await box.getByLabel("Lợi suất giả định (%/năm)").fill("10");
  await expect(box.getByTestId("ss-double")).toContainText("khoảng 7 năm");
  const before = await thirty.innerText();
  await box.getByLabel("Sau số năm").fill("30");
  await expect.poll(() => thirty.innerText()).not.toBe(before);
  await box.getByLabel("Lợi suất giả định (%/năm)").fill("abc");
  await expect(box.getByRole("alert")).toContainText("từ 0 đến 100");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
