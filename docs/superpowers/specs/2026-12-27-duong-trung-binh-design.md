# Đường trung bình trên biểu đồ Xu hướng (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 2/5 từ DHE Phân tích kỹ thuật trung cấp, Bài 03.

- Khung Ngày: MA20, MA50, MA200, khoảng cách của giá đóng cửa tới từng đường, và lần gần nhất MA50 cắt MA200. Khung Tuần: MA6, MA10 và trạng thái của bài: "Xác nhận tăng" (giá > MA6 > MA10),
  "Xác nhận giảm" (giá < MA6 < MA10), còn lại "Chưa xác nhận"; kèm tuần bắt đầu trạng thái và kết quả đã đo của Kiểm chứng quy tắc (cổ phiếu).
- Chỉ trung bình đơn giản trên giá đóng cửa đã xong: phiên và tuần đang chạy chưa tính. Tuần xong khi hết phiên thứ Sáu. Thiếu nến thì ghi "chưa đủ", không vẽ.
- Mặc định hiện, nút Ẩn nhớ trên trình duyệt. Chỉ cho chỉ số và cổ phiếu, không cho các dòng Vĩ mô, khung giờ và khung tháng. Không phải tín hiệu mua bán.

`domain/moving_averages.py`, `GET /internal/trend/averages/{mã}/{1D|1W}`, `components/average-lines.tsx`.
