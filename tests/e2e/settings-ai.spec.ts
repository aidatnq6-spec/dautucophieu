import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// The fixture backend has no OpenRouter key and no spend ledger; the approved policy is the repository's config/ai-policy.json.
test.beforeEach(async ({ context }) => signIn(context));

test("the AI section shows the real status, not a fixed sentence", async ({ page }) => {
  await page.goto("/settings");
  const ai = page.getByRole("region", { name: "AI", exact: true });  // a bare "AI" also matches any label containing "ai"
  await expect(ai).toContainText("Key OpenRouter: chưa cấu hình");
  await expect(ai).toContainText("Chính sách: đã duyệt");
  await expect(ai).toContainText("openai/gpt-6-luna");
  await expect(ai).toContainText("0,0000 / 2 USD");
  await expect(ai).toContainText("Dùng cho tab Nhận định");
  await expect(ai).toContainText("Hỏi AI về tài liệu");  // C5, approved 16/11/2026
  await expect(ai).toContainText("Không gửi danh mục");
  await expect(page.getByText("Chính sách AI mẫu chưa được duyệt")).toHaveCount(0);
});

test("Cài đặt lists the state of the public data sources", async ({ page }) => {
  await page.goto("/settings");
  const box = page.getByRole("region", { name: "Tình trạng nguồn số liệu" });
  await expect(box).toContainText("Lượt lấy số vĩ mô gần nhất");
  await expect(box).toContainText("được nhắc một lần qua Telegram");
});

test("Cài đặt makes a code that pairs the owner's Telegram account", async ({ page }) => {
  await page.goto("/settings");
  const box = page.getByRole("region", { name: "Hỏi đáp qua Telegram" });
  await expect(box).toContainText("Chưa ghép tài khoản nào");
  await expect(box.getByRole("button", { name: "Tạo mã ghép" })).toBeDisabled();  // the fixture has no bot
  const status = { paired_at: null, code_until: "2099-01-01T00:00:00+00:00", listening: true, bot_token_configured: true };
  let paired = false;
  await page.route("**/notifications/chat**", (route) => route.fulfill({ json: route.request().method() === "POST" ? { ...status, code: "048213" }
    : paired ? { ...status, paired_at: "2027-01-02T14:00:00+00:00", code_until: null } : { ...status, code_until: null } }));
  await page.reload();
  await box.getByRole("button", { name: "Tạo mã ghép" }).click();
  await expect(box.getByRole("status")).toContainText("048213");
  paired = true;
  await expect(box).toContainText("Đã ghép lúc");  // seen by itself once the bot got the code
  await expect(box.getByText("048213")).toHaveCount(0);
});
