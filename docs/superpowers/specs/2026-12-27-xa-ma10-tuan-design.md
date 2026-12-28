# Dòng "Xa MA10 tuần" ở Kiểm tra trước khi mua (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 5/5 từ DHE Phân tích kỹ thuật trung cấp, Bài 03. Bài nói giá đi xa đường trung bình thì sẽ quay về. Dòng này nói cả hai mặt của điều đó; không chặn lệnh, không khuyên mua hay chờ.

- Hiện khi giá đóng cửa của tuần đã xong gần nhất cao hơn trung bình 10 tuần từ 15%. Tuần đang chạy chưa tính. Chưa đủ 10 tuần, hoặc giá lưu dừng trước tuần trước, thì không xét.
- Kèm số đã đo (cố định, đo 27/12/2026; VN100 hiện hành từ 2016, mã giao dịch từ 10 tỷ đồng mỗi phiên, tính lần đầu vượt 15%, 928 lần đã đủ 13 tuần): 738 lần (80%) có tuần đóng cửa về tới MA10
  trong 13 tuần, giá lúc về đứng giữa −4,9% và 494 lần thấp hơn lúc vượt; 190 lần không về, sau 13 tuần đứng giữa +41%.
- Hạn chế: VN100 là danh sách hôm nay (mã còn trụ lại); chưa trừ phí.

`domain/buy_check.py` (`far_week`), `api/routes/buy_check.py`, `components/buy-check.tsx`.

**Từ 28/12/2026** (nằm trong Xem thêm, không còn là cảnh báo): xem `2026-12-28-bo-cuc-xu-huong-design.md`.
