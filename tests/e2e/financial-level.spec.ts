import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Cấp độ tài chính 1–8 (spec 2026-12-26): each condition says met, short by how much, or what is missing; level 8 is the owner's tick.
test("the level card names what is missing, keeps the owner's tick and fits a phone", async ({ page, context }) => {
  await signIn(context);
  await seedOwner(page);
  await page.goto("/profile?tab=dong-tien");
  const box = page.getByRole("region", { name: "Cấp độ tài chính" });
  await expect(box.getByTestId("fl-level")).toHaveText(/Cấp \d: |Chưa xếp được cấp: |không xếp cấp/);
  await expect(box.getByRole("table", { name: "Điều kiện từng cấp độ" }).locator("tbody tr")).toHaveCount(7);
  const row = box.getByRole("row", { name: /8\. Hạnh phúc tài chính/ });
  const tick = box.getByRole("checkbox", { name: /đóng góp cho cộng đồng/ });
  const before = await tick.isChecked();
  await tick.click();
  await expect(row).toContainText(before ? "bạn chưa đánh dấu" : "bạn đã đánh dấu");
  await page.reload();
  await expect(tick).toBeChecked({ checked: !before });
  await page.setViewportSize({ width: 375, height: 900 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
