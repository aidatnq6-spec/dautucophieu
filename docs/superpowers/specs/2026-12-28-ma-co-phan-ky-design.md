# Mã có phân kỳ: MACD, RSI theo tuần và ngày (chủ sở hữu duyệt ngày 28/12/2026)

Chủ sở hữu muốn thêm Mã có phân kỳ MACD ngày, RSI tuần, RSI ngày cạnh khối MACD tuần. Số đo không ủng hộ ba loại này, nên gộp cả bốn vào một khối có nút chọn thay vì bốn khối ngang hàng (cách kia dễ làm loại chưa có tác dụng
bị đọc nhầm là tín hiệu). Hai nhánh: bảng trước, hình vẽ trên biểu đồ sau.

## Đã đo (VN100 hiện nay từ 2016, cách tính của Kiểm chứng quy tắc; phần hơn kém VN-Index so với ngày thường, điểm %)

| Loại | Lúc biết phân kỳ: lần, 20, 60 phiên | Đã đóng cửa qua Confirm: lần, 20, 60 phiên |
|---|---|---|
| MACD tuần, đỉnh | 338, −0,5, −3,2 rõ | 164, −0,5, −4,8 rõ |
| MACD tuần, đáy | 257, +0,6, −1,1 | 152, +4,6 rõ, +7,9 |
| MACD ngày, đỉnh | 373, −0,2, +0,9 | 209, +0,4, −0,5 |
| MACD ngày, đáy | 317, +0,7, +1,4 | 193, −0,2, −0,6 |
| RSI tuần, đỉnh | 277, −0,3, −1,9 | 151, −0,9, −2,5 |
| RSI tuần, đáy | 103, −0,5, −0,1 | 70, +2,4, +4,3 |
| RSI ngày, đỉnh | 372, −0,1, +0,4 | 181, +0,1, −0,5 |
| RSI ngày, đáy | 203, −0,3, +4,0 | 133, 0,0, +2,3 |

- Không ghi "rõ" là không rõ. Chia trước và từ 7/2021: trong 24 phép so của ba loại mới ở mỗi giai đoạn, chỉ RSI ngày ở đáy sau 60 phiên từ 7/2021 là rõ (+3,0).

## Cách tính (`domain/macd_divergence.py`, `market/divergence_board.py`, `GET /internal/trend/divergences`)
- Cả bốn loại dùng chung cặp đỉnh, đáy (giá đóng cửa đảo chiều 10%), Confirm và 120 phiên theo dõi của phân kỳ MACD tuần. MACD, RSI tuần lấy mức cao nhất (thấp nhất) từ 3 tuần trước đến 1 tuần sau; khung ngày từ 3 phiên trước đến 3 phiên sau. RSI phải lệch hơn 2 điểm.

## Khối "Mã có phân kỳ" (`components/divergence-board.tsx`, thay khối Mã có phân kỳ MACD tuần)
- Bốn nút MACD tuần, MACD ngày, RSI tuần, RSI ngày kèm số mã; mở đầu là MACD tuần. Mỗi loại có câu "Đã đo" và số đo riêng.
- Lọc theo mã đang nắm áp dụng cho cả số trên nút và dòng "Đã qua Confirm lâu hơn 20 phiên". Bấm vào mã mở biểu đồ đúng khung. Màn hình hẹp: mỗi mã một dòng.
- Ba loại mới không vào Quy tắc có kết quả rõ, không tính vào mức 5 quy tắc xấu, không nhắc Telegram.

## Hình vẽ trên biểu đồ (`components/price-divergence.tsx`, `GET /internal/trend/divergence/{mã}/{1D|1W}`)
- Biểu đồ Ngày vẽ phân kỳ MACD ngày và RSI ngày, biểu đồ Tuần vẽ MACD tuần và RSI tuần, cả ở đỉnh lẫn đáy: nối hai giá đóng cửa, nối hai mức trên khung MACD hoặc RSI, đường đứt ở Confirm. MACD và RSI cùng cặp đỉnh, đáy thì đường giá và Confirm vẽ một lần.
- Mỗi loại có nút Hiện, Ẩn (nhớ trên trình duyệt, chung cho hai khung), nút đặt cảnh báo giá ở Confirm khi chưa qua, và câu "Đã đo" của đúng loại đó.
- Thay phần phân kỳ RSI ngày ở đỉnh (`2026-12-28-rsi-theo-bai-design.md`, bước 3) và MACD tuần (`2026-12-28-phan-ky-macd-tuan-design.md`, bước 1); cách tính giữ nguyên, riêng hai đỉnh bằng giá nay cũng tính cho RSI.

## Thêm khung 1 giờ (chủ sở hữu chọn 30/12/2026, `feat/ma-co-phan-ky-1-gio`)
- Thêm hai nút MACD 1 giờ, RSI 1 giờ. Cùng cách tính với dòng Phân kỳ của biểu đồ 1 giờ: đảo chiều 3,5%, theo dõi 120 nến, chỉ nến đã xong; "vừa qua Confirm" là trong 20 nến giờ. Số đo và giới hạn (mới 6 tháng, không phép so nào rõ) ở spec 2026-10-31-bang-gia-bieu-do-design.md.
- Đọc kho nến giờ `data/hours/`, chỉ cập nhật sau khi hết phiên, nên khối ghi "đến nến …" riêng; trong phiên thì biểu đồ 1 giờ mới hơn bảng này.
- Mã được xét khi có nến của phiên mới nhất trong kho, kể cả khi giờ cuối không khớp lệnh; mã không có thì nêu tên. Phần này tách với phần tuần, ngày: thiếu nến giờ không làm mất phần kia.
- Bấm vào mã mở biểu đồ 1 giờ (`khung=1H`). Vẫn mở đầu bằng MACD tuần; không vào Quy tắc có kết quả rõ, không nhắc Telegram.
