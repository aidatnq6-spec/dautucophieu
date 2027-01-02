import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Chiến sự Trung Đông on Vĩ mô with synthetic headlines and prices.
test.beforeEach(async ({ context }) => signIn(context));

test("prices against before 01/01, the newest headlines first, the rest once asked for, and nothing wider than a phone", async ({ page }) => {
  const headlines = Array.from({ length: 10 }, (_, i) => ({ title: `Tiêu đề thử số ${i + 1} về diễn biến ở eo biển Hormuz`, url: `https://example.com/${i}`, source: "BBC",
    published: `2027-01-02T${String(20 - i).padStart(2, "0")}:00:00+07:00`, kinds: [{ label: "Hormuz và tàu dầu", papers: i === 0 ? 1 : 3 }] }));
  const way = { shocks: 27, rows: [{ id: "sector", week: null, month: null }, { id: "GAS", week: { n: 27, excess: "0.0330", above: 21, clear: true }, month: null }] };
  const price = { unit: "USD/thùng", before: { date: "2026-12-31", value: "80" }, live: false };
  await page.route("**/api/internal/macro/war", (route) => route.fulfill({ json: { read_at: "2027-01-02T20:05:00+07:00", late: false, unread: ["NPR"], headlines, oil_group: { month: "2027-01", to: "2026-12-29", up: way, down: way, others: { tests: 68, beyond: 8, as_many: "0.072" } },
    prices: [{ ...price, id: "wti", label: "Dầu WTI", value: "84", at: "2027-01-01", change_pct: "0.0500", reason: null },
      { ...price, id: "brent", label: "Dầu Brent", value: "80", at: "2026-12-31", change_pct: null, reason: "Chưa có số mới sau 31/12/2026" }] } }));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/macro#chien-su");
  const box = page.getByRole("region", { name: "Chiến sự Trung Đông" });
  await expect(box.getByRole("row").filter({ hasText: "Dầu WTI" })).toContainText("+5,00%");
  await expect(box.getByRole("row").filter({ hasText: "Dầu Brent" })).toContainText("Chưa có số mới sau 31/12/2026");
  await expect(box).toContainText("Không đọc được: NPR.");
  await expect(box.getByRole("table", { name: "Dầu tăng mạnh" }).getByRole("row").filter({ hasText: "GAS" })).toContainText("rõ, hơn sàn 21/27 lần");
  const list = box.getByRole("list", { name: "Tin chiến sự, mới nhất trước" });
  await expect(list.getByRole("listitem")).toHaveCount(8);
  await expect(list.getByRole("listitem").first()).toContainText("mới 1 báo");
  await box.getByRole("button", { name: "Xem cả 10 tin" }).click();
  await expect(list.getByRole("listitem")).toHaveCount(10);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
