# Quy trình danh mục: bốn việc từ bài My Portfolio buổi 1 (chủ sở hữu duyệt 26/12/2026)

Kaizen từ tài liệu "Quản trị danh mục đầu tư: My Portfolio buổi 1". Dữ liệu cá nhân chỉ tính trên máy, không gửi AI, không nằm trong MCP công khai. Thiếu số thì ghi
thiếu kèm lý do; không ước lượng. Mọi kết quả là đối chiếu, không phải dự báo hay khuyến nghị.

## Chỗ đặt
Trang mới "Quy trình danh mục" (`/process`): Bảng 8 bước, Chiến lược đã chọn và việc đã làm, Lợi nhuận của bạn đến từ đâu. Phần lý do đổi tỷ trọng nằm ngay ở Phân bổ mục
tiêu theo chu kỳ (Hồ sơ & rủi ro → Kế hoạch), nơi tỷ trọng được sửa. Không chọn: gộp vào Năm tài chính (đã sáu khối).

## 1. Lợi nhuận của bạn đến từ đâu (`domain/return_sources.py`)
- Mỗi năm có trong sổ giao dịch: lãi = giá trị cuối − giá trị đầu − tiền nộp ròng, cùng chuỗi giá trị với Hiệu suất. Giá trị giao dịch = (mua + bán) / 2. Danh mục bình quân = trung
  bình giá trị các phiên trong năm (cả tiền mặt).
- Biên lãi (lãi / giá trị giao dịch) × vòng quay (giá trị giao dịch / danh mục bình quân) × đòn bẩy (danh mục bình quân / vốn tự có) = lợi tức trên vốn tự có.
- Vay ký quỹ là số tự khai theo năm: dư nợ bình quân và lãi vay đã trả; vốn tự có = danh mục bình quân − dư nợ; lãi vay trừ khỏi lãi. Chưa khai thì không tính đòn bẩy và không coi là
  không vay. Lưu ở `settings/margin_debt`.
- Bốn chiến lược theo mốc của bài: vòng quay từ 200% một năm là năng động; có vay là dùng đòn bẩy. Năm chưa đủ 12 tháng không quy đổi ra cả năm: đã tới 200% thì kết luận, chưa tới thì
  ghi "đến nay".
- Năm không có lệnh nào: không có biên lãi, chỉ có lãi trên danh mục bình quân.

## 2. Chiến lược đã chọn và việc đã làm (`domain/portfolio_strategy.py`)
- Bạn ghi: một trong bốn chiến lược, thời gian dành cho thị trường (hằng ngày, hằng tuần, hằng tháng), mức giảm chịu được (%), ghi chú. Lưu ở `settings/strategy`.
- Đối chiếu với hai năm gần nhất: vòng quay, vay, số ngày có lệnh so với số tuần hoặc số tháng, và lần giảm sâu nhất từ đỉnh của danh mục (chuỗi Hiệu suất, đã bỏ tiền nộp rút). Mỗi dòng: khớp,
  lệch, hoặc chưa đối chiếu được và vì sao.

## 3. Đổi tỷ trọng phải kèm lý do vĩ mô (`domain/allocation_reasons.py`)
- Sửa hoặc xóa một mục tiêu đã đặt thì bắt buộc ghi lý do; đặt lần đầu thì tùy chọn. Đây là thay đổi so với spec Phân bổ mục tiêu theo chu kỳ, theo yêu cầu của chủ sở hữu.
- Lưu cùng lý do: tỷ trọng trước và sau, giai đoạn lãi suất, GDP và CPI quý gần nhất, lãi tiền gửi, lợi suất trái phiếu, PMI, tỷ giá, lãi suất Mỹ, VN-Index và P/E. Số nào kho không có thì nêu tên.
- Sau 6 tháng nhắc ở Cần để ý (và bản tin tuần): lý do còn đúng không, cạnh số lúc đó và số hôm nay. Còn đúng thì hẹn lại 6 tháng; không còn đúng, hoặc tỷ trọng đã được đổi tiếp, thì đóng.
  Lưu ở `settings/allocation_reasons`, ghi cùng lượt với tỷ trọng.

## 4. Bảng 8 bước (`domain/process_steps.py`)
- Mỗi bước: lần làm gần nhất, lấy từ ngày của các bản ghi bạn đã lưu, hoặc ngày bạn bấm "Đã làm hôm nay"; quá hạn theo số tháng của bước, mặc định 6 (nhịp của Rà soát 6 tháng), sửa được từng bước.
- Bước 6 (thực thi) không có hạn: không mua bán không phải là trễ. Mở trang không được tính là đã làm. Lưu ở `settings/process_steps`.
- Bước quá hạn được nhắc một lần trong tin Telegram "Việc tài chính hôm nay" (chủ sở hữu yêu cầu 26/12/2026); làm lại rồi quá hạn lần nữa thì nhắc lại. Bước chưa từng làm không nhắc.
  Lưu ở `settings/process_reminded`.

## 5. Mức lời khi chỉ chia tài sản rồi để yên (`domain/floor_returns.py`, `services/floor.py`, chủ sở hữu yêu cầu 26/12/2026)
- Lãi từng năm của bốn lớp, từ cuối năm trước đến cuối năm: tiền gửi 12 tháng (ADB, mức cuối năm trước); trái phiếu là trung vị các quỹ trái phiếu có giá ở cả hai cuối năm (Fmarket,
  `market/bond_fund_years.py`, đọc lại khoảng mỗi tháng); vàng là giá bán ra SJC (`config/sjc-year-end.json` 2009–2025, sau đó giá từng ngày của CafeF, `market/sjc_year_end.py`); cổ phiếu là
  VN-Index cộng cổ tức.
- Cổ tức (`market/vnindex_dividend.py`): cổ tức tiền mặt bốn quý ÷ vốn hóa cuối năm, coi như nhận cuối năm: (1 + mức tăng) × (1 + tỷ suất) − 1. 2017 về sau là số VNDirect công bố (đọc một lần
  mỗi tháng 1); 2014–2016 VNDirect không có nên tính cùng cách từ báo cáo lưu chuyển tiền tệ của các mã còn niêm yết (`config/vnindex-dividend-yield.json` ghi cách tính và mức lệch khi đối chiếu).
  Không có chuỗi VN-Index tổng thu nhập công khai (CEIC chỉ có VN30, trả phí). Năm thiếu cổ tức thì thiếu lớp cổ phiếu, không hiện số chưa có cổ tức.
- Bán vàng: bình quân và các kỳ tệ nhất tính bán hết vàng ở giá mua vào cuối kỳ; lãi từng năm và phần vàng chia lại giữa kỳ chưa trừ. Giá mua vào cuối 2016, 2017 hai nguồn lệch khoảng 3%: giữ số
  thấp hơn.
- Trang tính theo tỷ trọng người dùng nhập (không lưu): để yên, chia lại mỗi cuối năm, từng lớp riêng, và kỳ 1, 3, 5 năm tệ nhất. Chỉ dùng dải năm liên tục đủ bốn lớp; năm thiếu thì nêu lớp thiếu.
- Sổ của bạn so với để yên (`against_floor` của `/internal/process`): lợi suất của sổ đã loại nạp, rút theo từng năm dương lịch, cạnh cùng tỷ trọng chia đầu năm và VN-Index. Năm chưa trọn so đúng những
  ngày sổ có, giá gần nhất trong 10 ngày trước mỗi đầu; tiền gửi theo số ngày; cổ tức không cộng vì chỉ có theo năm. Lớp thiếu giá thì nêu tên, không tính.
- Lợi suất phát hành trái phiếu doanh nghiệp không có chuỗi công khai theo năm, và không phải lãi người mua nhận được khi có trái phiếu chậm trả, nên dùng quỹ trái phiếu.

## Đã làm (26/12/2026)
- Phần 1, 2, 4: `services/portfolio_process.py`, `/internal/process` (PUT `debt`, `strategy`, `steps`), `portfolio-process.tsx`.
- Phần 3: `services/allocation_reasons.py`, `/internal/cycle-targets` (thêm `reason`, POST `review`), `cycle-targets.tsx`.

## Bổ sung từ My Portfolio buổi 3 (chủ sở hữu chọn thứ tự 2 → 1 → 3 → 4, 26/12/2026)
- **Mua thêm khi đang lỗ** (`domain/average_down.py`, trong Hậu kiểm quyết định): mỗi ngày mua thêm một mã khi giá đóng cửa thấp hơn giá vốn từ 5% (giá điều chỉnh, như Hậu kiểm), lần thứ mấy trong đợt nắm, có lý do ở Nhật ký không, luận điểm hôm đó chưa ghi, còn đứng hay đã bị phá; kết quả 6 tháng cạnh các lần mua khác, dưới 5 lần không kết luận. Kiểm tra trước khi mua nhắc cùng điều đó trước khi ghi lệnh, không chặn.
- **Sáu nhóm cổ phiếu** (`domain/stock_groups.py`, trang Theo dõi): từ báo cáo năm đã lưu, mỗi nhóm kèm số làm bằng chứng. Mốc của ứng dụng: tăng trưởng từ 15% một năm trong 3 năm (lợi nhuận kèm ROE từ 15%); hiệu quả là biên ròng và vòng quay tài sản cùng cao hơn 3 năm trước; chu kỳ là trong 10 năm có một lần giảm lợi nhuận từ 50% hoặc hai lần từ 30%, và mọi ngân hàng; phòng thủ là 5 năm liền CFO dương, trả cổ tức tiền mặt từ 40% lợi nhuận, không lần nào giảm từ 30%, và mọi bảo hiểm; hết đà là 5 năm dưới 5% một năm dù từng từ 10%. Thử lại đúng ví dụ của bài (FPT, ngân hàng, GAS, VNM). Kèm tỷ trọng cổ phiếu đang nắm trong từng nhóm. Buổi 4 thêm ROA vào nhóm hiệu quả và nhóm Cơ hội phục hồi: xem [cấu trúc danh mục](2026-12-26-cau-truc-danh-muc-design.md).
- **Sáu chiến lược của bài** (`domain/strategy_styles.py`, trang Quy trình danh mục, `GET /process/styles`): giá ba quỹ bài nêu mà Fmarket có (DCDS chiến lược 2, VESAF chiến lược 1, VIBF chiến lược 5), đọc khoảng mỗi tháng vào `data/strategy-funds.json` (`market/strategy_funds.py`); lời từng năm, mức giảm sâu nhất trong thời gian cả ba cùng có, và cạnh sổ của chủ sở hữu trong đúng những ngày đó. VOF, VSAP, VMIP không có giá ở Fmarket nên chỉ nêu tên. Giá nhảy quá 15% rồi quay về trong 4 ngày bị bỏ và ghi ngày ra (DCDS 04 và 05/01/2020); tệp giữ nguyên giá nguồn.
- **Việc đang làm giống chiến lược nào**: xét lần lượt: một, hai ngành là chiến lược 4; tỷ trọng cổ phiếu gần VIBF hơn quỹ cổ phiếu thấp nhất là 5; vòng quay từ 85% một năm (mốc của buổi 3) là 2; còn lại mã VN30 từ nửa cổ phiếu trở lên là 3, dưới nửa là 1. Năm chưa trọn chỉ tính khi đã đạt 85%. Phần đối chiếu "năng động" cũ vẫn dùng mốc 200% của buổi 1. Thiếu số nào thì nêu tên; chiến lược 6 không đối chiếu.
- **Chiến lược đủ bốn phần**: `settings/strategy` thêm chiến lược của bài (1 đến 5), lời mục tiêu, cách làm, năng lực, kế hoạch hành động, nguồn vốn; tất cả không bắt buộc nên bản ghi cũ vẫn đọc được. Đối chiếu với việc đang làm, với bảng ba nhà đầu tư của bài và với số năm các quỹ thật đạt mục tiêu.
- **Bảng nguồn lực**: tuổi (Sức khỏe tài chính), khẩu vị rủi ro (khảo sát), tỷ lệ tích lũy (Thu chi hằng tháng), kinh nghiệm (câu 9 của khảo sát), thời gian (Chiến lược). Mỗi dữ kiện chỉ ra nhà đầu tư A, B hoặc C; bên được nhiều nhất là gần nhất, bằng nhau thì nêu cả hai và không kết luận. Nhóm cân bằng tính cho cả B và C; thời gian hằng tuần, hằng tháng tính là ít. Chi phí vốn chỉ được nêu, không tính phiếu.
