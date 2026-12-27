# Phá đỉnh, thủng đáy ở trang Xu hướng (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 2/4 từ DHE Phân tích kỹ thuật trung cấp, Bài 04: phá vỡ chỉ tính khi giá đóng cửa vượt mức cũ.

- Mã theo dõi có phiên đầu tiên đi qua đỉnh hoặc đáy cũ trong 20 phiên gần nhất, chia bốn nhóm: đóng cửa vượt đỉnh, đóng cửa dưới đáy, chỉ râu nến vượt đỉnh, chỉ râu nến xuống dưới đáy.
  Mỗi dòng: phiên, mức cũ và ngày của nó, khối lượng so với trung bình 20 phiên trước, giá hiện nay so với mức cũ. Một phiên qua nhiều mức thì ghi mức xa nhất. Lọc theo mã đang nắm.
- Đỉnh, đáy như trên biểu đồ (đảo chiều 10% theo giá đóng cửa), chỉ dùng từ khi đã biết và trong 250 phiên.
- Giá đóng cửa từ kho giá dài hạn (theo kịp cổ tức, chia tách; cập nhật 20:00). Râu nến là tỷ lệ cao, thấp so với đóng cửa của chính phiên đó trong kho nến, vì kho nến có mã còn ở thang giá
  cũ. Phiên không có nến trong kho thì không nói gì về râu nến và ghi khối lượng "chưa có".
- Kèm kết quả đã đo của Kiểm chứng quy tắc sau 20 phiên. Không gửi tin nhắn, không phải tín hiệu mua bán.

`domain/breakouts.py`, `market/old_levels.py`, `GET /internal/trend/breaks`, `components/old-levels.tsx`.
