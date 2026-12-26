# Lợi nhuận từ công ty liên kết

Ngày: 26/12/2026. Chủ sở hữu yêu cầu sau khi xem vì sao lợi nhuận FPT tăng khi doanh thu giảm.

## Mục tiêu

Cho biết lợi nhuận của từng mã đang theo dõi tăng do công ty tự làm ra, hay do phần lãi được chia từ công ty liên doanh, liên kết. Phần được chia chưa phải tiền cho tới khi nhận cổ tức.

## Cách tính (`domain/associate_split.py`)

LNST công ty mẹ = lãi từ liên kết + (LNST hợp nhất − lãi từ liên kết) − phần của cổ đông thiểu số.

Mức đổi của ba phần cộng lại đúng bằng mức đổi của LNST công ty mẹ, không có phần dư. Hai khoảng so sánh:
- quý mới nhất so với cùng quý năm trước;
- 4 quý gần nhất cộng lại so với 4 quý trước đó.

"Tự làm ra" là phần còn lại của tập đoàn, nên vẫn gồm lãi tài chính và khoản một lần.

## Cách đọc

Không dùng ngưỡng nào phải chọn:
- **Chỉ tăng nhờ liên kết:** LNST công ty mẹ tăng, nhưng nếu phần liên kết giữ như kỳ trước thì không tăng.
- **Liên kết góp một phần:** ghi rõ bao nhiêu % mức tăng.
- **Giảm, liên kết đỡ bớt**; **tăng không nhờ liên kết**; **giảm, liên kết cũng giảm**.

## Đổi phạm vi hợp nhất

Khi một công ty con chuyển thành công ty liên kết, lợi nhuận của nó chuyển từ phần "tự làm ra" sang phần "liên kết". Mã có câu công ty nói đổi phạm vi hợp nhất (`market/scope_changes.py`) được nhắc ngay trên dòng của mã.

## Nguồn và phần thiếu

Báo cáo VNDirect đã lưu (`data/statements`, `data/statements-financial`). BVH ghi lãi liên kết ở dòng của mẫu cũ nên đọc dòng đó. Bảng rút gọn của ngân hàng và chứng khoán không có dòng này: các mã đó được liệt kê, không đoán. Thiếu một quý thì không tính khoảng đó.

## Chỗ đặt

Cuối trang Mùa báo cáo (`/internal/market/associate-split/{quarter|year}`).
