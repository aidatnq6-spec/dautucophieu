# Nhắc "vừa có phiên bùng nổ" (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 2/4 từ DHE Phân tích kỹ thuật trung cấp, Bài 01: "không mua đuổi cây nến tăng 6–7% khối lượng lớn, chờ về nửa nến hoặc chân nến". Thêm vào Kiểm tra trước khi mua, cạnh cảnh
báo tăng nhanh 3 tháng. Chỉ nhắc, không chặn lệnh, không khuyên mua hay chờ.

## Hành vi
- Phiên bùng nổ: giá đóng cửa tăng từ 6% đến 7,5% so với phiên trước (quá 7,5% là vượt biên độ HOSE: ngày chào sàn hoặc lệch điều chỉnh, không tính), khối lượng từ 2 lần trung bình 20 phiên trước
  đó, nằm trong 15 phiên gần nhất. Nhiều phiên thì lấy phiên mới nhất.
- Chân nến: mức thấp hơn giữa giá thấp nhất phiên đó và giá đóng cửa phiên trước. Nửa nến: giữa chân nến và giá đóng cửa phiên đó. Kèm vị trí giá đóng cửa mới nhất.
- Nến ngày đã lưu (mã đang theo dõi). Dưới 21 nến, hoặc nến cũ hơn giá đóng cửa mới nhất, thì ghi chưa xét được.

## Đã đo (27/12/2026, một lần, chữ cố định trên giao diện)
Nến VNDirect của 100 mã VN100 hiện hành từ 01/2016, phiên từ 10 tỷ đồng bình quân, các phiên bùng nổ cùng mã cách nhau ít nhất 20 phiên: 1.235 phiên (19/02/2016–10/09/2026). So với VN-Index sau 60 phiên, trung vị:
- Mua ngay giá đóng cửa phiên đó: 0,0%.
- 620 phiên (50%) có đóng cửa về nửa nến trong 15 phiên (trung vị 5 phiên): mua lúc đó −1,3%. Khối lượng ngày về dưới nửa phiên bùng nổ −4,8%, từ nửa trở lên +0,4%: ngược với bài.
- 615 phiên không về: +5,9% tính từ phiên bùng nổ.
- Hạn chế: chọn theo VN100 hôm nay nên bỏ sót mã đã suy yếu; chưa trừ phí.

`domain/buy_check.py` (`burst`), `/internal/buy-check`, `buy-check.tsx`.

**Từ 28/12/2026** (nằm trong Xem thêm, không còn là cảnh báo): xem `2026-12-28-bo-cuc-xu-huong-design.md`.
