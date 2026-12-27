# Kế hoạch lúc mua (27/12/2026)

Chủ sở hữu yêu cầu ngày 27/12/2026: lưu mức cắt lỗ và tỷ lệ lời/lỗ vào giao dịch, để sau này so kế hoạch với kết quả thật.

## Ghi
- Trong Khối lượng theo mức chịu lỗ, nút **Lưu mức này làm kế hoạch của lệnh** giữ mức dừng lỗ đang chọn và các mốc lời đang hiện. Không bấm thì không lưu: mức điền sẵn không phải là lựa chọn của chủ sở hữu.
- Khối Kế hoạch lưu cùng lệnh hiện dưới phần kiểm tra và giữ nguyên khi đổi số lượng hay giá. Lúc ghi, giá là giá đang nhập, mốc lời không cao hơn giá thì bỏ; mức dừng lỗ không thấp hơn giá thì chưa ghi được.
- Kế hoạch nằm trong mục Nhật ký của lệnh (`ledger_event_id`), không nằm trong Sổ giao dịch: mục Nhật ký không sửa, không xóa, và sửa lệnh trong sổ không làm đổi kế hoạch ban đầu.
- Lệnh đã vào sổ mà Nhật ký lưu lỗi thì báo rõ, không ghi lại lệnh.

## Theo dõi (`domain/trade_plan.py`, tính lúc xem)
- Tỷ lệ = (mốc lời − giá) ÷ (giá − dừng lỗ), tính lại từ các mức đã lưu.
- Từ kho giá dài hạn: phiên đầu tiên đóng cửa **dưới** mức dừng lỗ và phiên đầu tiên đóng cửa **từ** mốc lời trở lên, kể từ sau phiên làm mốc (phiên mới nhất trong kho lúc ghi).
- Kho giá được viết lại sau cổ tức, phát hành. Các mức vì vậy nhân với tỷ lệ giữa giá hiện lưu và giá lúc ghi của chính phiên làm mốc.
- Không có giá lúc ghi, hoặc kho không còn phiên làm mốc: ghi thiếu kèm lý do.
- Chỉ nêu việc đã xảy ra. Không nhắc bán, không gửi Telegram, không gửi cho AI. Chưa so với lệnh bán, vì một lần bán không ứng với riêng một lần mua.
