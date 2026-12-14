# Thu nhập khác bất thường lớn (Chất lượng báo cáo)

Ngày: 14/12/2026. Chủ sở hữu chọn cách tính "tổng 4 quý" và ngưỡng 20% (AskUserQuestion, cùng ngày).

## Vì sao

Khi đọc BCTC quý 3/2026 của KDH (thuyết minh 30, tr.44), lợi nhuận khác của quý là 126,6 tỷ, gần như toàn bộ đến từ "Bồi thường chấm dứt hợp đồng" 129,4 tỷ, khoản BCTC không giải thích thêm. Tính chung 9 tháng, ba khoản một lần chiếm 97% lợi nhuận trước thuế 1.346,8 tỷ: lãi thoái vốn 896,3 tỷ, lãi mua rẻ An Lập 285,2 tỷ và khoản bồi thường này. Dấu hiệu "Lãi đầu tư không về tiền" bắt được hai khoản đầu nhưng không bắt được khoản bồi thường, vì khoản đó không nằm ở hoạt động đầu tư.

## Nguồn

Kết quả kinh doanh VNDirect (modelType 2): 21900 "Thu nhập khác", 22900 "Chi phí khác" (đã kiểm trong `v4/financial_models` ngày 14/12/2026). Số KDH Q1/2026 (290.522.347 nghìn đồng) và Q3/2026 (141.432.614 nghìn đồng) khớp với BCTC. Hai dòng mới tên `other_income`, `other_expense`; `LINES_VERSION` 19 → 20, nên lượt đồng bộ sau lấy lại lịch sử của mã.

## Quy tắc

- id `other_income_large`, nhãn "Thu nhập khác bất thường lớn", thuộc bước 3 "Dồn tích", đứng sau `divest_gain_no_cash`. Chỉ áp dụng cho doanh nghiệp phi tài chính.
- Xét 4 quý gần nhất, tính đến quý mới nhất có thu nhập khác. Thiếu thu nhập khác hay lợi nhuận trước thuế ở quý nào thì không đánh giá được và ghi rõ quý thiếu.
- Tổng thu nhập khác 4 quý dưới 10 tỷ: không bật.
- Tổng lợi nhuận trước thuế 4 quý không dương: không đánh giá được (giống "Lãi đầu tư không về tiền").
- **Bật** khi tổng thu nhập khác 4 quý từ **20%** tổng lợi nhuận trước thuế 4 quý.
- Chi tiết ghi: thu nhập khác và tỷ lệ trên lợi nhuận trước thuế; chi phí khác và lợi nhuận khác của 4 quý (nếu đủ số); quý có thu nhập khác lớn nhất và tỷ lệ của nó trên lợi nhuận trước thuế của quý đó.
- Dùng số gộp (thu nhập khác), không dùng lợi nhuận khác ròng, vì một khoản thu lớn có thể bị chi phí khác che bớt.

## Số mã bật

Trên 42 mã phi tài chính trong kho (số VNDirect ngày 14/12/2026): 8 mã bật, trong đó có KDH (475 tỷ, bằng 20,4% lợi nhuận trước thuế 4 quý).

## Ngoài phạm vi

Không đọc từng khoản trong thuyết minh (VNDirect không tách). Không tách từng khoản của thu nhập khác trong Bảng số tài chính.

## Bảng số tài chính (bổ sung cùng ngày, chủ sở hữu chọn "2")

Nhóm "Tài chính và khác" có thêm ba dòng ngay dưới "LN khác", ở cả bảng quý và bảng năm: "trong đó: thu nhập khác" (21900), "chi phí khác" (22900, số dương như VNDirect) và "Thu nhập khác ÷ lợi nhuận trước thuế" của chính kỳ đó (để trống khi lợi nhuận trước thuế không dương). Dòng không có số ở mọi kỳ thì không hiện, như các dòng khác.
