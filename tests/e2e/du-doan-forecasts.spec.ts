import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Sổ dự báo (spec 2026-12-26 dự đoán 2027), saved through the fixture's own store.
test("a forecast is written down, waits for its day, and can be removed", async ({ page, context }) => {
  await signIn(context);
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/journal");
  const book = page.getByRole("region", { name: "Sổ dự báo" });
  await book.getByText("Ghi một dự báo").click();
  await book.getByLabel("Ai dự báo").fill("Podcast");
  await book.getByLabel("Nội dung").fill("VN-Index lên 9.000");
  await book.getByLabel("Cách chấm").selectOption("touch");
  await book.getByLabel("Mức", { exact: true }).fill("9.000");
  await book.getByLabel("Ngày chấm", { exact: true }).fill("2020-01-01");
  await book.getByRole("button", { name: "Ghi vào sổ" }).click();
  await expect(book.getByRole("alert")).toContainText("sau hôm nay");
  await book.getByLabel("Ngày chấm", { exact: true }).fill(`${new Date().getFullYear() + 1}-12-31`);
  await book.getByRole("button", { name: "Ghi vào sổ" }).click();
  const row = book.getByRole("listitem", { name: "VN-Index lên 9.000" });
  await expect(row).toContainText("Đang chờ");
  await expect(row).toContainText("VN-Index lên tới 9.000 điểm");
  await expect(book.getByRole("row", { name: /Podcast/ })).toContainText("0/0");
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  await page.reload();
  page.once("dialog", (d) => d.accept());
  await row.getByRole("button", { name: /Xóa dự báo/ }).click();
  await expect(book).toContainText("Chưa có dự báo nào.");
});
