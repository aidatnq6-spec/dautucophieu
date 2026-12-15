# Ma trận BCG trên Định giá

Ngày: 15/12/2026. Nguồn ý tưởng: CGBA buổi 4, phần III (Ma trận BCG). Chủ sở hữu chọn ngưỡng ngày 15/12/2026.

## Mục đích

Xếp một doanh nghiệp thường vào một trong bốn ô của ma trận BCG. Xếp từ số, đặt ngay dưới dòng Thị phần trong ngành trên Bảng số tài chính (trang Định giá, xem theo quý). Kèm câu chiến lược tương ứng của bài giảng.

## Hai trục

- **Thị phần tương đối**: doanh thu thuần 4 quý của mã (VNDirect `NET_SALES_TR`) chia cho doanh thu của mã lớn nhất còn lại trong cùng nhóm ngành (nhóm của So sánh ngành). Trục này **cao từ 1 lần**.
- **Tăng trưởng ngành**: tổng doanh thu 4 quý của cả nhóm, gồm cả mã đang xem, so với cùng quý năm trước. Trục này **cao từ 10%**, đúng ngưỡng 10%/năm của bài. Đây là số danh nghĩa, chưa trừ lạm phát.

Cả hai trục đọc ở đúng quý của Thị phần trong ngành, nên mọi mã cùng nhóm đều có doanh thu ở quý đó.

## Bốn ô

| Thị phần tương đối | Tăng trưởng ngành | Ô | Câu chiến lược (tóm tắt) |
| :-- | :-- | :-- | :-- |
| cao | cao | Ngôi sao | Máy hút tiền, phải liên tục đầu tư để giữ vị trí |
| thấp | cao | Dấu hỏi | Dồn lực giành thị phần, hoặc rút lui hay thoái vốn |
| cao | thấp | Bò sữa | Máy sinh tiền, thu hoạch bằng cổ tức, kéo dài giai đoạn trưởng thành |
| thấp | thấp | Con chó | Lợi nhuận mỏng, lối ra là đổi mới |

## Thiếu số

Không đoán số. Thiếu thì không xếp ô và ghi lý do như sau:

- Có mã trong nhóm, kể cả mã đang xem, thiếu doanh thu 4 quý ở cùng kỳ năm trước: ghi "Thiếu doanh thu 4 quý cùng kỳ năm trước (quý …) của n mã: …". Thị phần tương đối vẫn hiện.
- Không có mã cùng ngành nào có doanh thu dương: ghi lý do.
- Không có Thị phần trong ngành: không có ô.

## Phạm vi

- Chỉ áp dụng cho doanh nghiệp thường; ngân hàng, chứng khoán và bảo hiểm không có ô.
- Chỉ hiện trên Định giá theo lựa chọn của chủ sở hữu. Công cụ MCP `so_sanh_nganh` bỏ trường này đi.
- Lưu ý hiện trên trang: bài giảng dùng ma trận cho từng mảng sản phẩm, còn ở đây xếp cả doanh nghiệp. Doanh nghiệp nhiều mảng, hay nhóm ngành gộp nhiều mô hình kinh doanh, dễ bị xếp lệch.

## Đếm trên dữ liệu ngày 15/12/2026

Có 363 mã HOSE có Thị phần trong ngành:

| Kết quả | Toàn sàn | Mã đang theo dõi |
| :-- | --: | --: |
| Ngôi sao | 19 | 9 |
| Dấu hỏi | 216 | 21 |
| Bò sữa | 8 | 2 |
| Con chó | 75 | 4 |
| Thiếu số cùng kỳ năm trước | 44 | 6 |
| Không có mã cùng ngành có doanh thu dương | 1 | – |
