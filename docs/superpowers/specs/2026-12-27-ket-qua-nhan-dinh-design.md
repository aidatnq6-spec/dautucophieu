# Các Nhận định và giá sau đó (27/12/2026)

Chủ sở hữu chọn ngày 27/12/2026: so các Nhận định đã lưu từ thẻ Sáu bước trước khi mua với giá sau đó.

## Cách tính (`domain/view_results.py`, trong `/internal/journal`)
- Mốc đầu là phiên của nhận định (`steps.on`), giá đóng cửa đã điều chỉnh đọc lại từ kho dài hạn lúc xem, nên cổ tức và chia tách không làm lệch.
- Sau 20, 60 phiên và đến phiên mới nhất: thay đổi giá, và phần hơn kém VN-Index trong cùng số ngày. Chưa đủ phiên thì chưa có số; thiếu giá hoặc thiếu VN-Index thì nói rõ lý do.
- Mỗi mục Nhận định trong Nhật ký có một dòng; khối "Các Nhận định và giá sau đó" gộp theo kết luận đã ghi, chỉ hiện khi có nhận định.
- Từ 10 kết quả của cùng một kết luận mới nêu số giữa và số lần hơn VN-Index.

## Không làm
- Không chấm đúng, sai từng nhận định: một lần đúng hay sai phần lớn là do thị trường chung.
- Không gửi gì ra ngoài: dữ liệu cá nhân chỉ ở kho của chủ sở hữu.
