import { expect, test } from "@playwright/test";
import { seedOwner, signIn } from "./helpers";

// Synthetic fixture data only: US 10-year yield 4.91 → 4.96 (automatic); every manual indicator starts empty.
const nextYear = new Date().getFullYear() + 1;  // the fixture's Fed projections are for this year and the next
test.describe.configure({ mode: "serial" });
test.beforeEach(async ({ context }) => signIn(context));

async function openMacro(page: import("@playwright/test").Page) {
  await page.goto("/macro#tat-ca");
  await expect(page.getByText("Đang tải…")).toHaveCount(0);
}

/** What a try that stopped halfway left in the store. A serial file is run again from its first test on the same backend, so each test that
 * saves something clears its own leftovers first (27/12/2026: one ERR_NO_BUFFER_SPACE failed the whole file). */
async function clearLeft(buttons: import("@playwright/test").Locator) {
  for (let left = await buttons.count(); left > 0; left--) {
    await buttons.first().click();
    await expect(buttons).toHaveCount(left - 1);
  }
}

test("automatic indicators show value, trend and the owner's assessment", async ({ page }, info) => {
  await openMacro(page);
  const row = page.getByRole("table", { name: "Chỉ số vĩ mô" }).getByRole("row", { name: /Lợi suất trái phiếu 10 năm của Mỹ/ });
  for (const text of ["4,96", "Tăng", "Xấu", "Tự động"]) await expect(row).toContainText(text);
  await expect(page.getByRole("row", { name: /PMI sản xuất Việt Nam/ })).toContainText(info.retry === 0 ? "Chưa có số liệu" : /Chưa có số liệu|52,4|51,9/);  // a second try finds the figures the first typed
  // Read from a web page, so a manual value stays possible when the page changes.
  // by its own name: the real deposit rate row names it in its note
  const deposit = page.getByRole("row").filter({ has: page.getByText("Lãi suất tiền gửi VND 12 tháng (NHTM khác)", { exact: true }) });
  await expect(deposit).toContainText("Tự động");
  await expect(deposit.getByRole("button", { name: "Nhập" })).toBeVisible();
  await expect(page.getByRole("row", { name: /Lợi suất trái phiếu 10 năm của Mỹ/ }).getByRole("button", { name: "Nhập" })).toHaveCount(0);
});

test("the owner enters PMI values and sees the trend", async ({ page }) => {
  await openMacro(page);
  const row = () => page.getByRole("row", { name: /PMI sản xuất Việt Nam/ });
  for (const [month, value] of [["2026-09", "52,4"], ["2026-10", "51,9"]]) {
    await row().getByRole("button", { name: "Nhập" }).click();
    const form = page.getByRole("form", { name: "Nhập PMI sản xuất Việt Nam" });
    await form.getByLabel("Tháng số liệu").fill(month);  // a monthly figure is entered by its month
    await form.getByLabel("Giá trị").fill(value);
    await form.getByLabel("Link nguồn").fill("https://example.invalid/pmi");
    await form.getByRole("button", { name: "Lưu" }).click();
    await expect(form).toHaveCount(0);
  }
  for (const text of ["51,9", "Giảm", "Xấu", "Tự động"]) await expect(row()).toContainText(text);
});

test("the impact chain shows five links, says what is missing, and reads inflation once it is entered", async ({ page }) => {
  await openMacro(page);
  const chain = page.getByRole("region", { name: "Chuỗi tác động vĩ mô" });
  const links = chain.getByRole("list", { name: "Các mắt xích, từ giá dầu đến VN-Index" }).locator(":scope > li");  // not the rate rows inside a link
  await expect(links).toHaveText([/Giá dầu/, /Giá xăng trong nước/, /Lạm phát Việt Nam/, /Thanh khoản và chênh lệch VND–USD/, /Lãi suất Việt Nam/, /Khối ngoại/, /VN-Index/]);
  await expect(chain.getByTestId("chain-liquidity")).toContainText("tạo áp lực");  // the synthetic spread is below zero
  await expect(chain.getByTestId("chain-liquidity")).toContainText("bơm 1.500 tỷ đ");
  await expect(chain).toContainText("không phải khuyến nghị");
  // Months before the 03/2026 figure performance.spec enters, so either order leaves CPI rising: 2,0 → 2,9 (→ 3,2).
  for (const [month, value] of [["2026-01", "2,0"], ["2026-02", "2,9"]]) {
    await page.getByRole("row", { name: /Lạm phát Việt Nam/ }).getByRole("button", { name: "Nhập" }).click();
    const form = page.getByRole("form", { name: "Nhập Lạm phát Việt Nam (CPI, so cùng kỳ)" });
    await form.getByLabel("Tháng số liệu").fill(month);
    await form.getByLabel("Giá trị").fill(value);
    await form.getByRole("button", { name: "Lưu" }).click();
    await expect(form).toHaveCount(0);
  }
  await page.reload();  // the same address again would keep the page as it is
  const inflation = page.getByRole("region", { name: "Chuỗi tác động vĩ mô" }).getByTestId("chain-inflation");
  await expect(inflation).toContainText(/2,9%|3,2%/);
  await expect(inflation).toContainText("Tăng");
  await expect(inflation).toContainText("tạo áp lực");
  await expect(page.getByRole("region", { name: "Chuỗi tác động vĩ mô" }).getByTestId("chain-summary")).toContainText(/Đang tạo áp lực:.*lạm phát/);
});

test("oil and dollar sensitivity lists held tickers first and says what the dollar measure is", async ({ page }) => {
  await seedOwner(page);  // holds FPT; the e2e data has no oil or dollar history, so every reading waits for data
  await openMacro(page);
  const box = page.getByRole("region", { name: "Độ nhạy với giá dầu và đồng USD" });
  await expect(box).toContainText("không phải tỷ giá VND");
  await expect(box).toContainText("không phải khuyến nghị");
  const fpt = box.getByRole("row", { name: /FPT/ });
  await expect(fpt).toContainText("đang nắm");
  await expect(fpt).toContainText("chưa đủ dữ liệu");
  // nothing held can be measured yet: no "0% … 0%" shares, only how much is unmeasured
  await expect(box.getByTestId("sensitivity-exposure")).toHaveText("100% vốn ở mã chưa đủ dữ liệu để đo.");
  // the span can be widened; the reading reloads for it
  const spans = box.getByRole("radiogroup", { name: "Khoảng đo" });
  await expect(spans.getByLabel("3 năm")).toBeChecked();
  await spans.getByLabel("Toàn bộ").check();
  await expect(box).toContainText("toàn bộ lịch sử chung");
  await expect(box.getByRole("row", { name: /FPT/ })).toContainText("đang nắm");
});

test("no horizontal page scroll on the macro page at 375px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 900 });
  await openMacro(page);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});

test("automated rows with a manual fallback, and US PMI entered by hand", async ({ page }) => {
  await openMacro(page);
  for (const label of [/Cung tiền M2/, /PMI sản xuất Việt Nam/, /10 năm của Việt Nam/, /liên ngân hàng VN qua đêm/]) {
    const row = page.getByRole("row", { name: label });
    await expect(row).toContainText("Tự động");
    await expect(row.getByRole("button", { name: "Nhập" })).toBeVisible();
  }
  // Since 26/10/2026 the US PMI publishers block automated reading: hand entry only.
  const us = page.getByRole("row", { name: /PMI sản xuất Mỹ/ });
  await expect(us).toContainText("Nhập tay");
  await expect(us.getByRole("button", { name: "Nhập" })).toBeVisible();
  await us.getByRole("button", { name: "Nhập" }).click();
  await expect(page.getByLabel("Tháng số liệu")).toBeVisible();  // a monthly figure asks for its month, not the day it is typed
  await expect(page.getByLabel("Ngày số liệu")).toHaveCount(0);
});

test("the indicator table fits its box on a laptop screen and writes the day in full", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await openMacro(page);
  const table = page.getByRole("table", { name: "Chỉ số vĩ mô" });
  const row = table.getByRole("row", { name: /Lợi suất trái phiếu 10 năm của Mỹ/ });
  await expect(row).toContainText(/\d{2}\/\d{2}\/\d{4}/);
  await expect(row).toContainText(/hôm nay|hôm qua|ngày trước/);
  const [tableWidth, boxWidth] = await table.evaluate((t) => [t.scrollWidth, t.parentElement!.clientWidth]);
  expect(tableWidth).toBeLessThanOrEqual(boxWidth);
});

test("the owner logs a macro event with its source and removes it", async ({ page }) => {
  await openMacro(page);
  const cal = page.getByRole("region", { name: "Lịch và nhật ký vĩ mô" });
  await clearLeft(cal.getByRole("button", { name: "Xóa Họp chính sách thử nghiệm" }));
  const form = cal.getByRole("form", { name: "Thêm sự kiện vĩ mô" });
  await form.getByLabel("Ngày sự kiện").fill("2099-01-02");
  await form.getByLabel("Loại sự kiện").selectOption("fed");
  await form.getByLabel("Nội dung sự kiện").fill("Họp chính sách thử nghiệm");
  await form.getByLabel("Nguồn sự kiện").fill("https://example.invalid/fed");
  await form.getByRole("button", { name: "Thêm sự kiện" }).click();
  const coming = cal.getByRole("table", { name: "Sự kiện vĩ mô sắp tới" });
  await expect(coming.getByRole("row", { name: /Họp chính sách thử nghiệm/ })).toContainText("Nhắc trước 1 ngày");
  await coming.getByRole("button", { name: "Xóa Họp chính sách thử nghiệm" }).click();
  await expect(cal).toContainText("Chưa có sự kiện sắp tới.");
});


test("the SJC gap section takes a threshold and turns the alert off again", async ({ page }) => {
  await page.goto("/macro#tat-ca");
  const box = page.getByRole("region", { name: "Chênh lệch vàng SJC so với thế giới" });
  await box.getByLabel("Ngưỡng chênh lệch vàng").fill("12,5");
  await box.getByRole("button", { name: "Lưu ngưỡng" }).click();
  await expect(box).toContainText("Đang nhắc khi từ 12,5% trở lên.");
  await box.getByLabel("Ngưỡng chênh lệch vàng").fill("");
  await box.getByRole("button", { name: "Tắt nhắc" }).click();
  await expect(box).toContainText("Chưa đặt ngưỡng: không nhắc.");
  // the fixture has a world gold series (PAXG) but no SJC history: that row and the 30-day line say so rather than show a number
  const moves = box.getByRole("group", { name: "Vàng: sụt từ đỉnh và độ truyền giá" });
  await expect(moves.getByRole("row", { name: /Vàng thế giới/ })).toContainText("−12,5%");  // PAXG 4000 → 3500 in the fixture
  await expect(moves.getByRole("row", { name: /Vàng miếng SJC/ })).toContainText("Chưa có số liệu.");
  await expect(moves).toContainText("Chưa có ngày nào có cả giá SJC và giá thế giới quy ra đồng.");
});

test("GDP shows the World Bank's years and ranks a forecast the owner types with its source", async ({ page }) => {
  await openMacro(page);
  const box = page.getByRole("region", { name: "Tăng trưởng GDP Việt Nam" });
  await expect(box.getByTestId("gdp-latest")).toContainText("Năm 2025: 8,02%, cao thứ 3 trong 4 năm 1996–2025");
  await clearLeft(box.getByRole("button", { name: "Xóa Tăng trưởng GDP 2026" }));
  const form = box.getByRole("form", { name: "Nhập dự báo GDP hoặc CPI" });
  await form.getByLabel("Năm dự báo").fill("2026");
  await form.getByLabel("Giá trị dự báo").fill("9,2");
  await form.getByLabel("Tên nguồn dự báo").fill("World Bank, báo cáo 12/2026");
  await form.getByLabel("Ngày công bố dự báo").fill("2026-12-10");
  await form.getByRole("button", { name: "Thêm dự báo hoặc chỉ tiêu" }).click();
  const item = box.getByRole("list", { name: "Dự báo GDP và CPI đã nhập" }).getByRole("listitem");
  await expect(item).toContainText("Tăng trưởng GDP 2026: 9,20%");
  await expect(item).toContainText("cao nhất kể từ 1996 (9,34%); đứng thứ 2 trong 5 năm từ 1996");
  await item.getByRole("button", { name: "Xóa Tăng trưởng GDP 2026" }).click();
  await expect(box).toContainText("Chưa nhập dự báo hay chỉ tiêu nào.");
  await expect(box.getByTestId("lam-phat-chi-tieu")).toContainText("Chưa có CPI bình quân từ đầu năm của Cục Thống kê trong kho");  // MAI buổi 1
});

// These only read the page, each its own block, and save nothing: one opening serves them all (26/12/2026, a new opening each took most of the time).
test.describe("read on one opening of the page", () => {
  let page: import("@playwright/test").Page;
  test.beforeAll(async ({ browser }) => {
    const context = await browser.newContext();
    await signIn(context);
    page = await context.newPage();
    await openMacro(page);
  });
  test.afterAll(async () => { await page?.context().close(); });

  test("five risk lights with their thresholds; missing data is said, not shown as green", async () => {
    const box = page.getByRole("region", { name: "Đèn tín hiệu rủi ro vĩ mô" });
    const lights = box.getByRole("list", { name: "Các đèn tín hiệu" }).getByRole("listitem");
    await expect(lights).toHaveText([/Giá dầu WTI/, /Đồng USD/, /Tỷ giá tự do/, /Tỷ giá Vietcombank so với trần/, /Lợi suất trái phiếu Mỹ/,
      /Khối ngoại/, /Lãi suất liên ngân hàng/, /P\/E VN-Index/, /PMI sản xuất Việt Nam/]);
    await expect(box.getByTestId("signal-pmi")).toContainText("cảnh báo < 50 · nguy hiểm < 48");
    await expect(box.getByTestId("signal-oil")).toContainText("cảnh báo ≥ +10% · nguy hiểm ≥ +20%");
    await expect(box.getByTestId("signal-interbank")).toContainText("cảnh báo ≥ 5%/năm · nguy hiểm ≥ 7%/năm");
    await expect(box).toContainText("không phải khuyến nghị");
    await expect(box.getByLabel("Tóm tắt các đèn")).toContainText(/\d nguy hiểm · \d cảnh báo · \d bình thường/);
    await expect(box.getByTestId("signal-oil")).not.toContainText("giảm:");  // oil falling is not a risk (owner, 21/11/2026)
    await expect(box.getByRole("link", { name: "Giá dầu WTI" })).toHaveAttribute("href", "#chi-so-wti");
    await expect(page.locator("#chi-so-wti")).toHaveCount(1);  // the light leads to its row of the table
  });

  test("the rate cycle line says which rates it reads and waits for six months of Vietnam data", async () => {
    const box = page.getByRole("region", { name: "Mốc chu kỳ lãi suất" });
    await expect(box).toBeVisible();
    await expect(box).toContainText("chưa đủ 6 tháng dữ liệu Việt Nam");
    await expect(box).toContainText("không phải khuyến nghị");
  });

  test("the VND–USD spread warns below zero and the swap calculator prices a swap", async () => {
    const spread = page.getByRole("region", { name: "Chênh lệch lãi suất VND–USD" });
    await expect(spread.getByTestId("spread-latest")).toContainText("−0,30 điểm %");
    await expect(spread).toContainText("Chênh lệch đang âm");
    const term = spread.getByTestId("term-spread");  // 5,6% − 4,125% (4,00–4,25%), and 5,6% − 4,6% for next year
    await expect(term).toContainText("+1,48 điểm %");
    await expect(term.getByRole("listitem").filter({ hasText: `cuối ${nextYear}` })).toContainText("+1,00 điểm %");
    const swap = page.getByRole("region", { name: "Chi phí hoán đổi ngoại tệ" });
    await expect(swap.getByLabel("Lãi suất USD")).toHaveValue("3,9");
    await swap.getByLabel("Tỷ giá giao ngay").fill("24.399");
    await swap.getByLabel("Tỷ giá kỳ hạn").fill("24.704");
    await swap.getByLabel("Lãi suất USD").fill("3,89");
    const out = swap.getByRole("list", { name: "Kết quả hoán đổi" });
    await expect(out).toContainText("2,50%/năm");
    await expect(out).toContainText("6,39%/năm");
  });

  test("the central rate shows its band, the open market its latest session, and the month's trade and FDI", async () => {
    const fx = page.getByRole("region", { name: "Tỷ giá trung tâm và biên độ" });
    await expect(fx.getByTestId("fx-central")).toContainText("25.000 đ/USD");
    await expect(fx).toContainText("sàn 23.750 – trần 26.250");
    await expect(fx).toContainText("Tỷ giá Vietcombank chỉ còn cách trần 0,19%");
    await expect(fx).toContainText(new Date().getMonth() === 0 ? /Chưa có tỷ giá trung tâm đầu năm|Từ đầu năm: 0%/ : "Chưa có tỷ giá trung tâm đầu năm");  // the fixture's only rate is today's, early January's own first
    const omo = page.getByRole("region", { name: "Thanh khoản hệ thống" });
    await expect(omo.getByTestId("omo-latest")).toContainText("bơm 1.500 tỷ đ");
    await expect(omo.getByRole("table", { name: "Kết quả thị trường mở phiên mới nhất" }).getByRole("row")).toHaveCount(2);  // the empty 91-day row is left out
    await expect(omo).toContainText("cần đủ phiên của 91 ngày");
    const ext = page.getByRole("region", { name: "Cán cân ngoại tệ" }).getByRole("list", { name: "Cán cân và FDI" });
    await expect(ext).toContainText("nhập siêu 1,5 tỷ USD");
    await expect(ext).toContainText("20 tỷ USD (+8,5% so cùng kỳ)");
  });

  test("the US macro calendar of the Fed and BLS sits above the owner's own macro calendar", async () => {
    const us = page.getByRole("region", { name: "Lịch vĩ mô Mỹ" });
    await expect(us).toContainText("giờ Việt Nam");
    await expect(us.getByRole("status")).toHaveCount(0);
    const box = await us.boundingBox(), own = await page.getByRole("region", { name: "Lịch và nhật ký vĩ mô" }).boundingBox();
    expect(box!.y).toBeLessThan(own!.y);
  });

  test("the week chain from US inflation to the dong sits below the domestic chain, each link labelled", async () => {
    const box = page.getByRole("region", { name: "Chuỗi liên thị trường trong tuần" });
    await expect(box.getByTestId("us-chain-us_cpi")).toBeVisible();
    await expect(box.getByTestId("us-chain-usd_vnd")).toContainText(/khớp chuỗi|ngược chuỗi|đi ngang|chưa có số|chưa có chiều|mở đầu chuỗi/);
    await expect(box.getByTestId("us-chain-summary")).not.toBeEmpty();
  });

  test("the Asian markets section and the fuel link of the chain are on the macro page", async () => {
    await expect(page.getByRole("region", { name: "Chứng khoán châu Á" })).toContainText(/VNDirect/);
    const us = page.getByRole("region", { name: "Chứng khoán Mỹ" }).getByRole("list", { name: "Các chỉ số Mỹ" });
    await expect(us).toContainText("S&P 500");
    await expect(us).toContainText("+1,64%");
    await expect(page.getByRole("region", { name: "Chuỗi tác động vĩ mô" }).getByTestId("chain-fuel")).toContainText("Giá xăng trong nước");
  });

  test("the Fed path shows the latest projections against the round before and today's range", async () => {
    const box = page.getByRole("region", { name: "Lộ trình Fed dự kiến" });
    await expect(box.getByTestId("fed-now")).toContainText("4,00–4,25%");
    await expect(box.getByTestId("fed-now")).toContainText("10/12/2026");
    const table = box.getByRole("table", { name: "Dự báo của FOMC theo năm" });
    await expect(table).toContainText("Kỳ dự báo 09/12/2026, so với kỳ 16/09/2026");
    const next = table.getByRole("row", { name: new RegExp(`^${nextYear}`) });
    for (const text of ["4,6%", "4,1%", "2 lần tăng 0,25", "2,5%"]) await expect(next).toContainText(text);
    await expect(table.getByRole("row", { name: /Dài hạn/ })).toContainText("3,4%");
  });

  test("the short-long spread and the monetary transmission say what they have and what is missing", async () => {
    // MAI buổi 1, bước 4 và 5 (19/12/2026): synthetic fixture only; the label needs 21 one-month interbank sessions
    const box = page.getByRole("region", { name: "Lãi suất ngắn–dài và truyền dẫn tiền tệ" });
    await expect(box.getByRole("heading", { name: "Truyền dẫn tiền tệ", exact: true })).toBeVisible();
    await expect(box.getByTestId("truyen-dan-nhan")).toBeVisible();
    await expect(box).toContainText("Mô tả hướng đi, không khuyến nghị");
    // MAI buổi 3 (19/12/2026): the same fixture has no credit figures and no targets, and the block says so
    await expect(box.getByTestId("tin-dung-tien-mat")).toContainText("Chưa có tăng trưởng tín dụng trong kho");
    await expect(box.getByTestId("fisher")).toContainText(/Chưa (có M2|nhập chỉ tiêu)/);
  });

  test("the rate corridor says when the refinancing rate is not stored", async () => {
    // MAI buổi 3 (19/12/2026): the synthetic fixture has no policy rates
    await expect(page.getByRole("region", { name: "Hành lang lãi suất điều hành" }).getByTestId("hanh-lang")).toHaveText("Chưa có lãi suất tái cấp vốn trong kho.");
  });

  test("the exchange-rate block says what is missing", async () => {
    // MAI buổi 4 (20/12/2026): the synthetic fixture has no balance of payments
    const box = page.getByRole("region", { name: "Áp lực tỷ giá và cán cân thanh toán" });
    await expect(box.getByTestId("can-can")).toHaveText("Chưa có cán cân thanh toán trong kho.");
    await expect(box.getByRole("heading", { name: "Chênh lệch lạm phát Việt Nam – Mỹ (bối cảnh dài hạn)" })).toBeVisible();
  });

  test("the budget block says what is missing and draws the policy mix", async () => {
    // MAI buổi 3 (19/12/2026): the synthetic fixture has no budget figures
    const box = page.getByRole("region", { name: "Tài khóa và phối hợp chính sách" });
    await expect(box.getByTestId("tai-khoa")).toHaveText("Chưa có số thu chi ngân sách trong kho.");
    const table = box.getByRole("table", { name: "Bảng phối hợp tiền tệ và tài khóa" });
    await expect(table.getByRole("row", { name: /^nới lỏng/ })).toContainText("thuận lợi nhất theo bài");
    await expect(table.getByText("Hiện tại")).toHaveCount(0);
    // Nợ công (20/12/2026): the official figures ship with the app; the World Bank's part is not in the fixture
    await expect(box.getByRole("table", { name: "Nợ công so với GDP theo năm" }).getByRole("row", { name: /2024/ })).toContainText("34,0%");
    await expect(box.getByTestId("no-cong")).toContainText("Chưa đọc được nợ nước ngoài của khu vực công từ World Bank.");
  });

  test("the correction-or-reversal box sets VN-Index's fall from its peak beside the rate direction", async () => {
    const box = page.getByRole("region", { name: "Điều chỉnh hay đảo chiều" }).getByTestId("market-phase");
    await expect(box).toContainText("Chưa có giá đóng cửa cuối năm trước");  // the synthetic closes start in February 2026, rising
    await expect(box).toContainText("hiện cách đỉnh 0,00%");
    await expect(box).toContainText("thuộc nhịp giảm (dưới 10%)");
    await expect(page.getByRole("region", { name: "Điều chỉnh hay đảo chiều" })).toContainText("không khuyến nghị mua bán");
  });

  test("the four shocks show the lesson's table and say when no quarter is stored", async () => {
    // MAI buổi 3 (19/12/2026): the synthetic fixture has no quarterly figures
    const box = page.getByRole("region", { name: "Bốn cú sốc cung – cầu" });
    await expect(box.getByTestId("cu-soc-hien-tai")).toHaveText("Chưa có GDP và CPI theo quý trong kho.");
    await expect(box.getByRole("table", { name: "Bốn cú sốc theo bài học" }).getByRole("row", { name: /^cung tiêu cực/ })).toContainText("Giá dầu tăng vọt");
  });

  test("the investment clock shows the lesson's four phases and says when no quarter is stored", async () => {
    // MAI buổi 5 (20/12/2026)
    const box = page.getByRole("region", { name: "Đồng hồ đầu tư" });
    await expect(box.getByTestId("dong-ho-hien-tai")).toHaveText("Chưa có GDP và CPI theo quý trong kho.");
    await expect(box.getByRole("table", { name: "Bốn pha theo bài học" }).getByRole("row", { name: /^đình lạm/ })).toContainText("Tiền gửi");
  });

  test("Đồng hồ đầu tư → Chuỗi giá trị lists each phase's lesson sectors with their value chains today", async () => {
    // Chu kỳ ngành bước 4 (21/12/2026); no quarter stored, so no phase is current and the first is shown
    const box = page.getByRole("region", { name: "Đồng hồ đầu tư" }).getByTestId("dong-ho-chuoi");
    await expect(box).toContainText("Chưa xếp được pha của quý gần nhất.");
    const recovery = box.getByRole("table", { name: "Ngành bài nêu cho pha phục hồi và chuỗi giá trị" });
    await expect(recovery.getByRole("row", { name: /^Ngân hàng/ })).toContainText("chưa có năm nào");
    await expect(recovery.getByRole("row", { name: /^Ngân hàng/ })).toContainText(/Ngân hàng.*: tốt \d+% · xấu \d+% · trung tính \d+% · chưa đánh giá được \d+%/);
    await box.getByRole("button", { name: "suy thoái" }).click();
    const recession = box.getByRole("table", { name: "Ngành bài nêu cho pha suy thoái và chuỗi giá trị" });
    await expect(recession.getByRole("row", { name: /^Viễn thông/ })).toContainText("Hạ tầng viễn thông và xây lắp");  // draft with reference tickers (21/12/2026)
    await expect(recession.getByRole("row", { name: /^Viễn thông/ })).toContainText("chưa duyệt");
    await expect(recession.getByRole("row", { name: /^Thực phẩm và đồ uống/ })).toContainText("Sữa");
  });

  test("Sự kiện vĩ mô → ngành lists every chain a variable reaches, at which stage, and what it does now", async () => {
    // MAI buổi 5 mục 8 (21/12/2026); the fixture stores one point of the dollar, so it cannot be read yet
    const box = page.getByRole("region", { name: "Sự kiện vĩ mô → ngành" });
    await box.getByRole("button", { name: /^Tỷ giá \(9 chuỗi\)$/ }).click();
    await expect(box.getByRole("button", { name: /^Tỷ giá/ })).toHaveAttribute("aria-pressed", "true");
    const table = box.getByRole("table", { name: "Chuỗi chịu tác động của Tỷ giá" });
    await expect(table.getByRole("row", { name: /^Sữa/ })).toContainText("Đầu vào");
    await expect(table.getByRole("row", { name: /^Dệt may/ })).toContainText("Đầu ra");
    await expect(table.getByRole("row", { name: /^Sữa/ })).toContainText("chưa đánh giá được: mới có một kỳ số liệu, chưa so được");
    await expect(box.getByTestId("su-kien-dem")).toHaveText("Hiện tại: tốt 0 · xấu 0 · trung tính 0 · chưa đánh giá được 9");
  });

  test("Sự kiện vĩ mô → ngành has its own Xuất nhập khẩu (Hải quan) group, read over three months against a year before", async () => {
    // owner 21/12/2026; the fixture seeds rubber exports, 120 000 t a month against 100 000 t a year before
    const box = page.getByRole("region", { name: "Sự kiện vĩ mô → ngành" });
    await box.getByRole("button", { name: /^Xuất nhập khẩu \(Hải quan\) \(7 chuỗi\)$/ }).click();
    const table = box.getByRole("table", { name: "Chuỗi chịu tác động của Xuất nhập khẩu (Hải quan)" });
    const rubber = table.getByRole("row", { name: /^Cao su tự nhiên/ });
    await expect(rubber).toContainText("Sản lượng xuất khẩu cao su (Hải quan)");
    await expect(rubber).toContainText("cao hơn cùng kỳ năm trước 20,0% → tốt");
    await expect(table.getByRole("row", { name: /^Dệt may/ })).toContainText("chưa đánh giá được");
    await expect(box.getByRole("button", { name: /^Hàng hóa, cước và chỉ báo khác/ })).toBeVisible();
  });

  test("assumed price changes add up by the basket's weights, and a blank group is not counted", async () => {
    const block = page.getByRole("region", { name: "Đóng góp vào CPI theo nhóm hàng" });
    await expect(block.getByTestId("cpi-dong-gop")).toHaveText("Chưa nhập mức tăng nào.");
    await block.getByLabel("Mức tăng giả định: Thực phẩm").fill("5");
    await block.getByLabel("Mức tăng giả định: Giao thông").fill("-10,5");
    await expect(block.getByRole("row", { name: /^Thực phẩm/ })).toContainText("+1,12");
    await expect(block.getByRole("row", { name: /^Giao thông/ })).toContainText("−1,05");
    await expect(block.getByTestId("cpi-dong-gop")).toContainText("+0,07 điểm % vào CPI. Mới nhập 32,30% rổ hàng");
    await block.getByRole("button", { name: "Xóa giả định" }).click();
    await expect(block.getByTestId("cpi-dong-gop")).toHaveText("Chưa nhập mức tăng nào.");
  });

  test("Bảng tóm tắt vĩ mô lists every block, says what is missing and links to the block", async () => {
    const table = page.getByRole("table", { name: "Nhãn hiện tại của từng khối vĩ mô" });
    await expect(table.getByRole("row")).toHaveCount(9);  // the header and eight rows
    await expect(table.getByTestId("tom-tat-hanh_lang")).toContainText("Chưa có lãi suất tái cấp vốn trong kho");
    for (const link of await table.getByRole("link").all()) {
      await expect(page.locator((await link.getAttribute("href"))!)).toHaveCount(1);
    }
  });

  test("Xuất nhập khẩu theo tháng (Hải quan) shows each series by month, its three-month change and the chains that use it", async () => {
    // owner, 21/12/2026; the fixture holds rubber exports only
    const box = page.getByRole("region", { name: "Xuất nhập khẩu theo tháng (Hải quan)" });
    const rubber = box.getByTestId("hai-quan-vn_export_rubber_qty");
    await expect(rubber).toContainText("Xuất khẩu: Cao su");
    await expect(rubber).toContainText("nghìn tấn");
    await expect(rubber).toContainText("120,0");
    await expect(rubber).toContainText("+20,0%");
    await expect(rubber).toContainText("Cao su tự nhiên");
    await expect(box.getByTestId("hai-quan-vn_import_pharma")).toContainText("chưa có số trong kho");
    await expect(box.getByTestId("hai-quan-vn_import_pharma")).toContainText("Dược phẩm");
    await expect(box.getByRole("columnheader", { name: /^11\/2026/ })).toContainText("sơ bộ");  // the fixture's figures carry no release: sơ bộ
  });
});
