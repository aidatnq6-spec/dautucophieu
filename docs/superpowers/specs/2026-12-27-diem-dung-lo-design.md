# Điểm dừng lỗ trong Kiểm tra trước khi mua (27/12/2026)

Bước 4 của Bài 04 (DHE, Phân tích kỹ thuật trung cấp), chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bài đặt điểm dừng lỗ ở đáy nến tín hiệu
hoặc đáy cũ. Phần mềm chỉ nêu mức và số tiền, không đặt lệnh, không khuyên cắt hay giữ.

## Luật (`domain/stop_levels.py`)
- Giá gốc: giá đóng cửa mới nhất trong kho giá dài hạn (đã điều chỉnh, nghìn đồng).
- **Đáy nến**: thấp nhất của phiên đó, lấy theo tỷ lệ với giá đóng cửa cùng phiên trong kho giá ngày, nên kho giá ngày ở thang cũ không làm lệch.
  Không có nến của đúng phiên đó, hoặc phiên đóng cửa đúng mức thấp nhất, thì ghi rõ, không thay bằng số khác.
- **Đáy cũ**: đáy (đảo chiều từ 10%, `domain/swings.py`) mới nhất còn dưới giá, trong 250 phiên. Không có thì ghi không có.
- **Đỉnh cũ vừa vượt** (thêm 29/12/2026, Elliott Bài 07, chủ sở hữu duyệt): đỉnh mới nhất mà đáy ngay sau nó cao hơn đáy trước, đã có phiên đóng cửa vượt
  trong 20 phiên gần nhất, từ đó chưa đóng cửa dưới đáy ấy và giá vẫn trên đỉnh. Không có thì không hiện dòng này.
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

### Đỉnh cũ vừa vượt (cố định, 29/12/2026)
972 lần mua đúng phiên đóng cửa vượt đỉnh cũ (đảo chiều 10%), giữ tối đa 60 phiên, chỉ bán được từ phiên thứ ba (T+2):

| Dừng lỗ | Lời trung bình | 5% xấu nhất | Bị cắt | Bị cắt nhưng sau 60 phiên giá vẫn trên giá mua |
|---|---|---|---|---|
| Không cắt | 6,4% | −27,8% | | |
| Dưới đáy nến | 5,2% | −10,7% | 69% | 21% |
| Dưới đỉnh cũ (cách giá 1,7%, mức đứng giữa) | 5,0% | −8,7% | 76% | 27% |
| Dưới đáy cũ (cách giá 15,4%) | 5,7% | −20,7% | 29% | 4% |

Đảo chiều 7% (1.643 lần), 12% (719 lần) cùng bức tranh. Khối lượng phiên vượt lớn hơn mọi phiên của nhịp tăng trước (320 lần) hay không: 77% và 76% bị cắt dưới đỉnh cũ.
Bài nói đúng là đặt dưới đỉnh cũ dễ bị cắt oan; bài không nói mức lỗ mỗi lần cắt lớn hơn hẳn.

Giới hạn: danh sách VN100 hiện nay nên bỏ sót mã đã rời rổ; chưa trừ phí; phép đo cho bán cả trong hai phiên đầu, thực tế T+2 chưa cho bán.

## Nới dừng lỗ (Elliott, Bài 18, chủ sở hữu chọn 30/12/2026, `feat/khong-noi-dung-lo`)
- Bài: không tự ý kéo xa hay hủy mức dừng lỗ. Số đo hiện ở phần mở ra của Điểm dừng lỗ, và ở Kế hoạch lúc mua trong Nhật ký khi giá đã đóng cửa dưới mức. Chỉ nêu số, không khuyên bán, không nhắc Telegram.
- Cách đo: VN100 hiện nay từ 2016, cứ 20 phiên một lần mua, mức ở đáy cũ gần nhất đã biết (đảo chiều 10%, cách giá 3% đến 20%): 6.366 lần, 3.204 lần đóng cửa dưới mức trong 120 phiên.
- Nới mức xa thêm một khoảng bằng mức chịu lỗ ban đầu: 38% về lại giá mua trước (3.091 lần chưa vượt luôn mức mới và đã ngã ngũ); giá xáo trộn theo khối 5 phiên 49%.

| Từ giá mua | Xấu nhất 10% | 25% | Giữa | 75% |
|---|---|---|---|---|
| Bán ngay phiên thủng | −18,6% | −15,2% | −11,5% | −8,2% |
| Giữ thêm 60 phiên | −29,3% | −19,3% | −9,4% | +0,7% |
| Mức thấp nhất trong 60 phiên đó | −40,2% | −29,9% | −21,4% | −15,1% |

- Sau phiên thủng, giá không kém ngày thường rõ (−0,9 và −0,3 điểm % sau 20 và 60 phiên, đã trừ VN-Index): lý do để không nới là rủi ro lỗ sâu, không phải mức lời trung bình. Chưa trừ phí.
