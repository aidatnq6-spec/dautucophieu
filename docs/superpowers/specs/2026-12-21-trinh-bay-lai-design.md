# Số liệu so sánh được trình bày lại (Chất lượng báo cáo)

Chủ sở hữu duyệt ngày 21/12/2026, từ bài Đọc BCTC IV.1 "Điều chỉnh hồi tố và bài học thực chiến HAG".

## Vì sao
HAG trình bày lại vốn chủ 31/12/2019 từ 16.808 tỷ xuống 11.751 tỷ (dự phòng trích thiếu năm 2018–2019). Bài học là so số đầu năm với số cuối
năm của BCTC năm trước, đọc thuyết minh số liệu so sánh, và cảnh giác P/B tính trên vốn chủ chưa sửa.

## Nguồn có gì, thiếu gì
- VNDirect giữ một bản số mỗi kỳ (HAG 2018 là số đã công bố 16.810,9 tỷ; 2019 là số đã trình bày lại 11.751,8 tỷ): không thấy được số trước và sau khi sửa.
- Trang BCTC kiểm toán đã giữ (`data/audit-opinions/`, 20 trang đầu) có tiêu đề cột "(trình bày lại)". So số năm trước trên PDF với số của báo cáo năm trước thì
  nhiễu vì lỗi chữ số OCR (31/117 cặp đọc được đơn vị), nên không so số.
- Ngày 21/12/2026: 12/60 mã có BCTC năm gần nhất trình bày lại, 21/60 có trong 3 năm, không bản nào ghi chữ "hồi tố" hay số thuyết minh trong 20 trang đầu.

## Hành vi
- `market/audit_opinions.restated`: dòng đầu tiên trên trang báo cáo kiểm toán rồi trang kết quả kinh doanh đã giữ có "(trình bày lại" / "trình bày lại)" /
  "điều chỉnh hồi tố" (so không dấu), giữ nguyên chữ in (nối dòng trên nếu dòng chỉ là "(trình bày lại)"), kèm trang; không giữ trang nào thì không đánh giá.
- Nhãn `restated_comparatives` "Số liệu so sánh được trình bày lại", bước 1, mọi ngành, cùng chỗ Ý kiến kiểm toán: bật khi BCTC năm gần nhất đã đọc có
  dòng đó (chủ sở hữu chọn phạm vi này); các năm trước chỉ nêu trong chi tiết.
- `equity_outside_profit` nêu thêm BCTC năm y hoặc y + 1 có trình bày lại (kèm trang): phần còn lại có thể là điều chỉnh hồi tố, hoặc VNDirect giữ số trước hay sau khi sửa.

## Không làm
Không đọc thêm trang ngoài 20 trang đầu để lấy thuyết minh (chủ sở hữu chưa chọn), không so số, không ước lượng phần bị sửa.
