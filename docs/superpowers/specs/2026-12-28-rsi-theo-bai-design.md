# RSI theo bài, trên biểu đồ Xu hướng (chủ sở hữu duyệt 28/12/2026)

Bốn bước từ DHE Phân tích kỹ thuật cao cấp, Bài 01. Bài coi RSI 40–80 là vùng của xu hướng tăng (40 đỡ), 20–60 là vùng của xu hướng giảm (60 cản), từ 80 dừng mua, từ 20 dừng bán;
phân kỳ chỉ là cảnh báo, chờ giá đóng cửa thủng mốc Confirm.

## Số đo làm căn cứ (28/12/2026, VN100 từ 2016, trừ VN-Index, so với bình thường; xu hướng là MA50 so với MA200)

- RSI tuần trong 40–80: 93% số tuần tăng, 66% số tuần giảm. Trong 20–60: 95% số tuần giảm, 55% số tuần tăng.
- Xu hướng tăng, RSI tuần giảm chạm 45, 40, 35 rồi quay lên 5 điểm trước khi giảm thêm 5 điểm: 41% (762 lần), 50% (334), 57% (99). RSI ngày: 39%, 45%, 52%.
- RSI tuần về 37–43 rồi quay lên: 261 lần, −0,1 (20 phiên), +0,1 (60), không rõ. Dưới 37 rồi quay lên: 73 lần, −3,6 rõ ở 20 phiên.
- RSI ngày mất 40 trong xu hướng tăng: 3.667 lần, −0,8 rõ ở 20 phiên. RSI tuần mất 40: 282 lần, không rõ.
- RSI ngày từ 80: 171 lần, không rõ. Từ 20 trở xuống: 46 lần, chưa đủ.
- Phân kỳ ngày 351 lần, tuần 275 lần: không rõ. Thủng Confirm có phân kỳ không khác thủng Confirm không phân kỳ.
- Mốc riêng cho từng mã không giữ được qua hai nửa giai đoạn (tương quan −0,11), nên không làm.

Không làm: đếm sóng Elliott tự động, nhắc mua khi RSI về 40.

## Bước 1: khối "RSI theo bài" (tab Tra một mã, khung Ngày, Tuần, Tháng)

- RSI (14) của ngày, tuần, tháng đã xong, vùng theo bài, và MA50 so với MA200.
- Giá đóng cửa của kỳ kế tiếp đưa RSI về đúng 20, 40, 60, 80, kèm khoảng cách tới giá đóng cửa mới nhất: phép tính ngược công thức RSI, không phải dự báo. Không có giá dương nào thì "—".
  Cột Ngày của cổ phiếu: số ngoài biên độ ±7% in mờ.
- Số đo ở trên nằm ngay dưới bảng (số cố định). Chỉ cho chỉ số và cổ phiếu theo dõi.

`domain/rsi_zones.py`, `rsi_close` trong `market/indicators.py`, `GET /internal/trend/rsi/{mã}`, `components/rsi-zones.tsx`.

## Bước 2: mốc của bài trên khung RSI của biểu đồ

Khung Ngày và Tuần: MA50 trên MA200 thì vẽ mốc 80 và 40, dưới thì 60 và 20 (nét đứt, có nhãn); 70 và 30 còn lại là chấm mờ không nhãn. Chưa đủ 200 phiên, khung khác, hay hàng Vĩ mô thì vẫn
70 và 30 như trước. Chú thích dưới biểu đồ ghi mốc nào đang vẽ.
Khung RSI luôn ở thang 0 đến 100, mọi khung nến và mọi hàng, để mốc nào cũng thấy (chủ sở hữu duyệt 28/12/2026). `rsiLevels` trong `components/trend-board.tsx`.

## Bước 3: phân kỳ và giá Confirm (khung Ngày)

- Hai đỉnh gần nhau nhất của Đỉnh, đáy (đảo chiều 10%): đỉnh sau cao hơn mà RSI ngày (cao nhất trong 3 phiên quanh đỉnh, không đọc quá phiên biết đỉnh) thấp hơn từ 2 điểm. Hết theo dõi khi giá đóng cửa vượt đỉnh
  sau, có đỉnh mới, hoặc quá 120 phiên.
- Vẽ: nối hai đỉnh giá, nối hai đỉnh RSI trên khung RSI, đường đứt ở mốc Confirm (đáy giữa hai đỉnh) tới phiên thủng hoặc phiên cuối. Ẩn, hiện được.
- Chữ: chưa thủng thì có nút đặt cảnh báo giá ở mốc Confirm; đã thủng thì ghi ngày. Số đo nằm ngay dưới: riêng phân kỳ chưa phải lý do để bán.
- Chỉ phân kỳ ở đỉnh. Không có phân kỳ ở đáy, tam đoạn hay khung tuần.

`domain/divergence.py`, `divergence_now` trong `domain/rsi_zones.py`, `components/rsi-divergence.tsx`; nút cảnh báo dùng chung với Đỉnh, đáy (`useLevelAlert`).

## Bước 4: quy tắc của bài trong Kiểm chứng quy tắc kỹ thuật

- Chín quy tắc "Cao cấp, Bài 01" (`domain/lesson_rsi.py`): RSI tuần về quanh 40 rồi quay lên, RSI ngày và RSI tuần mất 40 (đều trong xu hướng tăng), RSI tuần lên quanh 60 rồi quay xuống (xu hướng giảm), RSI ngày từ
  80, từ 20 trở xuống, phân kỳ, thủng Confirm khi có phân kỳ, ba đáy giá và RSI cao dần. Đo lại mỗi tháng như các quy tắc khác; nút lọc riêng "Cao cấp, Bài 01".
- Quy tắc nào có kết quả rõ thì hiện ở Mã theo dõi theo các quy tắc có kết quả rõ và ở Kiểm tra trước khi mua, nhưng không tính vào mức 5 quy tắc xấu riêng, thứ tự bảng và lời nhắc Telegram:
  mức đó đo với quy tắc của khóa trung cấp (`counted` trong `market/clear_rules.py`). "Ngoài khóa" cũng vậy.
- Đo bằng mã của ứng dụng 28/12/2026: chỉ RSI ngày mất 40 trong xu hướng tăng là rõ (3.669 lần, kém 0,75 điểm % sau 20 phiên, 60 phiên không rõ); tám quy tắc còn lại "Không thấy"; không kết luận nào khác của bảng thay
  đổi. Phân kỳ ra 360 lần và thủng Confirm 173 lần thay vì 351 và 170, vì bảng bắt đầu từ phiên thứ 120 của mã, bản đo ban đầu từ phiên 200.
