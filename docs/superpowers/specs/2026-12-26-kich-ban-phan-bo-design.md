# Kịch bản phân bổ (My Portfolio buổi 2)

Chủ sở hữu chọn cả bốn phần ngày 26/12/2026. Trang `/allocation`, `/internal/allocation-plan`, `services/allocation_plan.py`; bốn hồ sơ mẫu nằm trong Mức lời khi để yên ở `/process`.
Dữ liệu cá nhân, không gửi cho AI. Mô tả và tính toán, không khuyến nghị mua bán, không đổi Tháp tài sản hay mục tiêu đã đặt.

## 1. Lời kỳ vọng và lỗ tối đa của cả danh mục (`domain/mix_outlook.py`, bản ghi `settings/layer_outlook`)
- Mỗi lớp có lời kỳ vọng và lỗ tối đa do chủ sở hữu nhập; tổng theo tỷ trọng đang có (sau quỹ dự phòng) và mục tiêu của giai đoạn lãi suất hiện tại. Lớp có tiền mà chưa có số: nêu tên, không cộng.
- Bên cạnh là đúng tỷ trọng đó qua từng năm thật (`floor_years`, chia lại mỗi cuối năm): năm tệ nhất, bình quân, số năm lỗ, và lớp nào đặt lỗ nhẹ hơn năm tệ nhất của nó. Tiền số không có số nhiều năm
  nên tính trên phần còn lại và nói rõ. Đối chiếu với mức giảm chịu được của Chiến lược.
- Lý do: ví dụ của bài (lỗ tối đa 7,8%) giả định cổ phiếu chỉ lỗ 10%; đúng tỷ trọng đó năm 2022 lỗ 16,4%.

## 2. Kịch bản giải ngân P × Q (`domain/deploy_scenario.py`, bản ghi `settings/deploy_plan`)
- P rẻ: P/E VN-Index không quá trung vị 1.250 phiên gần nhất tính tới phiên đó (ứng dụng tính trước 15/12/2017, VNDirect từ đó). Q mạnh: giá trị khớp lệnh bình quân 20 phiên không kém 120 phiên
  (VNDirect từ 24/08/2017, `market/index_turnover.py`). Đủ cả hai từ 13/02/2018.
- Chủ sở hữu đặt phần trăm hạn mức cho từng ô; hạn mức là Vốn dành cho cổ phiếu. Hiện mức của ô, đang giữ, còn hoặc nhiều hơn bao nhiêu.
- Mỗi ô kèm VN-Index sau 250 phiên (trung vị, tỷ lệ tăng), số phiên và số đợt (cách nhau hơn 60 phiên), vì các phiên gối lên nhau.

## 3. Bốn hồ sơ mẫu (`floor-return.tsx`)
- Tỷ trọng của bài, số "tối thiểu" bài ghi, bình quân và năm tệ nhất thật; đánh dấu hồ sơ có tỷ trọng cổ phiếu gần nhóm rủi ro nhất (bằng nhau thì lấy hồ sơ ít cổ phiếu hơn). Bấm Dùng chỉ thử trong mục.

## 4. Xem lại tỷ trọng hàng quý (`domain/quarter_review.py`, bản ghi `settings/quarter_notes`)
- Mỗi quý một phiếu giữ nguyên kèm lý do và số lúc đó (lợi suất trái phiếu Chính phủ 10 năm và mức đổi 3 tháng, ô P × Q, độ lệch từng lớp); một lần đổi ở Phân bổ mục tiêu theo chu kỳ trong quý cũng
  tính là đã xem lại, không nhập hai nơi.
- Mỗi lần đổi mục tiêu của giai đoạn đang áp dụng được so với giữ nguyên: phần tỷ trọng đã đổi × mức tăng của lớp, tới lần đổi kế tiếp hoặc hôm nay (`growth_between`, chưa có cổ tức). Lớp không đổi thì
  không cần giá. Dưới 90 ngày ghi "chưa kết luận". So mục tiêu với mục tiêu, không phải lệnh đã mua bán.
- Lãi tiền gửi của năm mà ADB chưa công bố: dùng chuỗi `deposit_12m` của ứng dụng cuối tháng 12 năm đó.
- Đã ghi ít nhất một phiếu thì quý sau chưa ghi hiện ở Cần để ý; chưa ghi lần nào thì không nhắc.

## Không làm
- Tự chuyển tỷ trọng theo lợi suất 10 năm: kho chỉ có từ 02/10/2026, chưa kiểm được quy tắc của bài.
- Danh mục bất động sản: bài để riêng, ứng dụng đã có sổ bất động sản.
