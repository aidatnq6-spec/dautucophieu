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

## Để sau
Mức sàn "không làm gì" (mục 5.2 của bài): kho chưa có giá vàng dài hạn và lợi suất trái phiếu doanh nghiệp.

## Đã làm (26/12/2026)
- Phần 1, 2, 4: `services/portfolio_process.py`, `/internal/process` (PUT `debt`, `strategy`, `steps`), `portfolio-process.tsx`.
- Phần 3: `services/allocation_reasons.py`, `/internal/cycle-targets` (thêm `reason`, POST `review`), `cycle-targets.tsx`.
