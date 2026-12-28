# Sáu bước trước khi mua (27/12/2026)

Từ DHE Bài 09. Chủ sở hữu duyệt ngày 27/12/2026 ("làm cả bốn bước theo thứ tự trên").

## Hiển thị
- Một thẻ dùng ở hai nơi: Kiểm tra trước khi mua (form ghi lệnh mua) và khối cùng tên trên trang Xu hướng, tra mọi mã HOSE có trong kho giá dài hạn (`/internal/trend/steps/{mã}`, `domain/six_steps.py`).
- Bước 1 đến 3 điền sẵn từ giá đóng cửa đã điều chỉnh: đỉnh cũ, đáy cũ gần nhất (như Dư địa giá); trạng thái tuần và đỉnh, đáy theo Dow; bốn trường hợp MACD trên khung tuần. Tuần chỉ tính tuần đã xong.
- Đếm bốn dấu hiệu xấu: tuần xác nhận giảm, giá dưới MA50, giá trong 3% trên đáy cũ, dư địa giá dưới 15%. Dấu hiệu nào thiếu giá thì ghi chưa xét được, không coi là không có.
- Bước 4 và 5 do chủ sở hữu chọn: khung thời gian, và Mua ngay, Chờ mua, Bán ngay, Chờ hồi để bán hoặc Đứng ngoài. Bước 6 đã có ở Khối lượng theo mức chịu lỗ.
- **Ứng dụng không tự kết luận chiến lược** (xem số đo).

## Lưu
- Lựa chọn thành một mục Nhật ký loại mới "Nhận định" (`kind = view`), không gắn với lệnh nào, vì nhiều lần kết luận là chờ hoặc đứng ngoài. Máy chủ tự tính các dấu hiệu lúc lưu, không lấy từ trang.
- Như mọi mục Nhật ký: không sửa, có nhắc Telegram khi giá đi xa so với lúc ghi, không gửi cho AI.

## Đã đo (100 mã VN100 hiện tại từ 2016, lấy mẫu mỗi 20 phiên, 5 cách chia khoảng, so với VN-Index)

| Nhóm | Số lần | 20 phiên | 60 phiên |
|---|---|---|---|
| 0 hoặc 1 dấu hiệu | 5.529 | +0,2 đến +0,4, không rõ | +0,1 đến +0,2, không rõ |
| 2 dấu hiệu | 2.340 | −0,4, không rõ | −1,2, rõ 1/5 |
| 3 dấu hiệu | 915 | −1,0, rõ 4/5 | −1,1, không rõ |
| 4 dấu hiệu | 375 | −1,7, rõ 5/5 | −3,4, rõ 5/5 |
| Tuần giảm, MACD tuần dương | 927 | −0,9, rõ 1/5 | −2,3, rõ 5/5 |

- Ghép ba bước thành bốn chiến lược như bài: chênh từ −0,6 đến +0,4 điểm % sau 20 phiên, không nhóm nào rõ ở đa số cách đo, trừ nhóm "điều chỉnh trong sóng tăng" ở trên, ngược ý bài.
- Bốn dấu hiệu được chọn sau khi đo từng cái trên cùng dữ liệu nên số gộp đẹp hơn thực tế. Danh sách là VN100 hiện tại, thiếu mã đã rớt nhóm.

## Điều kiện của Luận điểm đầu tư (chủ sở hữu chọn ngày 27/12/2026)
- Loại `signs_three` "Từ 3 trong 4 dấu hiệu xấu" (`domain/thesis.py`), đọc giá đã điều chỉnh của kho dài hạn, kiểm sau lượt 20:00.
- Bị phá khi mã có từ 3 dấu hiệu kể từ ngày đặt, sau 20 phiên liền không có; mã đã có trong 20 phiên trước khi đặt thì chờ lần kế tiếp. Lý do của 20 phiên: tính mọi lần chuyển sang thì khoảng 8,5 lần một năm mỗi mã và giá sau đó không khác ngày thường (7.857 lần, −0,5 và −0,7 điểm %, không rõ); sau 20 phiên yên thì khoảng 2 lần một năm, −0,6 điểm % sau 20 phiên (1.880 lần) và −1,5 sau 60 (1.826 lần), rõ cả hai. Thử 10 và 40 phiên thì cùng dấu nhưng mỗi cách chỉ rõ ở một mốc, nên kết quả còn phụ thuộc cách chọn. Đã bị phá thì giữ nguyên tới khi chủ sở hữu ghi lý do giữ hoặc đóng luận điểm, nên số dấu hiệu lên xuống từng ngày không gây nhắc lặp.
- Thiếu giá để xét đủ bốn dấu hiệu thì ghi "Chưa kiểm được". Dấu hiệu do cùng một hàm với quy tắc `signs_three` đã đo (`domain/bad_signs.signs_through`).

**Từ 28/12/2026** (trong Kiểm tra trước khi mua, bốn dấu hiệu lên phần đầu, các bước nằm trong Xem thêm): xem `2026-12-28-bo-cuc-xu-huong-design.md`.
