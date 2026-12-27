# Trạng thái MACD theo bài, trên biểu đồ Xu hướng (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 3/4 từ DHE Phân tích kỹ thuật trung cấp, Bài 04.

- Khung Ngày và Tuần của biểu đồ có dòng "MACD theo bài": tên trường hợp ở khung ngày và tuần (tăng rất mạnh, giảm điều chỉnh, tăng hồi, giảm rất mạnh). Mở ra thấy hai đường ở đâu, từ ngày nào,
  số nhịp tăng tuần đã có trong nhịp tăng tháng đang chạy, và kết quả đã đo của trường hợp ngày (Kiểm chứng quy tắc), gồm tỷ lệ giá cao hơn.
- Nhịp tăng: MACD ở trên Signal. Chỉ tính phiên, tuần, tháng đã xong. Nhịp tháng đã chạy từ trước khi có dữ liệu thì không đếm. Số đo nhịp tuần trong nhịp tháng là số cố định, đo 27/12/2026
  trên VN100 từ 2016: 294 nhịp đã xong, 113 có 0 đến 1 nhịp tuần, 104 có 2 đến 3, 77 có từ 4.
- Cột MACD đậm khi đang xa dần mức 0 hoặc vừa đổi phía, nhạt khi yếu dần, cả ở màu xanh đỏ và trắng đen.
- Chỉ cho chỉ số và cổ phiếu. Tên trường hợp là cách gọi của bài, không phải tín hiệu mua bán.

`domain/macd_state.py`, `GET /internal/trend/macd/{mã}`, `components/macd-state.tsx`, `histAlpha` trong `trend-board.tsx`.
