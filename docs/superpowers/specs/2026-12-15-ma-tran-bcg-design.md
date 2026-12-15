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
- Ban đầu chỉ hiện trên Định giá. Từ ngày 15/12/2026, theo yêu cầu của chủ sở hữu, công cụ MCP `so_sanh_nganh` cũng trả về ô này, kèm nhận xét dòng tiền đọc từ `data/statements`.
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

## Dòng tiền khớp ô BCG (chủ sở hữu chọn ngày 15/12/2026)

Theo CGBA buổi 4, phần III và phần V. Số lấy từ báo cáo tài chính trên máy, cộng 4 quý tính đến quý của ô BCG, đơn vị tỷ đồng. Câu nhận xét nằm ngay sau dòng Ma trận BCG trên Định giá.

**Ngôi sao** cần đầu tư mở rộng.
- Đạt khi capex 4 quý lớn hơn khấu hao 4 quý. Dòng ghi "Khớp".
- Không đạt thì cảnh báo: "Ngôi sao mà không đầu tư mở rộng".

**Bò sữa** cần thu hoạch.
- Đạt khi tiền từ kinh doanh 4 quý dương và có trả cổ tức tiền mặt. Dòng ghi "Khớp".
- Thiếu một trong hai điều trên thì cảnh báo: "Bò sữa mà không thu hoạch".

**Dấu hỏi** chỉ nêu doanh nghiệp đang đi hướng nào, không cảnh báo.
- Capex lớn hơn khấu hao: "đang dồn lực đầu tư".
- Ngược lại: "chưa đầu tư mạnh; xem doanh nghiệp định giành thị phần hay rút lui".

**Con chó** dựa vào tiền từ kinh doanh 4 quý.
- Âm thì cảnh báo.
- Dương thì chỉ ghi con số.

**Khi thiếu số hoặc thiếu dữ liệu:**
- Thiếu một quý báo cáo, hay thiếu một dòng cần dùng ở một quý: ghi rõ quý nào, thiếu gì. Không đoán số.
- Mã không có báo cáo chi tiết trên máy: không hiện câu dòng tiền.

**Đếm ngày 15/12/2026** trên 42 mã có báo cáo chi tiết.

| Ô BCG | Kết quả | Số mã |
| :-- | :-- | --: |
| Ngôi sao | Khớp | 8 |
| Ngôi sao | Cảnh báo không đầu tư mở rộng | 1 |
| Bò sữa | Khớp | 2 |
| Dấu hỏi | Đang dồn lực đầu tư | 14 |
| Dấu hỏi | Chưa đầu tư mạnh | 7 |
| Con chó | Tiền từ kinh doanh dương | 4 |
| Chưa có ô | – | 6 |
