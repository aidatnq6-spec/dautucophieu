import { expect, test } from "@playwright/test";
import { fakeMic, signIn } from "./helpers";

test.beforeEach(async ({ context }) => signIn(context));

test("the assistant answers a quick button, a ticker and a page name, on this machine", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Mở trợ lý" }).click();
  const panel = page.getByRole("dialog", { name: "Trợ lý" });
  await expect(panel).toContainText("không gửi gì ra ngoài");
  await panel.getByRole("button", { name: "Hệ thống có lỗi không" }).click();
  await expect(panel).toContainText(/Hệ thống ổn|vấn đề|Chưa đọc được/);
  await panel.getByLabel("Câu hỏi cho trợ lý").fill("FPT");
  await panel.getByRole("button", { name: "Gửi" }).click();
  await expect(panel.locator(".as-bot").last()).toContainText("FPT");
  await panel.getByLabel("Câu hỏi cho trợ lý").fill("mở quỹ mở");
  await panel.getByRole("button", { name: "Gửi" }).click();
  await panel.getByRole("link", { name: "Quỹ mở →" }).click();
  await expect(page).toHaveURL(/\/funds/);
});

test("the assistant fits a phone screen", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 760 });
  await page.goto("/");
  await page.getByRole("button", { name: "Mở trợ lý" }).click();
  await expect(page.getByRole("dialog", { name: "Trợ lý" })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("a spoken question is asked at once, and an unsure ticker is asked back", async ({ page }) => {
  await fakeMic(page);
  const heard = [{ text: "hệ thống có lỗi không", choices: [] }, { text: "Ép tê tê", choices: [{ symbol: "VHC", text: "VHC" }, { symbol: "FPT", text: "FPT" }] }];
  let asked = 0;
  await page.route("**/api/internal/speech/ready", (route) => route.fulfill({ json: { ok: true } }));
  await page.route("**/api/internal/speech", (route) => route.fulfill({ json: heard[asked++] }));
  await page.goto("/");
  await page.getByRole("button", { name: "Mở trợ lý" }).click();
  const panel = page.getByRole("dialog", { name: "Trợ lý" });
  const speak = async () => { await panel.getByRole("button", { name: "Nói để hỏi" }).click(); await panel.getByRole("button", { name: "Dừng nghe" }).click(); };
  await speak();
  await expect(panel.locator(".as-me").last()).toHaveText("hệ thống có lỗi không");
  await expect(panel.locator(".as-bot").last()).toContainText(/Hệ thống ổn|vấn đề|Chưa đọc được/);
  await speak();
  const choices = panel.getByRole("group", { name: "Chọn mã bạn đã nói" });
  await expect(choices).toBeVisible();
  await expect(panel.locator(".as-me")).toHaveCount(1);  // nothing is asked until the ticker is chosen
  await choices.getByRole("button", { name: "FPT" }).click();
  await expect(panel.locator(".as-bot").last()).toContainText("FPT");
  await expect(choices).toHaveCount(0);
});
