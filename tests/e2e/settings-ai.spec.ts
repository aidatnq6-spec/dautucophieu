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
  await page.route(/\/notifications\/chat(\/code)?$/, (route) => route.fulfill({ json: route.request().method() === "POST" ? { ...status, code: "048213" }
    : paired ? { ...status, paired_at: "2027-01-02T14:00:00+00:00", code_until: null } : { ...status, code_until: null } }));
  await page.reload();
  await box.getByRole("button", { name: "Tạo mã ghép" }).click();
  await expect(box.getByRole("status")).toContainText("048213");
  paired = true;
  await expect(box).toContainText("Đã ghép lúc");  // seen by itself once the bot got the code
  await expect(box.getByText("048213")).toHaveCount(0);
});

test("Cài đặt teaches the bot a question it did not understand", async ({ page }) => {
  const answers = [{ kind: "today", label: "Hôm nay cần để ý gì" }, { kind: "gold", label: "Vàng" }];
  const waiting = [{ id: "a".repeat(12), text: "Tình hình sao rồi", count: 3, last: "2027-01-02T14:00:00+00:00" }, { id: "b".repeat(12), text: "câu lạ", count: 1, last: "2027-01-02T14:00:00+00:00" }];
  let view = { unknown: waiting, answers, taught: [] as object[] };
  const sent: unknown[] = [];
  await page.route("**/notifications/chat/questions**", (route) => {
    const action = route.request().url().split("/").pop();
    if (action !== "questions") sent.push([action, route.request().postDataJSON()]);
    if (action === "teach") view = { ...view, unknown: [waiting[1]], taught: [{ ...waiting[0], kind: "today", label: answers[0].label }] };
    if (action === "drop") view = { ...view, unknown: [] };
    if (action === "forget") view = { ...view, taught: [] };
    return route.fulfill({ json: view });
  });
  await page.goto("/settings");
  const box = page.getByRole("region", { name: "Hỏi đáp qua Telegram" });
  const row = box.getByRole("listitem").filter({ hasText: "Tình hình sao rồi" });
  await expect(row).toContainText("hỏi 3 lần");
  await expect(row.getByRole("button", { name: "Dạy" })).toBeDisabled();
  await row.getByRole("combobox").selectOption("today");
  await row.getByRole("button", { name: "Dạy" }).click();
  await expect(box.getByRole("list", { name: "Câu đã dạy" })).toContainText("Tình hình sao rồi → Hôm nay cần để ý gì");
  await box.getByRole("button", { name: "Bỏ câu này" }).click();
  await expect(box).toContainText("Không có câu nào đang chờ.");
  await box.getByRole("button", { name: "Quên" }).click();
  await expect(box.getByRole("list", { name: "Câu đã dạy" })).toHaveCount(0);
  expect(sent).toEqual([["teach", { id: waiting[0].id, kind: "today" }], ["drop", { id: waiting[1].id }], ["forget", { id: waiting[0].id }]]);
});
