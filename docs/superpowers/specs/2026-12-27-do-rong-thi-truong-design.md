# Độ rộng thị trường (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 1/4 từ DHE Phân tích kỹ thuật trung cấp, Bài 01: "xu hướng tăng lành mạnh phải có nhóm dẫn dắt và độ rộng (Advance–Decline) xác nhận". Trước đó phần mềm chỉ xem số
mã tăng, giảm của từng phiên (Bản tin) và của mã đang theo dõi. Chỉ mô tả, không khuyến nghị; chỉ dùng dữ liệu công khai.

## Hành vi (trang Thị trường, sau Thị trường chung)
- Mọi mã HOSE trong kho giá dài hạn (giá đã điều chỉnh), đến phiên mới nhất mà mọi mã đều đã đọc, như "VN-Index khi bỏ nhóm Vingroup". Mã 14 ngày chưa đọc được giá không tính, ghi số.
- Số mã đóng cửa trên trung bình 50 phiên. Đường tăng trừ giảm cộng dồn 250 phiên, vẽ dưới VN-Index thành hai hình riêng, không chung trục.
- 20 và 60 phiên: VN-Index, mã đứng giữa của ngân hàng, VN30 và các mã còn lại (nhóm dưới 5 mã thì bỏ trống), số mã tăng và giảm. Mã thiếu giá ở một trong hai đầu thì không tính.
- Một nhãn: VN-Index tăng từ 3% trong 20 phiên mà **hơn nửa số mã giảm**. Kèm mọi lần đã gặp (cách nhau ít nhất 20 phiên) và VN-Index 60 phiên sau, cạnh mức bình thường (mốc cứ
  20 phiên). Chỉ tính từ khi có ít nhất 150 mã đủ trung bình 50 phiên.

## Đã kiểm khi làm (dữ liệu đến 25/12/2026, từ 19/03/2013)
- Có nhãn: tăng 9/20 lần sau 60 phiên, trung vị −1,9%. Bình thường: 108/169, +2,9%. Đổi ngưỡng 2%, 4%, 5% thì trung vị là +1,2%, +0,9%, −0,3%: dấu hiệu yếu, giao diện nói rõ.
- Không làm nhãn "thiếu ngân hàng": sau những đợt đó VN-Index không kém bình thường, trái với bài.
- Hạn chế: kho chỉ có mã còn niêm yết hôm nay; danh sách VN30 là danh sách hiện hành nên chỉ dùng cho số hiện tại.

`domain/market_breadth.py`, `services/market_breadth.py`, `/internal/market/breadth`, `market-breadth.tsx`.

## VN100 xếp lớp (chủ sở hữu chọn 30/12/2026, `feat/vn100-xep-lop`)
- Mục đích: biết một mã yếu riêng hay yếu cùng thị trường. Đếm mã VN100 có EMA6 < MA10 < MA30 (lớp giảm) và ngược lại (lớp tăng), cùng cách tính với Nhịp chỉnh, Nhịp hồi; giá từ kho dài hạn.
- Nêu tỷ lệ nay, mức giữa và phần số phiên có tỷ lệ cao hơn từ 2016, hình 250 phiên, và VN-Index 60 phiên sau khi tỷ lệ lên từ 75% (phiên đầu tiên sau hơn 20 phiên không có) cạnh mức bình thường. Phiên dưới 40 mã không tính; phiên mới nhất dưới 40 mã, hoặc chưa có danh sách VN100, thì ẩn khối.
- Đến 29/12/2026: 76/100 mã, mức giữa 23%, 3% số phiên cao hơn. Sau khi lên từ 75%: tăng 8/12 lần, giữa +7,2%; bình thường 83/135, +2,8%. Ít lần nên không gọi là dấu hiệu, không nhắc Telegram.
- Hạn chế: danh sách VN100 hôm nay dùng cho cả các năm trước.

`domain/order_share.py`, `orders` của `/internal/market/breadth`.
