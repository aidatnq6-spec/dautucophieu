# Lượt xem hằng tháng

Chủ sở hữu chọn 26/12/2026: gom các công cụ của My Portfolio (6 buổi) vào một trang làm mỗi tháng một lần, chỉ hiện việc cần xem. Trang `/review`, menu Tài sản; `/monthly` vẫn là bản tổng kết để in.

- Chín dòng, mỗi dòng gọi đúng dịch vụ của trang gốc (`services/monthly_check.py`), không tính lại theo cách khác: vùng VN-Index, sổ rủi ro, mức giảm cả danh mục, hai mức giá từng mã, mã chạm định giá, mua bán khi đi ngang, tám bước, chiến lược đã chọn, tỷ trọng hàng quý.
- Bốn trạng thái: cần xem (hiện đầy đủ), chưa đọc được, chưa đặt và đang ổn (gập lại). Một mục hỏng không che các mục khác.
- "Đã xem" giữ trong tháng và gắn với đúng điều đã thấy; điều đó đổi thì tự bỏ. "Xong lượt" lưu ghi chú và các việc còn để lại, giữ 36 tháng (`settings/monthly_check`).
- Việc cần xem ở Tổng quan (luận điểm, tiết kiệm, báo cáo mới) không lặp lại ở đây, chỉ có liên kết. Riêng phiếu tỷ trọng quý có ở cả hai.
- Nhắc Telegram (`month_remind_run`, chủ sở hữu chọn 26/12/2026): một tin ở lượt chạy đầu tiên của tháng (ngày 1 đến 10), trong Việc tài chính hôm nay: số việc cần xem và tên mục, mục chưa đặt, việc lượt trước để lại; không ghi số tiền. Tháng đã khép thì không nhắc. Tháng liền trước đã được nhắc hoặc đã có đánh dấu mà chưa bấm Xong lượt thì thêm một dòng "Lượt tháng … chưa khép" (27/12/2026). Không gửi AI, không khuyến nghị, không đặt lệnh.
