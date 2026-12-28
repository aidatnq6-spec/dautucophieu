# Nến bản lề tuần (27/12/2026)

Bước 1 của Bài 07, chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bài học: một nến lớn bao trọn các nến sau; vượt lên thì mua, thủng xuống thì bỏ.

- `domain/hinge.py`: nến tuần có biên độ (cao trừ thấp, chia giá đóng cửa) từ 1,5 lần trung bình 10 tuần trước, và ít nhất 3 tuần liền sau nằm trọn trong vùng của nó, kể cả râu nến.
  Sau đó râu nến được ra ngoài; chỉ giá đóng cửa tuần mới kết thúc vùng. Chỉ tính tuần đã xong.
- `GET /internal/trend/hinge/{mã}`: chỉ số hoặc mã đang theo dõi, từ nến ngày 10 năm của biểu đồ. Vùng đang giữ giá, hoặc vùng mới bị phá trong 4 tuần gần nhất; ngoài ra là không có.
- Biểu đồ khung Tuần tô vùng này tới tuần đã xong gần nhất hoặc tới tuần phá, có nút Hiện, Ẩn. Kiểm tra trước khi mua nêu cùng nội dung; không đọc được thì ghi lý do.
- Không phải tín hiệu mua. Đo trên VN100 từ 2016, so với ngày thường, đã trừ VN-Index, dời mốc cắt đợt 5 cách:
  - Đóng cửa vượt lên (245 lần): 20 phiên sau kém 1,7 đến 1,9 điểm %, rõ 5/5 cách và ở cả hai nửa thời gian; 60 phiên sau rõ 2/5.
  - Còn trong vùng ở tuần thứ 5 (187 lần): 60 phiên sau kém 3,3 đến 4,1 điểm %, rõ 5/5.
  - Đóng cửa xuống dưới (212 lần): không rõ. Khung ngày: hầu như không rõ, nên không làm.
  - Đã thử khoảng 20 cách đo, vài kết quả có thể do may rủi. Số đo chỉ áp dụng cho cổ phiếu, không hiện với chỉ số.

**Từ 28/12/2026** (ở Kiểm tra trước khi mua chỉ hiện khi có vùng đang giữ giá hoặc vừa bị phá): xem `2026-12-28-bo-cuc-xu-huong-design.md`.
