# Điểm dừng lỗ trong Kiểm tra trước khi mua (27/12/2026)

Bước 4 của Bài 04 (DHE, Phân tích kỹ thuật trung cấp), chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bài đặt điểm dừng lỗ ở đáy nến tín hiệu
hoặc đáy cũ. Phần mềm chỉ nêu mức và số tiền, không đặt lệnh, không khuyên cắt hay giữ.

## Luật (`domain/stop_levels.py`)
- Giá gốc: giá đóng cửa mới nhất trong kho giá dài hạn (đã điều chỉnh, nghìn đồng).
- **Đáy nến**: thấp nhất của phiên đó, lấy theo tỷ lệ với giá đóng cửa cùng phiên trong kho giá ngày, nên kho giá ngày ở thang cũ không làm lệch.
  Không có nến của đúng phiên đó, hoặc phiên đóng cửa đúng mức thấp nhất, thì ghi rõ, không thay bằng số khác.
- **Đáy cũ**: đáy (đảo chiều từ 10%, `domain/swings.py`) mới nhất còn dưới giá, trong 250 phiên. Không có thì ghi không có.
- Số tiền lỗ = số tiền mua × khoảng cách tới mức, nếu mua quanh giá đóng cửa mới nhất; chưa gồm phí, thuế.

## Giao diện
- `components/stop-levels.tsx` trong khung Kiểm tra trước khi mua. Nút "Giữ mức này cho luận điểm" lưu mức trong trình duyệt (`thesis-stop-<MÃ>`);
  form Luận điểm đầu tư của mã đó có nút thêm điều kiện "Giá đóng cửa dưới mức" với đúng mức ấy, dùng xong thì xóa. Chủ sở hữu vẫn phải tự bấm lưu.
- Ghi rõ cổ phiếu về sau T+2 nên hai phiên đầu chưa bán được.

## Kết quả đã đo (cố định, 27/12/2026)
VN100 hiện nay, từ 2016, cứ 20 phiên lấy một phiên bất kỳ, giá trị giao dịch bình quân 20 phiên từ 10 tỷ; giữ 60 phiên hoặc ra ở giá đóng cửa đầu tiên dưới mức.

| | Số lần | Lời trung bình | 5% xấu nhất | Bị cắt | Bị cắt nhưng sau 60 phiên giá vẫn trên giá mua |
|---|---|---|---|---|---|
| Không cắt | 8.979 | 4,4% | −24,2% | | |
| Cắt ở đáy nến | 8.979 | 2,1% | −7,0% | 82% | 35% |
| Cắt ở đáy cũ (cách giá 15%, mức đứng giữa) | 8.782 | 4,0% | −19,5% | 29% | 6% |

Giới hạn: danh sách VN100 hiện nay nên bỏ sót mã đã rời rổ; chưa trừ phí; phép đo cho bán cả trong hai phiên đầu, thực tế T+2 chưa cho bán.
