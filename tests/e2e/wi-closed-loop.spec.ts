import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// Vòng lặp khép kín (spec 2026-12-26 WI buổi 3): the page is shown as the server would answer, so the shared ledger gets no withdrawal; the server's rules have their own tests.
const month = (over: object) => ({ month: "2026-11", income: "20000000", due: "8000000", put_in: "8000000", gap: "0", status: "met", untagged: "0", ...over });
const view = (version: number, reason: string | null) => ({ version, share: "40", reason: null, missing: ["2026-09"],
  months: [month({}), month({ month: "2026-10", put_in: "5000000", gap: "-3000000", status: reason ? "short" : "unknown", untagged: reason ? "0" : "3000000" })],
  years: [{ year: 2026, taken: "3000000", left: reason ? "3000000" : "0", untagged: reason ? "0" : "3000000", by: { asset: "0", accumulation: "0", spend: reason ? "3000000" : "0", debt: "0" } }],
  withdrawals: [{ id: "w1", on: "2026-10-10", amount: "3000000", reason }] });

test("a withdrawal is given its reason, and the month it held back is concluded", async ({ page, context }) => {
  await signIn(context);
  const sent: { share: string; reasons: Record<string, string>; expected_version: number }[] = [];
  await page.route("**/api/internal/closed-loop", async (route) => {
    if (route.request().method() === "GET") return route.fulfill({ json: view(3, null) });
    sent.push(route.request().postDataJSON());
    return route.fulfill({ json: view(4, "spend") });
  });
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/year");
  const box = page.getByRole("region", { name: "Vòng lặp khép kín" });
  await expect(box.getByTestId("cl-summary")).toHaveText("1/1 tháng đủ tỷ lệ; 1 tháng chưa kết luận.");
  await box.getByLabel(/Mục đích lần rút ngày 10\/10\/2026/).selectOption("spend");
  await box.getByRole("button", { name: "Lưu tỷ lệ và mục đích" }).click();
  await expect(box.getByTestId("cl-summary")).toHaveText("1/2 tháng đủ tỷ lệ.");
  await expect(box).toContainText("3.000.000 đ rời vòng đầu tư (chi tiêu 3.000.000 đ)");
  expect(sent).toHaveLength(1);
  expect(sent[0]).toMatchObject({ share: "40", reasons: { w1: "spend" }, expected_version: 3 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("the share is kept by the server, and a bad one is refused", async ({ page, context }) => {
  await signIn(context);
  await page.goto("/year");
  const box = page.getByRole("region", { name: "Vòng lặp khép kín" });
  const share = box.getByLabel("Tỷ lệ trích cho đầu tư (% thu nhập)");
  await share.fill("120");
  await box.getByRole("button", { name: "Lưu tỷ lệ và mục đích" }).click();
  await expect(box.getByRole("alert")).toContainText("trên 0 đến 100");
  await share.fill("32,5");
  await box.getByRole("button", { name: "Lưu tỷ lệ và mục đích" }).click();
  await expect(box.getByRole("status").filter({ hasText: "Đã lưu" })).toBeVisible();
  await page.reload();
  await expect(share).toHaveValue("32,5");
});
