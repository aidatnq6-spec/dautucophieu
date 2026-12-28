# Bố cục trang Xu hướng và Kiểm tra trước khi mua (28/12/2026)

Hai chỗ này nhận nhiều khối mới ngày 27/12/2026. Chủ sở hữu yêu cầu rà lại: phần đã đo được lên đầu, phần còn lại thu gọn. Bố cục dưới đây được chủ sở hữu duyệt ngày 28/12/2026.

## Mục tiêu và giới hạn
- Mở ra là thấy phần có số đo rõ; không phải đọc cùng một ý nhiều lần.
- Không bỏ khối nào; không đổi cách tính, ngưỡng, số đo hay tin Telegram; máy chủ giữ nguyên. Vẫn không khuyên mua bán, không chặn lệnh.

## Các cách đã cân nhắc
- Chỉ đổi thứ tự và thu gọn trong một trang: ít việc, nhưng Xu hướng vẫn dài 8 khối.
- Chia tab như Vĩ mô, Mùa báo cáo (đã chọn). Đổi lại, biểu đồ cách một lần bấm.

## Xu hướng (`lib/trend-tabs.ts`)
- **Đã đo được** (mở đầu): Mã theo dõi theo các quy tắc có kết quả rõ, Phá đỉnh thủng đáy, Mã đang đi ngang, Thử lại đáy khối lượng thấp.
- **Tra một mã**: Bảng giá và biểu đồ, Sáu bước trước khi mua.
- **Tham khảo**: MACD, RSI theo khung; Đáy nhịp và kênh tăng. Đầu tab nói rõ phần nào chưa đo, phần nào đo chưa thấy khác ngày thường. RSI đã đo ngày 28/12/2026 (`2026-12-27-kiem-chung-quy-tac-design.md`, mục Thêm RSI ngày) và bảng ở lại tab này.
- Bấm vào mã ở các bảng của Đã đo được thì mở biểu đồ của mã đó ở Tra một mã (chủ sở hữu yêu cầu 28/12/2026): khung Tuần từ bảng phân kỳ MACD tuần, khung Ngày từ các bảng khác. Địa chỉ `/trend?ma=…&khung=…#bieu-do` giữ mã nên mở được ở thẻ mới;
  nút Quay lại trở về bảng (`chart-link.tsx`, `lib/chart-pick.ts`).
- Tab Tất cả đứng cuối, như các trang khác. Khối đã mở thì giữ nguyên khi đổi tab, nên điều đang gõ không mất.

## Kiểm tra trước khi mua (`buy-check.tsx`, `buy-signs.tsx`)
1. **Cảnh báo**: tỷ trọng mã và ngành, mua bình quân giá xuống, mã đi sát nhau, tháp tài sản, tăng nhanh 3 tháng. Chỉ các mục này làm khung đổi sang màu cảnh báo.
2. **Dấu hiệu đã đo**: bốn dấu hiệu xấu; đi ngang và nến bản lề chỉ hiện khi có; quy tắc xấu riêng của mã. Quy tắc đã nói ở dòng trên thì chỉ đếm, không kể lại; tổng vẫn tính đủ vì mức 5 quy tắc được đo trên tổng.
   Quy tắc tốt riêng thu gọn. Số đo nằm sau nút "Số đo".
3. **Lệnh này**: Điểm dừng lỗ, Khối lượng theo mức chịu lỗ, Tỷ lệ lời/lỗ, lưu kế hoạch.
4. **Thị trường và định giá**: hai câu hỏi trước khi mua.
5. **Xem thêm** (thu gọn): Dư địa giá và Nguy cơ thủng đáy, Sáu bước (không lặp phần đã nói ở mục 2), phiên bùng nổ, xa MA10 tuần. Có phiên bùng nổ hoặc xa MA10 tuần thì tên nút nêu ra.

- "Phiên bùng nổ" và "xa MA10 tuần" không còn là cảnh báo: số đo không thấy giá sau đó kém ngày thường. "Dư địa hẹp" và "sát đáy cũ" nằm trong bốn dấu hiệu; khi chưa đọc được bốn dấu hiệu thì hai câu này hiện thay ở mục 2.
- Khung không còn màu xanh khi không có cảnh báo: màu xanh cạnh 4/4 dấu hiệu xấu sẽ gây hiểu lầm.
- Thẻ Sáu bước ở trang Xu hướng giữ nguyên đủ nội dung.
