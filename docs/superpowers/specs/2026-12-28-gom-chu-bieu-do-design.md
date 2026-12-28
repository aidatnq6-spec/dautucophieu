# Gom chữ quanh biểu đồ Xu hướng vào một nút (chủ sở hữu duyệt 28/12/2026)

- Trước đây sáu khối chữ đứng giữa thanh công cụ và nến. Nay biểu đồ đứng ngay sau công cụ vẽ, nút Kênh và Màu nến; các dòng trạng thái (Key Level, MACD, RSI, Đường trung bình, Phân kỳ MACD tuần, Kênh Donchian, Nến bản lề,
  Nhịp chỉnh, Phân kỳ RSI, Đỉnh đáy) nằm dưới biểu đồ, giữ mốc giá, nút Hiện/Ẩn và Đặt cảnh báo.
- Mọi đoạn "Đã đo" và cách tính của các khối đang hiện nằm trong một nút "Số đo và cách tính", mặc định đóng, mỗi khối một tiêu đề, giữ nguyên câu và số. Khối đang ẩn hoặc không có gì để nói thì không có tiêu đề. Bảng giá đưa RSI
  về từng mốc, kèm cách đọc bảng, vẫn mở ở dòng RSI.
- Mỗi trạng thái có số đo giữ lại một kết luận ngắn "Đã đo: …" (kém hơn, tốt hơn, không khác thường; ghi "ngược với bài" khi đúng vậy; chỉ số ghi chưa đo), để trạng thái không bị đọc thành lời khuyên. Quy tắc tính lại mỗi tháng thì
  kết luận ngắn lấy từ kết quả tháng đó.
- Khối Đáy nhịp và kênh tăng (tab Tham khảo) và Kiểm tra trước khi mua không đổi.

`components/chart-notes.tsx`, `components/trend-board.tsx`, hàm `…Notes` trong tệp của từng khối.
