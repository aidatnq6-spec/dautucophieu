# Gom chữ quanh biểu đồ Xu hướng vào một nút (chủ sở hữu duyệt 28/12/2026)

- Trước đây sáu khối chữ đứng giữa thanh công cụ và nến. Nay biểu đồ đứng ngay sau công cụ vẽ, nút Kênh và Màu nến; các dòng trạng thái (Key Level, MACD, RSI, Đường trung bình, Phân kỳ MACD tuần, Kênh Donchian, Nến bản lề,
  Nhịp chỉnh, Phân kỳ RSI, Đỉnh đáy) nằm dưới biểu đồ, giữ mốc giá, nút Hiện/Ẩn và Đặt cảnh báo.
- Mọi đoạn "Đã đo" và cách tính của các khối đang hiện nằm trong một nút "Số đo và cách tính", mặc định đóng, mỗi khối một tiêu đề, giữ nguyên câu và số. Khối đang ẩn hoặc không có gì để nói thì không có tiêu đề. Bảng giá đưa RSI
  về từng mốc, kèm cách đọc bảng, vẫn mở ở dòng RSI.
- Mỗi trạng thái có số đo giữ lại một kết luận ngắn "Đã đo: …" (kém hơn, tốt hơn, không khác thường; ghi "ngược với bài" khi đúng vậy; chỉ số ghi chưa đo), để trạng thái không bị đọc thành lời khuyên. Quy tắc tính lại mỗi tháng thì
  kết luận ngắn lấy từ kết quả tháng đó.
- Khối Đáy nhịp và kênh tăng (tab Tham khảo) và Kiểm tra trước khi mua không đổi.

## Mỗi phần một dòng dưới biểu đồ Ngày (chủ sở hữu duyệt 28/12/2026)
- Đo trên 20 mã theo dõi, dữ liệu thật: phần chữ cao đứng giữa 643 điểm ảnh trên máy tính, 1.095 trên điện thoại (dài nhất 962 và 1.456); 16 mã không có phân kỳ nào vẫn hiện hai dòng.
- Đường trung bình, Phân kỳ, Nhịp chỉnh, Nhịp giảm từ đỉnh, Đỉnh đáy mỗi phần một dòng tóm tắt kèm "Đã đo", bấm mở đủ câu chữ, ngày và nút Đặt cảnh báo, như MACD và RSI theo bài.
- Phân kỳ MACD và RSI gộp một dòng; cùng cặp đỉnh, đáy nên mốc Confirm và nút cảnh báo chỉ hiện một lần. Đỉnh và đáy cùng có thì kể riêng.
- Nút Hiện, Ẩn của Đường trung bình, Phân kỳ MACD, Phân kỳ RSI, Đỉnh đáy gom về hàng "Vẽ trên biểu đồ" ngay dưới biểu đồ, nhớ lựa chọn như trước; tắt thì hình và dòng chữ cùng ẩn.
- Biểu đồ Tuần dùng chung Đường trung bình và Phân kỳ nên đổi theo.

- Đo lại đúng 20 mã đó sau khi làm: đứng giữa 251 điểm ảnh trên máy tính (19 mã, một mã đo lúc trang chưa tải xong nên bỏ), 482 trên điện thoại; dài nhất 272 và 600.

`components/chart-line.tsx`.

"Đã đo" của Nhịp giảm từ đỉnh rút còn một câu (chủ sở hữu duyệt 28/12/2026): "RSI tháng dưới 60: 42% số đỉnh giảm thêm từ 20% trong 250 phiên". Số đỉnh và mức "một nửa giảm thêm từ" xem trong bảng Số đo. Kiểm tra trước khi mua dùng chung câu này.

## Kênh Donchian và Nến bản lề dưới biểu đồ Tuần (chủ sở hữu duyệt 28/12/2026)
- Đo trên cùng 20 mã: phần chữ cao đứng giữa 387 điểm ảnh trên máy tính, 663 trên điện thoại (dài nhất 415 và 751); 19 mã không có nến bản lề.
- Mỗi khối một dòng như các phần khác: Kênh Donchian nêu cạnh dưới, cạnh trên, hẹp hay rộng, và tuần gần nhất đóng cửa ngoài kênh; Nến bản lề nêu vùng giá và số tuần hoặc tuần thoát ra, không có thì ghi "không có". Bấm mở đủ câu chữ; "Đã đo" vẫn ở ngoài.
- Hai nút Hiện, Ẩn chuyển lên hàng "Vẽ trên biểu đồ", nhớ lựa chọn cũ; tắt thì hình và dòng chữ cùng ẩn.
- Kiểm tra trước khi mua vẫn dùng câu đầy đủ của nến bản lề.
- Đo lại đúng 20 mã đó sau khi làm: đứng giữa 225 điểm ảnh trên máy tính, 447 trên điện thoại; dài nhất 246 và 532.

## Tab Đã đo được (chủ sở hữu duyệt 28/12/2026)
- Năm khối (Quy tắc có kết quả rõ, Phá đỉnh thủng đáy, Mã đang đi ngang, Phân kỳ MACD tuần, Thử lại đáy) mỗi khối một nút "Số đo và cách tính" riêng ở cuối khối, mặc định đóng, giữ nguyên các đoạn số đo.
- Trên bảng còn một kết luận ngắn "Đã đo: …"; ở Phá đỉnh, thủng đáy mỗi nhóm một dòng lấy từ kết quả Kiểm chứng tháng đó, nhóm chỉ râu nến xuống dưới đáy ghi "chưa đo".
- Ngày của số, số mã xét và các mã thiếu giá, thiếu nến vẫn hiện ngoài nút.
- Danh sách quy tắc khớp từ nửa số mã trở lên thu gọn còn một dòng, bấm mới mở.

`components/chart-notes.tsx`, `components/trend-board.tsx`, hàm `…Notes` trong tệp của từng khối.

## Tab Tham khảo (chủ sở hữu duyệt 28/12/2026)
- MACD, RSI theo khung: đầu tab còn một kết luận ngắn "Đã đo: …"; đoạn số đo dài nằm trong nút "Số đo và cách tính" sau các thẻ. Ngày của bảng, chú thích màu và lý do thiếu dữ liệu trên từng thẻ vẫn hiện.
- Đáy nhịp và kênh tăng: số đo Key Level và luật vẽ kênh vào một nút "Số đo và cách tính" ở cuối khối; dòng Key Level giữ kết luận ngắn khi có số đo. Nến chưa kết thúc, ghi chú nguồn và câu "không phải tín hiệu mua bán" vẫn hiện.
