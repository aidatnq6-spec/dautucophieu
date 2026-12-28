# Dư địa giá trong Kiểm tra trước khi mua (27/12/2026)

Bước 1 của Bài 05 (DHE, Phân tích kỹ thuật trung cấp), chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bài học: không giao dịch khi đỉnh cũ và đáy cũ
cách nhau dưới 15–20%, và không mua ngay sát ngưỡng. Phần mềm chỉ nhắc, không chặn lệnh.

## Luật (`domain/price_room.py`)
- Trong 12 đỉnh, đáy gần nhất (đảo chiều từ 10%, `domain/swings.py`): đỉnh thấp nhất còn trên giá, đáy cao nhất còn dưới giá, theo giá đóng cửa mới nhất của
  kho giá dài hạn. Đây là mức gần nhất theo giá; "Đáy cũ" của Điểm dừng lỗ là đáy mới nhất theo thời gian, nên hai mức có thể khác nhau.
- Dư địa = đỉnh / đáy − 1. Dưới 15%: cảnh báo `narrow_room`. Giá cao hơn đáy cũ không quá 3%: cảnh báo `near_low`. Thiếu một phía thì ghi không có, không tính dư địa.
- Sát đỉnh cũ không cảnh báo, vì số đo không khác ngày thường.

## Kết quả đã đo (cố định, 27/12/2026)
VN100 hiện nay, từ 2016, cứ 20 phiên lấy một phiên; chênh lệch so với VN-Index, so với ngày thường cùng thời gian (`rule_checks.block_test`).

| | Số lần (60 phiên) | Sau 20 phiên | Sau 60 phiên | Dời mốc cắt đợt 10 cách: số cách thấy rõ (20 / 60 phiên) | Từ giữa 2021 |
|---|---|---|---|---|---|
| Dư địa dưới 15% | 3.068 | −0,40 đến −0,43 | −1,24 đến −1,40 | 7 / 10 | cùng chiều, không rõ |
| Sát đáy cũ (3%) | 1.359 | −1,01 đến −1,08 | −1,74 đến −2,20 | 10 / 10 | cùng chiều, không rõ |
| Sát đỉnh cũ (3%) | 1.594 | −0,06 đến −0,12 | −0,21 đến +0,28 | 0 / 0 | không rõ |

Giới hạn: VN100 hiện nay bỏ sót mã đã rời rổ. Nhiều quy tắc được thử cùng lúc nên một vài kết quả rõ có thể do ngẫu nhiên.

**Từ 28/12/2026** (khối nằm trong Xem thêm; dư địa hẹp và sát đáy cũ thuộc bốn dấu hiệu xấu, không còn là cảnh báo): xem `2026-12-28-bo-cuc-xu-huong-design.md`.
