import { expect, test, type Page } from "@playwright/test";
import { signIn } from "./helpers";

// Tìm kiếm (spec 2026-12-27-tim-kiem). Synthetic data only.
test.beforeEach(async ({ context }) => signIn(context));

const box = (page: Page) => page.getByRole("dialog", { name: "Tìm trong phần mềm" });
const title = (page: Page, name: string) => page.getByRole("heading", { level: 2, name, exact: true });

async function ask(page: Page, words: string) {
  await expect(async () => { await page.keyboard.press("Control+k"); await expect(box(page)).toBeVisible({ timeout: 500 }); }).toPass();  // the page may still be waking up
  await box(page).getByLabel("Từ khóa").fill(words);
}

test("TARA typed on any page leads to Sổ rủi ro in Vĩ mô, lit up for a moment", async ({ page }) => {
  await page.goto("/funds");
  await ask(page, "TARA");
  await expect(box(page).getByRole("option").first()).toContainText("Vĩ mô › Tổng quan");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/macro#tong-quan$/);
  await expect(title(page, "Sổ rủi ro")).toBeInViewport();
  await expect(page.locator(".search-lit")).toContainText("Sổ rủi ro");
  await expect(page.locator(".search-lit")).toHaveCount(0);
  await ask(page, "dot plot");  // another tab of the page already open
  await page.keyboard.press("Enter");
  await expect(title(page, "Lộ trình Fed dự kiến (dot plot)")).toBeInViewport();
  const under = () => page.evaluate(() => { const h = [...document.querySelectorAll("main h2")].find((x) => x.textContent!.startsWith("Lộ trình Fed"))!;
    return h.getBoundingClientRect().top - document.querySelector(".page-jumps")!.getBoundingClientRect().bottom; });
  await expect.poll(under).toBeGreaterThanOrEqual(0);  // not hidden by the shortcuts at the top
});

test("Enter pressed before the index has come is kept, and opens the block once it is there", async ({ page }) => {
  await page.goto("/settings");
  let release = () => {};
  const held = new Promise<void>((r) => { release = r; });
  await page.route("**/api/internal/watchlist", async (r) => { await held; await r.continue(); });
  await ask(page, "FPT");
  await page.keyboard.press("Enter");
  await expect(box(page)).toContainText("Đang tải danh mục…");
  await expect(page).toHaveURL(/\/settings$/);
  release();
  await expect(page).toHaveURL(/\/research\/FPT/);
});

test("the button opens it, arrows choose, Esc closes and gives the focus back", async ({ page }) => {
  await page.goto("/settings");
  const button = page.getByRole("button", { name: "Tìm trong phần mềm" });
  await button.click();
  await box(page).getByLabel("Từ khóa").fill("tài sản");
  const options = box(page).getByRole("option");
  await expect(options.first()).toHaveAttribute("aria-selected", "true");
  await page.keyboard.press("ArrowDown");
  await expect(options.nth(1)).toHaveAttribute("aria-selected", "true");
  await page.keyboard.press("ArrowUp");
  await page.keyboard.press("ArrowUp");
  await expect(options.last()).toHaveAttribute("aria-selected", "true");
  await box(page).getByLabel("Từ khóa").fill("zzzz");
  await expect(box(page)).toContainText("Không thấy khối nào có từ này.");
  await page.keyboard.press("Escape");
  await expect(box(page)).toBeHidden();
  await expect(button).toBeFocused();
});

test("a tab kept in the query opens too, and a block that is not on the page is said so", async ({ page }) => {
  test.setTimeout(60_000);
  await page.goto("/");
  await ask(page, "sổ tài sản");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/profile\?tab=tai-san$/);
  await expect(title(page, "Sổ tài sản")).toBeInViewport();
  await page.route("**/api/internal/property-book", async (r) => {  // whatever other specs have entered: no debt, so its block is not shown
    const answer = await r.fetch(), body = await answer.json();
    await r.fulfill({ response: answer, json: { ...body, book: { ...body.book, loans: [], consumables: [] } } });
  });
  await page.reload();
  await ask(page, "nợ tiêu dùng và nợ đầu tư");
  await page.keyboard.press("Enter");
  await expect(page.getByText("Khối “Nợ tiêu dùng và nợ đầu tư” đang không hiện trên trang này")).toBeVisible({ timeout: 30_000 });  // said after ten seconds
  await page.getByRole("button", { name: "Đóng thông báo" }).click();
  await expect(page.getByText("đang không hiện trên trang này")).toHaveCount(0);
});

test("the assistant finds a block it has no answer for", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Mở trợ lý" }).click();
  const panel = page.getByRole("dialog", { name: "Trợ lý" });
  await panel.getByLabel("Câu hỏi cho trợ lý").fill("TARA ở đâu");
  await panel.getByRole("button", { name: "Gửi" }).click();
  await panel.getByRole("link", { name: /Sổ rủi ro/ }).click();
  await expect(title(page, "Sổ rủi ro")).toBeInViewport();
});

test("on a phone the button is a magnifier and the box fits", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 760 });
  await page.goto("/settings");
  await page.getByRole("button", { name: "Tìm trong phần mềm" }).click();
  await box(page).getByLabel("Từ khóa").fill("lãi suất");
  await expect(box(page).getByRole("option").first()).toBeVisible();
  expect(await box(page).evaluate((d) => d.scrollWidth - d.clientWidth)).toBeLessThanOrEqual(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});
