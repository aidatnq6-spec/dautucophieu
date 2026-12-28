# Gom chữ quanh biểu đồ Xu hướng vào một nút (chủ sở hữu duyệt 28/12/2026)

- Trước đây sáu khối chữ đứng giữa thanh công cụ và nến. Nay biểu đồ đứng ngay sau công cụ vẽ, nút Kênh và Màu nến; các dòng trạng thái (Key Level, MACD, RSI, Đường trung bình, Phân kỳ MACD tuần, Kênh Donchian, Nến bản lề,
  Nhịp chỉnh, Phân kỳ RSI, Đỉnh đáy) nằm dưới biểu đồ, giữ mốc giá, nút Hiện/Ẩn và Đặt cảnh báo.
- Mọi đoạn "Đã đo" và cách tính của các khối đang hiện nằm trong một nút "Số đo và cách tính", mặc định đóng, mỗi khối một tiêu đề, giữ nguyên câu và số. Khối đang ẩn hoặc không có gì để nói thì không có tiêu đề. Bảng giá đưa RSI
  về từng mốc, kèm cách đọc bảng, vẫn mở ở dòng RSI.
- Mỗi trạng thái có số đo giữ lại một kết luận ngắn "Đã đo: …" (kém hơn, tốt hơn, không khác thường; ghi "ngược với bài" khi đúng vậy; chỉ số ghi chưa đo), để trạng thái không bị đọc thành lời khuyên. Quy tắc tính lại mỗi tháng thì
  kết luận ngắn lấy từ kết quả tháng đó.
- Khối Đáy nhịp và kênh tăng (tab Tham khảo) và Kiểm tra trước khi mua không đổi.

## Tab Đã đo được (chủ sở hữu duyệt 28/12/2026)
- Năm khối (Quy tắc có kết quả rõ, Phá đỉnh thủng đáy, Mã đang đi ngang, Phân kỳ MACD tuần, Thử lại đáy) mỗi khối một nút "Số đo và cách tính" riêng ở cuối khối, mặc định đóng, giữ nguyên các đoạn số đo.
- Trên bảng còn một kết luận ngắn "Đã đo: …"; ở Phá đỉnh, thủng đáy mỗi nhóm một dòng lấy từ kết quả Kiểm chứng tháng đó, nhóm chỉ râu nến xuống dưới đáy ghi "chưa đo".
- Ngày của số, số mã xét và các mã thiếu giá, thiếu nến vẫn hiện ngoài nút.
- Danh sách quy tắc khớp từ nửa số mã trở lên thu gọn còn một dòng, bấm mới mở.

`components/chart-notes.tsx`, `components/trend-board.tsx`, hàm `…Notes` trong tệp của từng khối.

## Tab Tham khảo (chủ sở hữu duyệt 28/12/2026)
- MACD, RSI theo khung: đầu tab còn một kết luận ngắn "Đã đo: …"; đoạn số đo dài nằm trong nút "Số đo và cách tính" sau các thẻ. Ngày của bảng, chú thích màu và lý do thiếu dữ liệu trên từng thẻ vẫn hiện.
- Đáy nhịp và kênh tăng: số đo Key Level và luật vẽ kênh vào một nút "Số đo và cách tính" ở cuối khối; dòng Key Level giữ kết luận ngắn khi có số đo. Nến chưa kết thúc, ghi chú nguồn và câu "không phải tín hiệu mua bán" vẫn hiện.
