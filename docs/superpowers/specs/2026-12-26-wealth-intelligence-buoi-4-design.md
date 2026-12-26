# Bốn việc từ bài Tài chính cá nhân WI buổi 4 (chủ sở hữu duyệt 26/12/2026)

Kaizen từ tài liệu "Webinar đầu tư 2021–2022: Wealth Intelligence buổi 4". Dữ liệu cá nhân chỉ tính trên máy, không gửi AI, không nằm trong MCP công khai.
Thiếu số thì ghi thiếu kèm lý do; không ước lượng. Mọi kết quả là số đã xảy ra hoặc phép tính trên giả định ghi rõ, không phải dự báo hay khuyến nghị.

## Các cách đã cân nhắc
- Chọn (chủ sở hữu, 26/12/2026): bốn khối thêm vào trang đang có, đọc kho và các sổ đã có.
- Không chép từ bài: "mua đều +306%, hơn mua và giữ" (kho VN-Index: +120% trên tổng tiền góp, mua và giữ +243%); "VN-Index tăng 15%/năm" (khoảng 8,1%/năm);
  các dự báo cho năm 2022.

## 1. Mua một lần, mua đều hay mua thêm khi giảm sâu (Thống kê lịch sử)
- Chọn 3, 5 hoặc 10 năm và mức giảm 10, 20 hoặc 30%. Thử mọi tháng bắt đầu trong kho VN-Index, giá cuối tháng, chỉ tháng đã xong.
- Ba cách, cùng tổng tiền chia thành số phần bằng số tháng: mua hết tháng đầu; mỗi tháng một phần; mỗi tháng một phần, tháng nào VN-Index thấp hơn mức cao nhất 12 tháng ít nhất
  x% thì mua hai phần (hết tiền sớm hơn).
- Tiền chưa mua hưởng lãi tiền gửi 12 tháng của chính năm đó: ADB Key Indicators `FMIR_OD_T12_XPA_PS`, số do Ngân hàng Nhà nước cung cấp, từ 2000 (mức cuối năm; 2000–2010 nguồn tự ước
  tính), `market/vn_deposit_year.py`, đọc mỗi ngày một lần vào `data/macro/vn-deposit-year.json`. Không ghép với Ngân hàng Thế giới (lãi tiền gửi nói chung, dừng ở 2023) vì khác định nghĩa.
  Kỳ rơi vào năm chưa có lãi (12/2026: năm 2026) không tính, chỉ đếm; bạn nhập một mức lãi thì dùng mức đó cho mọi kỳ. Không lưu.
- Mỗi cách: lãi giữa (trung vị), lần tệ nhất, lần tốt nhất (tháng bắt đầu), số kỳ lỗ, lúc thấp nhất trên đường đi, số kỳ đứng đầu. Ghi số kỳ và số kỳ không chồng lấn. Chỉ giá,
  chưa gồm cổ tức, phí, thuế.

## 2. Cổ phiếu bền bỉ 3 năm (Bộ lọc tín hiệu)
- Hai tiêu chí mới, 36 tháng đã xong gần nhất, giá đã điều chỉnh: số kỳ 12 tháng (25 kỳ, mỗi tháng một kỳ) mã tăng hơn VN-Index (từ 18; 15–17; dưới 15, chủ sở hữu chọn 26/12/2026) và lần giảm sâu nhất từ
  đỉnh (dưới 30%; 30–50%; trên 50%). Bảng kết quả hiện cả số và luôn xếp mã có nhiều kỳ hơn VN-Index lên đầu, bằng nhau thì mã giảm nông hơn, mã chưa có số xuống cuối.
- Chưa đủ 3 năm giá, thiếu một tháng, hoặc giá đã cũ: ghi thiếu kèm lý do.

## 3. Khoảng thiếu khi nghỉ hưu (Hồ sơ → Dòng tiền & mục tiêu)
- Bạn nhập năm nghỉ, lương hưu dự kiến mỗi tháng (theo giá hôm nay, hoặc số tiền của năm nghỉ thì quy về giá hôm nay), chi tiêu khi nghỉ (trống = chi tiêu ở Sức khỏe tài chính),
  số năm cần chi trả (trống = chỉ tính mức giữ nguyên vốn).
- Phần thiếu = chi tiêu − lương hưu, theo giá hôm nay. Vốn cần để bù: giữ nguyên vốn mãi (như Mốc theo lợi suất thực), và vừa đủ cho số năm đã nhập.
- Tỷ suất và lạm phát lấy của Mục tiêu dòng tiền thụ động, chưa đặt thì lãi tiền gửi 12 tháng và CPI mới nhất. So với vốn hiện có và mức góp đều tới đầu năm nghỉ.
- Lưu ở `settings/retirement`.

## 4. Bạn lãi bao nhiêu so với chính quỹ bạn mua (Quỹ mở)
- Mỗi quỹ trong Kế hoạch tích sản: lãi thật (số đơn vị × NAV mới nhất − tiền đã bỏ ra), mức sinh lời của đồng tiền (tính theo ngày từng lần mua) và mức tăng NAV từ lần mua đầu
  trong cùng thời gian. Chênh lệch là phần do thời điểm và số tiền mua.
- NAV lần mua đầu = tiền bỏ ra ÷ số đơn vị nhận (giá bạn thật sự trả, gồm phí mua), vì kho NAV chỉ có từ 13/11/2026. Lần mua sau ngày NAV mới nhất: chưa tính, nêu ra.
- Chỉ mua trong một ngày thì hai mức như nhau, chưa có gì để so. Chỉ gồm các lần mua đã ghi ở Kế hoạch tích sản.

## Thứ tự
1 → 2 → 3 → 4, mỗi phần một nhánh nối tiếp, TDD, verify ở nhánh cuối rồi merge.

## Đã làm (26/12/2026)
- Phần 1: `domain/buying_ways.py`, `/internal/history-stats/buying/{năm}/{mức giảm}/{lãi hoặc years}`, `buying-ways.tsx`.
- Phần 2: `domain/steadiness.py`, tiêu chí `beat3y`, `fall3y` của `domain/screener.py`.
- Phần 3: `domain/retirement_gap.py`, `/internal/passive-income/retirement` (`settings/retirement`), `retirement-gap.tsx`.
- Phần 4: `domain/fund_timing.py`, `/internal/funds/timing`, `fund-timing.tsx`.
