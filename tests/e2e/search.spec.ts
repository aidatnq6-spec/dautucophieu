import { expect, test, type Locator, type Page } from "@playwright/test";
import { signIn } from "./helpers";

// Tìm kiếm (spec 2026-12-27-tim-kiem). Synthetic data only.
test.beforeEach(async ({ context }) => signIn(context));

const box = (page: Page) => page.getByRole("dialog", { name: "Tìm trong phần mềm" });
const title = (page: Page, name: string) => page.getByRole("heading", { level: 2, name, exact: true });

/** A click before the page wakes up is lost, so click until the box is there. */
async function open(page: Page, button: Locator) {
  await expect(async () => { if (!(await box(page).isVisible())) await button.click({ timeout: 1000 }); await expect(box(page)).toBeVisible({ timeout: 500 }); }).toPass();
}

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
  await open(page, button);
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
  const button = page.getByRole("button", { name: "Tìm trong phần mềm" });
  await open(page, button);
  await box(page).getByLabel("Từ khóa").fill("lãi suất");
  await expect(box(page).getByRole("option").first()).toBeVisible();
  expect(await box(page).evaluate((d) => d.scrollWidth - d.clientWidth)).toBeLessThanOrEqual(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
});

test("the search stays above the page while it scrolls, and the shortcuts stay below it", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/watchlist");
  const button = page.getByRole("button", { name: "Tìm trong phần mềm" });  // one button only: a second would fail here
  await expect(button).toContainText("Tìm mã, trang hoặc khối…");
  await expect(page.locator(".side").getByRole("button", { name: "Tìm trong phần mềm" })).toHaveCount(0);
  await expect(page.locator(".page-jumps")).toBeVisible();
  await page.evaluate(() => window.scrollTo(0, 900));
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(400);
  await expect(button).toBeInViewport({ ratio: 1 });
  const [bar, strip] = [(await page.locator(".top-bar").boundingBox())!, (await page.locator(".page-jumps").boundingBox())!];
  expect(bar.y).toBe(0);
  expect(strip.y).toBeGreaterThanOrEqual(bar.height - 1);
  await button.click();
  await expect(box(page).getByLabel("Từ khóa")).toBeFocused();
});

test("on a phone a short Tìm button sits beside the app's name and covers nothing", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto("/watchlist");
  const button = page.getByRole("button", { name: "Tìm trong phần mềm" });
  await expect(button).toHaveText(/^Tìm/);
  const [b, name, menu] = [(await button.boundingBox())!, (await page.locator(".brand").boundingBox())!, (await page.getByRole("navigation", { name: "Điều hướng chính" }).boundingBox())!];
  expect(b.height).toBeGreaterThanOrEqual(40);
  expect(b.y + b.height).toBeLessThanOrEqual(menu.y + 1);
  expect(await page.evaluate(() => { const r = document.createRange(); r.selectNodeContents(document.querySelector(".brand")!); return r.getBoundingClientRect().right; })).toBeLessThanOrEqual(b.x);
  expect(name.height).toBeGreaterThan(0);
  await button.click();
  await expect(box(page)).toBeVisible();
});

/** A microphone that hears nothing real; the recording ends when its button is pressed again. */
async function fakeMic(page: Page, allowed = true) {
  await page.addInitScript((ok) => {
    Object.defineProperty(navigator, "mediaDevices", { value: { getUserMedia: async () => { if (!ok) throw new DOMException("no", "NotAllowedError"); return { getTracks: () => [{ stop() {} }] }; } } });
    class Recorder { state = "inactive"; mimeType = "audio/webm"; ondataavailable = (_: unknown) => {}; onstop = () => {};
      start() { this.state = "recording"; } stop() { this.state = "inactive"; this.ondataavailable({ data: new Blob(["sound"]) }); this.onstop(); } }
    Object.assign(window, { MediaRecorder: Recorder, AudioContext: undefined });
  }, allowed);
}

test("speaking fills the search, and an unsure ticker is asked", async ({ page }) => {
  await fakeMic(page);
  const heard = [{ text: "TARA", choices: [] }, { text: "Định giá vở cơ bở", choices: [{ symbol: "VHC", text: "VHC" }, { symbol: "FPT", text: "FPT" }] }];
  const sent: string[] = [];
  await page.route("**/api/internal/speech", (route) => { sent.push(route.request().postDataJSON().audio); return route.fulfill({ json: heard[sent.length - 1] }); });
  await page.route("**/api/internal/speech/ready", (route) => route.fulfill({ json: { ok: true } }));
  await page.goto("/funds");
  await ask(page, "");
  await box(page).getByRole("button", { name: "Nói để tìm" }).click();
  await expect(box(page).getByRole("status")).toContainText("Đang nghe");
  await box(page).getByRole("button", { name: "Dừng nghe" }).click();
  await expect(box(page).getByLabel("Từ khóa")).toHaveValue("TARA");
  await expect(box(page).getByRole("option").first()).toContainText("Vĩ mô › Tổng quan");
  expect(sent).toEqual([Buffer.from("sound").toString("base64")]);
  await box(page).getByRole("button", { name: "Nói để tìm" }).click();
  await box(page).getByRole("button", { name: "Dừng nghe" }).click();
  await box(page).getByRole("group", { name: "Chọn mã bạn đã nói" }).getByRole("button", { name: "FPT" }).click();
  await expect(box(page).getByLabel("Từ khóa")).toHaveValue("FPT");
  await expect(box(page).getByRole("group", { name: "Chọn mã bạn đã nói" })).toHaveCount(0);
});

test("a microphone that is not allowed is said, and typing still works", async ({ page }) => {
  await fakeMic(page, false);
  await page.goto("/funds");
  await ask(page, "");
  await box(page).getByRole("button", { name: "Nói để tìm" }).click();
  await expect(box(page).getByRole("status")).toContainText("Chưa được dùng micro");
  await box(page).getByLabel("Từ khóa").fill("TARA");
  await expect(box(page).getByRole("option").first()).toContainText("Vĩ mô › Tổng quan");
});

test("a page opened before a rebuild still finds the search index", async ({ page }) => {
  await page.goto("/funds");
  await page.route(/\/_next\/static\/chunks\//, (route) => route.abort());  // the files of the older build are gone
  await ask(page, "TARA");
  await expect(box(page).getByRole("option").first()).toContainText("Vĩ mô › Tổng quan");
});
