import { expect, test, type Page } from "@playwright/test";
import { signIn } from "./helpers";

// Danh mục & Giao dịch in tabs (spec 2026-12-27-tab-danh-muc-vi-mo). Synthetic data only.
test.beforeEach(async ({ context }) => signIn(context));

const tab = (page: Page, name: string) => page.getByRole("tablist", { name: "Các phần của Danh mục & Giao dịch" }).getByRole("tab", { name, exact: true });
const title = (page: Page, name: string) => page.getByRole("heading", { level: 2, name, exact: true });

test("the page opens on Tổng quan, and the other tabs ask for nothing until opened", async ({ page }) => {
  const asked: string[] = [];
  page.on("request", (r) => { if (r.url().includes("/api/internal/")) asked.push(new URL(r.url()).pathname); });
  await page.goto("/portfolio");
  await expect(title(page, "Tóm tắt sổ")).toBeVisible();
  await expect(title(page, "Cổ phiếu đang nắm giữ")).toBeVisible();
  await expect(title(page, "Sổ giao dịch")).toHaveCount(0);
  await page.waitForLoadState("networkidle");
  expect(asked.filter((p) => /stress|baskets|theses|portfolio-links/.test(p))).toEqual([]);
  await tab(page, "Cơ cấu & rủi ro").click();
  await expect(page).toHaveURL(/\/portfolio#co-cau$/);
  await expect(title(page, "Kiểm tra sức chịu đựng")).toBeVisible();
  await expect(title(page, "Tóm tắt sổ")).toBeHidden();
  await page.goBack();
  await expect(tab(page, "Tổng quan")).toHaveAttribute("aria-selected", "true");
  await expect(title(page, "Tóm tắt sổ")).toBeVisible();
});

test("what is being typed stays when another tab is looked at", async ({ page }) => {
  await page.goto("/portfolio#giao-dich");
  await page.getByLabel("Tìm mã").fill("FPT");
  await tab(page, "Hiệu quả").click();
  await expect(page.getByLabel("Tìm mã")).toBeHidden();
  await tab(page, "Giao dịch & cổ tức").click();
  await expect(page.getByLabel("Tìm mã")).toHaveValue("FPT");
});

test("a link inside the application to another tab of the open page opens it", async ({ page }) => {
  await page.goto("/portfolio");
  await expect(title(page, "Tóm tắt sổ")).toBeVisible();
  await page.evaluate(() => window.history.pushState(null, "", "/portfolio#hieu-qua"));  // what a Next link does: no hashchange
  await expect(tab(page, "Hiệu quả")).toHaveAttribute("aria-selected", "true");
});

test("Tất cả holds every block", async ({ page }) => {
  await page.goto("/portfolio#tat-ca");
  for (const name of ["Tóm tắt sổ", "Hiệu quả danh mục", "Phân bổ và rủi ro tập trung", "Luận điểm đầu tư", "Cổ tức và quyền", "Sổ giao dịch"]) await expect(title(page, name)).toBeVisible();
});

test("the next transaction waits for the ledger to reload after a save", async ({ page }) => {
  await page.goto("/portfolio#giao-dich");
  const add = page.getByRole("button", { name: "Ghi nhận giao dịch" });
  await add.click();
  const form = page.getByRole("form", { name: "Ghi nhận giao dịch" });
  await form.getByLabel("Loại giao dịch").selectOption("deposit");
  await form.getByLabel("Ngày giao dịch").fill("2026-01-02");
  await form.getByLabel("Số tiền (đ)").fill("1000000");
  let release = () => {};
  const held = new Promise<void>((done) => { release = done; });
  await page.route("**/api/internal/ledger/events", (r) => r.fulfill({ json: {} }));  // nothing is written to the shared fixture
  await page.route("**/api/internal/ledger", async (r) => { await held; await r.continue(); });
  await form.getByRole("button", { name: "Ghi vào sổ" }).click();
  await expect(form).toBeHidden();
  await expect(add).toBeDisabled();
  release();
  await expect(add).toBeEnabled();
});
