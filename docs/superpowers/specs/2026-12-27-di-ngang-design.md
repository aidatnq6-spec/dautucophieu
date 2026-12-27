# Mã đang đi ngang (27/12/2026)

Từ DHE Bài 09. Chủ sở hữu duyệt ngày 27/12/2026 ("làm cả bốn bước theo thứ tự trên").

## Cách tính (`domain/sideways.py`)
- Phần giữ được = thay đổi giá sau 60 phiên chia cho tổng quãng đường đi mỗi ngày trong 60 phiên đó. Dưới 10%, lên hay xuống, là đang đi ngang.
- Số lần đổi bên: giá đóng cửa tuần đổi từ trên sang dưới MA10 tuần hoặc ngược lại, trong 12 tuần đã xong gần nhất.
- Khối trên trang Xu hướng (`/internal/trend/flat`, `market/flat_board.py`) liệt kê mã theo dõi đang đi ngang, mã đổi bên nhiều nhất trước; thẻ Sáu bước trước khi mua có thêm một dòng về mã đang xem.
- Chưa đủ 60 phiên, hoặc chưa có giá phiên mới nhất, thì nêu tên mã, không xếp vào bên nào.

## Đã đo (100 mã VN100 hiện tại từ 2016, so với VN-Index, 5 cách chia khoảng)
- Đi ngang (3.752 lần): sau 20 phiên −0,7 đến −0,8 điểm %, sau 60 phiên −1,3 đến −1,5, rõ 5/5 ở cả hai; trước giữa 2021 là −0,8 và −1,9, sau đó −0,7 và −0,7.
- Ngưỡng 8%, 12%, 15% cũng rõ; xét 40 phiên thì không rõ ở 20 phiên, xét 120 phiên thì từ giữa 2021 không còn.
- Cắt lên MA10 tuần (2.981 lần): 52% bị cắt ngược trong 4 tuần; 50%, 53%, 55% theo số lần đổi bên trong 12 tuần trước là 0 đến 1, 2 đến 3, từ 4. Số lần đổi bên vì vậy chỉ để mô tả, không phải bộ lọc.
