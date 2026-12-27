# Phiên một chiều (27/12/2026)

Bước 3 của Bài 08, chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bài học: A/D = số mã tăng chia số mã giảm; 4,0 ở vùng đáy báo tăng mạnh, 0,25 ở vùng tắc nghẽn báo sụt.

- Khối Độ rộng thị trường, phần Phiên một chiều (`domain/market_breadth.py`, `lopsided`): số mã tăng, giảm của phiên mới nhất; các phiên trong 60 phiên gần nhất mà một bên gấp từ 4 lần bên kia. Phiên có dưới 150 mã đổi giá thì không xét.
- Quá khứ, VN-Index 60 phiên sau, tính lúc xem, các lần trong một nhóm cách nhau ít nhất 20 phiên: tăng áp đảo khi VN-Index (đóng cửa phiên trước) thấp hơn đỉnh 250 phiên từ 15%; phiên bất kỳ ở vùng thấp đó; mọi phiên tăng áp đảo;
  mọi phiên giảm áp đảo; bình thường.
- Khi làm (từ 02/01/2014): tăng áp đảo ở vùng thấp 17/20 lần tăng, đứng giữa +9,5%; phiên bất kỳ ở vùng thấp 26/41, +4,2%; giảm áp đảo 39/58, +4,0%; bình thường 100/159, +2,6%.
- Kiểm định trên mọi phiên, 9 cách đặt ngưỡng (3, 4, 5 lần; thấp hơn đỉnh 10%, 15%, 20%) ở 20 và 60 phiên: chỉ 1 trong 18 phép so thấy khác biệt rõ, nên giao diện ghi mới là gợi ý. Giảm áp đảo khi đi ngang gần đỉnh không báo sụt.
- Không gửi tin nhắn, không phải tín hiệu mua bán.
