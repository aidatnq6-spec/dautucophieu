# Thực hành quản trị danh mục (My Portfolio buổi 5)

Chủ sở hữu chọn cả bốn phần theo thứ tự, 26/12/2026. Dữ liệu cá nhân chỉ ở trên máy và kho cá nhân, không gửi AI. Mô tả và đối chiếu, không khuyến nghị, không đặt lệnh.

## 1. Kịch bản VN-Index của bạn (trang Kịch bản phân bổ, `domain/index_zones.py`, `settings/index_zones`)
- 2 đến 6 vùng điểm từ cao xuống thấp, vùng cuối không có mức thấp nhất; mỗi vùng một tỷ lệ của Vốn dành cho cổ phiếu và lý do. Nút điền sẵn chỉ điền mức điểm (90, 80, 70% đỉnh một năm), không điền tỷ lệ.
- Hiện vùng đang ở, còn hoặc vượt bao nhiêu tiền, và ước tính cổ phiếu đang nắm đổi bao nhiêu khi chỉ số chạm mép gần nhất của vùng khác (beta danh mục × mức đổi). Thiếu beta của một mã thì không ước tính.
- Nhắc Telegram (`zone_remind_run`, tin "Việc tài chính hôm nay") khi đóng cửa ở vùng khác đủ 3 phiên; vùng đầu tiên và lần đổi mép vùng chỉ ghi nhớ (`settings/index_zone_told`).
- Beta cao sau khi thị trường rơi: mỗi lần VN-Index lần đầu đóng cửa thấp hơn đỉnh 250 phiên từ 20% (tính lại khi đã về trong 5%), một phần ba mã beta cao nhất và thấp nhất của VN100 hiện nay sau 120 phiên, tính từ ngày đó và từ đáy. Đo 26/12/2026: từ ngày đó beta cao thua cả 3 lần (2018, 2020, 2022). Vì vậy ứng dụng không gợi ý mua mã beta cao khi rơi.

## 2. Hồ sơ rủi ro từng mã (Danh mục → Cấu trúc danh mục)
- Thêm vào bảng beta: mức của bài (trên 1,20; 1,00 đến 1,20; 0,80 đến dưới 1,00; dưới 0,80), dao động một năm, tương quan với VN-Index, nhóm cổ phiếu.
- Hai mức giá do bạn đặt kèm việc sẽ làm (`settings/price_actions`); chạm mức thì báo trên trang. Nút Bật cảnh báo ghi vào Cảnh báo giá đã có (nghìn đồng), không tạo trùng.

## 3. Danh mục mẫu (trang Quy trình danh mục, `domain/model_portfolios.py`, `settings/model_portfolios`)
- 1A, 1B, 2A từ 19/08/2024, chia đều vì bài không ghi tỷ trọng; tối đa 10 danh mục của bạn. Mua một lần rồi để yên, giá điều chỉnh, cạnh VN-Index và sổ của bạn trong đúng những ngày cả hai cùng có.
- Ngày lưu do máy chủ ghi và giữ nguyên khi chỉ đổi tên; ngày bắt đầu sớm hơn ngày lưu thì ghi rõ là chọn khi đã biết kết quả. Thiếu giá trong 10 ngày từ ngày bắt đầu thì nêu mã, không tính.

## 4. Các mã có thay nhau tăng không (trang Danh mục, `domain/turns.py`)
- Tối đa 12 tháng: lãi lỗ từng mã = đổi giá trị trừ tiền bỏ vào cộng tiền nhận về. Tháng thiếu giá thì nêu mã, không tính. Dưới 6 tháng không kết luận. Trên một nửa phần lãi đến từ một mã thì báo.
- Thử 3.600 danh mục 6 mã ngẫu nhiên của VN100 (12 khung một năm từ 2020): nhóm ít tương quan không có nhiều mã thay nhau dẫn đầu hơn (5,2 so với 5,2 mã trong 12 tháng), lời ngang nhau, giảm sâu nhất 23,7% so với 26,3%.

## Không làm
Tự gợi ý mua mã beta cao khi thị trường rơi; ép danh mục về 5–6 mã.
