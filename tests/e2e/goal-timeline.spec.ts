import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

test.beforeEach(async ({ context }) => signIn(context));

test("two big goals are set on one line, and the second is short because of the first", async ({ page }) => {
  await seedOwner(page);
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/profile?tab=dong-tien");
  const box = page.getByRole("region", { name: "Trục thời gian các mục tiêu lớn" });
  await box.getByLabel("Tiền dư mỗi tháng (đ)").fill("10000000");
  const year = new Date().getFullYear() + 2;
  // 24 (December) to 35 (January) months of 10 triệu: 220 triệu is within reach alone, never together with the first 150
  const goals: [string, string, string][] = [["Sinh con", `${year}-06-15`, "150000000"], ["Mua nhà", `${year}-12-15`, "220000000"]];
  while (await box.getByRole("button", { name: /^Bỏ / }).count()) await box.getByRole("button", { name: /^Bỏ / }).first().click();  // a retry finds the saved plan
  for (const [i, [name, due, amount]] of goals.entries()) {
    await box.getByRole("button", { name: "Thêm mục tiêu lớn" }).click();
    const set = box.getByRole("group").nth(i);
    await set.getByLabel("Tên").fill(name);
    await set.getByLabel("Ngày cần tiền").fill(due);
    await set.getByLabel("Số tiền cần (đ)").fill(amount);
  }
  const rows = box.getByRole("table", { name: "Các mục tiêu theo thời gian" }).locator("tbody tr");
  await expect(rows).toHaveCount(2);
  await expect(rows.nth(0)).toContainText("đủ");
  await expect(rows.nth(1)).toContainText("vì tiền đã dùng cho mục tiêu trước");
  await expect(box.getByTestId("gt-needed")).toContainText("mỗi tháng");
  await box.getByRole("button", { name: "Lưu kế hoạch" }).click();
  await expect(box.getByText("Đã lưu.")).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await page.reload();
  await expect(rows).toHaveCount(2);
});
