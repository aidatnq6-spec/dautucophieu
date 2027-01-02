import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Long pages get a strip of shortcuts to their sections, built from the section headings; short pages get none.
test.describe.configure({ mode: "serial" });
test.beforeEach(async ({ context }) => signIn(context));

const jumps = (page: import("@playwright/test").Page) => page.getByRole("navigation", { name: "Trên trang này" });

test("Danh mục lists its sections and a shortcut scrolls to one", async ({ page }) => {
  await seedOwner(page);
  await page.setViewportSize({ width: 1280, height: 700 });
  await page.goto("/portfolio#tat-ca");
  const strip = jumps(page);
  await expect(strip.getByRole("button", { name: "Phân bổ và rủi ro tập trung" })).toBeVisible();
  await expect(strip.getByRole("button", { name: "Sổ giao dịch" })).toBeVisible();
  await strip.getByRole("button", { name: "Sổ giao dịch" }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Sổ giao dịch" })).toBeInViewport();
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(0);
});

test("a page with fewer than three sections has no shortcut strip", async ({ page }) => {
  // The list of tickers has two sections. Nhật ký, read here before, has three once loaded: it only passed when looked at early.
  await page.goto("/research");
  await page.waitForLoadState("networkidle");  // every section in, and the strip has had its look at them
  await page.waitForTimeout(500);
  await expect(page.locator("#main h2")).toHaveCount(2);
  await expect(jumps(page)).toHaveCount(0);
});

test("on a phone the shortcut lands below the sticky menu bar, with no horizontal scroll", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 760 });
  await page.goto("/settings");
  await jumps(page).getByRole("button", { name: "Telegram", exact: true }).click();
  const heading = page.getByRole("heading", { level: 2, name: "Telegram", exact: true });
  await expect(heading).toBeInViewport();
  const [headingTop, barBottom] = await Promise.all([
    heading.evaluate((h) => h.getBoundingClientRect().top),
    page.locator("aside.side").evaluate((a) => a.getBoundingClientRect().bottom),
  ]);
  expect(headingTop).toBeGreaterThanOrEqual(barBottom - 1);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("on a computer the strip stays at the top of a long page and marks the section being read", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 700 });
  await page.goto("/research/FPT#tat-ca");
  const strip = jumps(page);
  await expect(strip.getByRole("button", { name: "Bảng số tài chính" })).toBeVisible();
  await strip.getByRole("button", { name: "Sự kiện" }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Sự kiện" })).toBeInViewport();
  await expect(strip).toBeInViewport();  // still on screen far down the page
  await expect(strip.getByRole("button", { name: "Sự kiện" })).toHaveAttribute("aria-current", "true");
});

test("a shortcut still lands on its section when a part above it finishes loading during the scroll", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 700 });
  await page.goto("/research/FPT#tat-ca");
  const strip = jumps(page);
  await expect(strip.getByRole("button", { name: "Bảng số tài chính" })).toBeVisible();
  await strip.getByRole("button", { name: "Sự kiện" }).click();
  await page.evaluate(() => {  // a section that loads late, above the target, while the page scrolls
    const late = document.createElement("div");
    late.style.height = "2000px";
    document.getElementById("main")!.prepend(late);
  });
  await expect(page.getByRole("heading", { level: 2, name: "Sự kiện" })).toBeInViewport();
});

test("a shortcut goes to the section it names even when a heading has just appeared above it", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 700 });
  await page.goto("/research/FPT#tat-ca");
  const strip = jumps(page);
  await expect(strip.getByRole("button", { name: "Sự kiện" })).toBeVisible();
  await page.evaluate(() => {  // sections that load above, their headings on the page before the strip has caught up with it
    for (let i = 1; i <= 12; i++) {
      const late = document.createElement("h2");
      late.textContent = `Phần vừa tải ${i}`;
      late.style.marginBottom = "400px";
      document.getElementById("main")!.prepend(late);
    }
    (Array.from(document.querySelectorAll<HTMLButtonElement>(".page-jumps button")).find((b) => b.textContent === "Sự kiện"))!.click();
  });
  await expect(page.getByRole("heading", { level: 2, name: "Sự kiện" })).toBeInViewport();
});
