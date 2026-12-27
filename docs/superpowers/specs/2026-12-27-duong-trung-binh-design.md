# Đường trung bình trên biểu đồ Xu hướng (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 2/5 từ DHE Phân tích kỹ thuật trung cấp, Bài 03.

- Khung Ngày: MA20, MA50, MA200, khoảng cách của giá đóng cửa tới từng đường, và lần gần nhất MA50 cắt MA200. Khung Tuần: MA6, MA10 và trạng thái của bài: "Xác nhận tăng" (giá > MA6 > MA10),
  "Xác nhận giảm" (giá < MA6 < MA10), còn lại "Chưa xác nhận"; kèm tuần bắt đầu trạng thái và kết quả đã đo của Kiểm chứng quy tắc (cổ phiếu).
- Chỉ trung bình đơn giản trên giá đóng cửa đã xong: phiên và tuần đang chạy chưa tính. Tuần xong khi hết phiên thứ Sáu. Thiếu nến thì ghi "chưa đủ", không vẽ.
- Mặc định hiện, nút Ẩn nhớ trên trình duyệt. Chỉ cho chỉ số và cổ phiếu, không cho các dòng Vĩ mô, khung giờ và khung tháng. Không phải tín hiệu mua bán.

`domain/moving_averages.py`, `GET /internal/trend/averages/{mã}/{1D|1W}`, `components/average-lines.tsx`.

## Làm điều kiện của Luận điểm đầu tư (chủ sở hữu yêu cầu 27/12/2026)
- Một loại, không có tham số: "Tuần xác nhận giảm (giá < MA6 < MA10)", quy tắc có kết quả rõ ở cả 20 và 60 phiên trong Kiểm chứng quy tắc (trung bình kém VN-Index 0,9 và 2,2 điểm phần trăm so với thường).
- Chỉ tính tuần đã xong và lần chuyển sang giảm có phiên cuối tuần từ ngày đặt trở đi; mã đang giảm sẵn thì chờ lần kế tiếp và dòng điều kiện nói rõ. Đọc kho giá dài hạn, kiểm ở lượt 20:00.
- Tuần nghỉ lễ thứ Sáu chỉ được coi là xong khi có phiên của tuần sau. Tin Telegram kèm lịch sử của chính mã như các điều kiện khác.

`domain/thesis.py` (`_week_down`), `services/theses.py`.
