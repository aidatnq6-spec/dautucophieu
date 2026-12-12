# Số vĩ mô mới trong Nhắc vĩ mô (12/12/2026)

Chủ sở hữu muốn được báo qua Telegram khi CPI hoặc chuỗi World Bank có số của kỳ mới, thay vì tự mở trang Vĩ mô để xem;
chủ sở hữu giao cách làm cho người viết ("làm luôn theo cách bạn thấy hợp lý"). Các mục dưới đây là lựa chọn của người viết,
chủ sở hữu có thể đổi.

## Cách làm đã cân nhắc
- **Thêm phần "Số vĩ mô mới" vào bước `macro-alerts` (chọn).** Bước này đã chạy ngay sau mỗi lượt cập nhật vĩ mô (08:30, 15:30,
  20:00), gộp các phần thành một tin, mỗi phần giữ trạng thái riêng, tin không gửi được thì lượt sau gửi lại.
- Đưa vào bản tin 15:30: bản tin gửi một lần và không sửa, số về lúc 20:00 phải đợi đến hôm sau; bỏ.
- Bước và tin Telegram riêng: thêm một tin mỗi lượt và lặp lại cơ chế đã có; bỏ.

## Chuỗi được báo
- Chỉ báo trong `config/macro-indicators.json` có `period` là `month` (CPI, PMI Việt Nam và Mỹ, M2, cán cân thương mại, FDI, bán lẻ,
  đầu tư công) cùng CPI và CPI lõi của Mỹ (FRED, theo tháng).
- Bốn chuỗi World Bank (Global Economic Monitor): CPI Việt Nam, sản xuất công nghiệp, tỷ giá USD/VND bình quân tháng, xuất khẩu.
- Không báo chuỗi theo ngày hay theo phiên (lãi suất, tỷ giá, hàng hóa): chúng đổi mỗi lượt, đã có đèn tín hiệu và nhắc thanh khoản.
- Không báo chuỗi trong danh sách đã ngừng (`retired`).

## Khi nào báo
- So **ngày của kỳ mới nhất** trong kho với kỳ đã ghi ở `data/macro/_new_figures.json` (không dùng thời điểm lấy: lượt nào cũng ghi
  lại thời điểm lấy cho cả số cũ).
- Kỳ mới nhất muộn hơn kỳ đã ghi thì báo một dòng: tên chỉ báo, kỳ (tháng mm/yyyy), số, và số kỳ liền trước trong kho kèm kỳ của nó.
  Kỳ trước không có trong kho thì chỉ ghi số mới. Nhảy nhiều kỳ một lúc thì chỉ báo kỳ mới nhất.
- Số do chủ sở hữu nhập tay (`entry` là `manual`) không báo: chủ sở hữu đã biết; kỳ vẫn được ghi.
- Số cũ bị sửa lại, hay một kỳ cũ được bổ sung, không báo (World Bank hay sửa số cũ).
- Lượt đầu (chưa có tệp trạng thái) và chuỗi lần đầu xuất hiện chỉ ghi kỳ, không gửi.
- Số giữ như trong kho, chỉ làm tròn tối đa 2 chữ số thập phân khi hiển thị; không tính thay đổi nào khác ngoài việc đặt hai số cạnh nhau.

## Telegram
- Phần thứ ba của tin Nhắc vĩ mô, tiêu đề "SỐ VĨ MÔ MỚI", sau đèn tín hiệu và thanh khoản; vẫn một dòng "không phải khuyến nghị".
- Tin không gửi được thì kỳ của các chuỗi vừa báo giữ nguyên để lượt sau gửi lại; chỉ gửi khi đã bật gửi theo lịch, như các nhắc khác.

## Không làm
- Không đổi điều kiện của đèn tín hiệu hay nhắc thanh khoản và tỷ giá.
- Không báo GDP (kho riêng `vn-gdp.json`, theo năm) ở bước này.
