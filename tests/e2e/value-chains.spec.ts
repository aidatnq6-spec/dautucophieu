import { expect, test } from "@playwright/test";
import { signIn } from "./helpers";

// The committed chains (all drafts) read against synthetic oil and rubber series from the fixture backend.
test.beforeEach(async ({ context }) => signIn(context));

async function openSection(page: import("@playwright/test").Page) {
  await page.goto("/value-chains");
  const section = page.getByRole("region", { name: "Chuỗi giá trị" });
  await expect(section.getByRole("button", { name: /Cao su tự nhiên/ })).toBeVisible();
  return section;
}

test("each chain is a card; a card opens its sourced Đầu vào → Trung gian → Đầu ra", async ({ page }) => {
  const section = await openSection(page);
  const rubber = section.getByRole("button", { name: /Cao su tự nhiên/ });
  await expect(rubber).toContainText("Chưa duyệt");
  // Giá cao su (chính) and rubber exports (phụ, Hải quan, 21/12/2026) are good; the dollar (21/12/2026) has one point in the fixture,
  // so it reads as not yet assessed
  await expect(rubber).toContainText("tốt 71%");
  await expect(rubber).toContainText("Thiếu: Tỷ giá USD/VND (bán Vietcombank) (mới có một kỳ số liệu, chưa so được)");
  await rubber.click();
  await expect(rubber).toHaveAttribute("aria-expanded", "true");
  // The diagram opens right under the card that was clicked, not after all the cards.
  await expect(section.locator('button[aria-expanded="true"] + section')).toHaveAttribute("aria-label", "Chuỗi giá trị Cao su tự nhiên");
  const diagram = page.getByRole("region", { name: "Chuỗi giá trị Cao su tự nhiên" });
  for (const stage of ["Đầu vào", "Trung gian", "Đầu ra"]) await expect(diagram.getByRole("heading", { name: stage })).toBeVisible();
  await expect(diagram).toContainText("Giá cao su: tốt");
  await expect(diagram.getByRole("link", { name: /ACBS, 17\/06\/2026, tr\. 2/ }).first()).toHaveAttribute("href", /acbs\.com\.vn/);
  await diagram.getByRole("link", { name: "GVR" }).click();
  await expect(page).toHaveURL(/\/research\/GVR$/);
});

test("the owner approves a chain in the app and can withdraw it", async ({ page }) => {
  const section = await openSection(page);
  const rubber = section.getByRole("button", { name: /Cao su tự nhiên/ });
  await rubber.click();
  const diagram = page.getByRole("region", { name: "Chuỗi giá trị Cao su tự nhiên" });
  await diagram.getByLabel("Ghi chú khi duyệt (không bắt buộc)").fill("Đã đọc ACBS");
  await diagram.getByRole("button", { name: "Duyệt chuỗi này" }).click();
  await expect(diagram).toContainText("Đã duyệt ngày");
  await expect(diagram).toContainText("Đã đọc ACBS");
  await expect(diagram).not.toContainText("Chưa duyệt:");
  await expect(rubber).toContainText("Thuận gió");  // rubber reads tốt 100% in the fixture
  await diagram.getByRole("button", { name: "Bỏ duyệt" }).click();
  await expect(rubber).toContainText("Chưa duyệt");
  await expect(diagram.getByRole("button", { name: "Duyệt chuỗi này" })).toBeVisible();
});

test("a factor without a stored series says so instead of guessing", async ({ page }) => {
  const section = await openSection(page);
  // Giá vật liệu xây dựng và thiết bị has no series (Xây dựng hạ tầng now reads the HRC steel price as a stand-in, 21/12/2026)
  const card = section.getByRole("button", { name: /^Hạ tầng viễn thông và xây lắp/ });
  await expect(card).toContainText(/Thiếu: .*Giá vật liệu xây dựng và thiết bị \(chưa có nguồn số liệu\)/);  // the card says what is missing before it opens
  await card.click();
  const chain = page.getByRole("region", { name: "Chuỗi giá trị Hạ tầng viễn thông và xây lắp" });
  await expect(chain).toContainText("Giá vật liệu xây dựng và thiết bị: chưa đánh giá được");
  await expect(chain).toContainText("Ứng dụng chưa có chuỗi số liệu cho yếu tố này.");
});

test("tariffs are events: off the bar, with a link to the macro calendar, beside the measured container throughput", async ({ page }) => {
  const section = await openSection(page);
  const port = section.getByRole("button", { name: /Cảng biển/ });
  await expect(port).not.toContainText("Chưa có yếu tố đo được bằng số liệu");  // container throughput is measured; the tariff is not
  await port.click();
  const diagram = page.getByRole("region", { name: "Chuỗi giá trị Cảng biển" });
  await expect(diagram).toContainText("Thuế quan Mỹ (Mục 301): sự kiện");
  await expect(diagram).toContainText("Sản lượng container qua cảng:");
  await expect(diagram.getByRole("link", { name: "Lịch và nhật ký vĩ mô" })).toHaveAttribute("href", "/macro#lich-vi-mo");
});

test("no horizontal scroll with a chain open at 375px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  const section = await openSection(page);
  await section.getByRole("button", { name: /Phân bón/ }).click();
  const fertiliser = page.getByRole("region", { name: "Chuỗi giá trị Phân bón" });
  await expect(fertiliser).toContainText("70–80% giá thành");  // a reported share shows as whole percents
  await fertiliser.scrollIntoViewIfNeeded();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("a chain for a sector with no watched ticker names its ticker as a reference, not as watched", async ({ page }) => {
  const section = await openSection(page);  // Viễn thông and Y tế drafts (21/12/2026)
  const telecom = section.getByRole("button", { name: /Hạ tầng viễn thông và xây lắp/ });
  await expect(telecom).toContainText("Mã tham khảo: CTR");
  await telecom.click();
  const diagram = page.getByRole("region", { name: "Chuỗi giá trị Hạ tầng viễn thông và xây lắp" });
  await expect(diagram).toContainText("Mã tham khảo (chưa theo dõi): CTR");
  await expect(diagram).not.toContainText("Mã theo dõi");
  await expect(diagram.getByRole("link", { name: /MBS Research, 04\/05\/2026/ }).first()).toHaveAttribute("href", /mbs\.com\.vn/);
});

test("on a phone every chain is one line in each block, and a tap gives the rest", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  const section = await openSection(page);
  const height = async (l: import("@playwright/test").Locator) => (await l.boundingBox())!.height;
  for (const [block, key, more] of [["Hiệu suất theo kỳ", "1 tháng", "1 năm"], ["Định giá chuỗi so với 5 năm", "Vị trí P/E", "P/B"]]) {
    const row = page.getByRole("region", { name: block }).locator("tbody tr").filter({ hasText: "Cao su tự nhiên" });
    const cell = (label: string) => row.locator(`td[data-label="${label}"]`);
    await expect(cell(key)).toBeVisible();
    await expect(cell(more)).toBeHidden();
    expect(await height(row)).toBeLessThan(60);
    await row.getByRole("button", { name: "Đủ số của Cao su tự nhiên" }).click();
    await expect(cell(more)).toBeVisible();
    await row.getByRole("button").click();
    await expect(cell(more)).toBeHidden();
  }
  const rubber = section.getByRole("button", { name: /Cao su tự nhiên/ });
  expect(await height(rubber)).toBeLessThan(70);
  await expect(rubber.getByText("thiếu 1 số")).toBeVisible();  // folded, it still says a figure is missing
  await expect(rubber.getByText(/^Thiếu: /)).toBeHidden();
  await rubber.click();
  await expect(rubber.getByText(/^Thiếu: /)).toBeVisible();
  await expect(rubber.getByText(/tốt 71%/)).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("on a computer the chains show in full, with no button to open a row", async ({ page }) => {
  const section = await openSection(page);
  const row = page.getByRole("region", { name: "Hiệu suất theo kỳ" }).locator("tbody tr").first();
  await expect(row.locator('td[data-label="1 năm"]')).toBeVisible();
  await expect(row.getByRole("button")).toHaveCount(0);
  await expect(section.getByRole("button", { name: /Cao su tự nhiên/ }).getByText(/^Thiếu: /)).toBeVisible();
});
