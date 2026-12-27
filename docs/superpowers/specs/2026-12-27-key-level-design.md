# Key Level khi giá ra khỏi kênh tăng (27/12/2026)

Bước 2 của Bài 05, chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bổ sung cho [kênh tăng tuần](2026-11-07-kenh-tang-tuan-design.md), không đổi cách vẽ kênh.

## Luật (`market/channels.py`)
- **Key Level** = đáy của vùng đáy MACD đã xác nhận gần nhất (đáy theo râu nến như kênh). `status.key`: ngày, giá, và `under` khi nến đã xong gần nhất đóng cửa dưới mức đó.
- Mỗi lần phá kênh có thêm `key` (đáy đã xác nhận lúc đó) và `fate`: `under` khi đóng cửa dưới Key Level trước, `new_high` khi đóng cửa trên mức đóng cửa cao nhất kể từ
  đáy đó trước, `open` khi chưa rõ; kèm nến xảy ra (`fate_on`).
- Bài học: thủng Key Level là đảo chiều; còn trên thì chỉ đi ngang rồi tăng tiếp. Phần mềm nêu tên hai trường hợp của bài kèm số đã đo, không kết luận.

## Giao diện
- `components/key-level.tsx` dưới dòng trạng thái của khối Đáy nhịp và kênh tăng, và cạnh nút Kênh của biểu đồ. Nút đặt cảnh báo giá ≤ Key Level (không có ở dòng Vĩ mô).
- Bảng các lần phá kênh có cột "Sau đó". Biểu đồ vẽ nét đứt đỏ ở Key Level khi giá đang ngoài kênh.

## Kết quả đã đo (cố định, 27/12/2026)
VN100 hiện nay từ 2016, kênh tuần, điểm 0 trong 5 năm tính tại từng tuần (không dùng đáy biết sau). So với VN-Index, so với ngày thường cùng thời gian.
- 1.000 lần phá kênh: 135 lần đã dưới Key Level ngay; 865 lần còn trên, trong đó 304 lên đỉnh mới trước, 493 thủng Key Level trước, 68 sau 52 tuần chưa rõ.
- Thủng Key Level (mỗi phiên tính một lần, 420 lần): 20 phiên kém 0,40 đến 1,29 điểm %, 60 phiên từ −0,63 đến +0,57 tùy cách cắt đợt; không cách nào trong 10 cách thấy rõ. Còn trên Key Level
  (846 lần): cũng không rõ. Mức này giúp gọi tên hai trường hợp của bài, chưa thấy báo trước được giá.
- Đề xuất ban đầu ghi −3,6 điểm %: đó là kênh nối đáy theo giá đóng cửa ngày, không phải kênh của phần mềm, nên không dùng.
