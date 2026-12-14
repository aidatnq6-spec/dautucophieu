# Lãi vay ghi nhận mà không trả

Ngày: 14/12/2026. Chủ sở hữu chọn ngưỡng cùng ngày. Gồm ba dòng mới trên Bảng số tài chính và một dấu hiệu trong Chất lượng báo cáo, ở bước 1 (Động cơ, cạnh "Khả năng trả lãi thấp"), cho các mã phi tài chính.

## Vì sao

Behind the Numbers buổi 4, mục 7 và 10.2: lợi nhuận kế toán có thể bị điều chỉnh, nhưng nghĩa vụ trả lãi vay thì không giấu lâu được. Doanh nghiệp vẫn ghi chi phí lãi vay vào kết quả kinh doanh nhưng gần như không trả bằng tiền; phần chưa trả dồn thành chi phí phải trả. Ví dụ trong bài là HAG cuối 2021: nợ vay 8.285 tỷ, lãi vay phải trả tích tụ 3.452 tỷ (thuyết minh 20).

Số VNDirect khớp (tỷ đồng):

| HAG | 2020 | 2021 | 2022 |
|---|---|---|---|
| Chi phí lãi vay (22510) | 1.254 | 972 | 793 |
| Tiền lãi vay đã trả (31170) | −1.130 | −66 | −63 |
| Chi phí phải trả ngắn hạn (13160) | 2.864 | 3.089 | 3.858 |
| Chi phí phải trả dài hạn (13312) | 1.174 | 654 | 490 |
| Nợ vay (13110 + 13340) | 18.103 | 8.287 | 8.165 |

Năm 2021 HAG trả 6,8% chi phí lãi vay. Chi phí phải trả 3.743 tỷ gồm cả 3.452 tỷ lãi vay phải trả của bài; nguồn không tách riêng phần lãi vay.

## Nguồn

Báo cáo VNDirect (`data/statements`), ba dòng mới, tên kiểm trong `v4/financial_models` ngày 14/12/2026:

- 31170 Tiền lãi vay đã trả (lưu chuyển tiền tệ gián tiếp, số âm) → `interest_paid`
- 13160 Chi phí phải trả (ngắn hạn) → `accrued_st`
- 13312 Chi phí phải trả dài hạn → `accrued_lt`

`LINES_VERSION` lên 19; mã lưu với bản cũ lấy lại toàn bộ lịch sử ở lượt 20:00 kế tiếp.

Tiền lãi vay đã trả gồm cả lãi vay vốn hóa (không nằm trong chi phí lãi vay), nên doanh nghiệp vốn hóa nhiều lãi có tỷ lệ cao hơn thực tế, không thấp hơn: dấu hiệu không bật nhầm vì vốn hóa.

## Bảng số tài chính

Nhóm **Nợ vay**, sau "Khả năng trả lãi":

- **Tiền lãi vay đã trả (dòng tiền)**: số của kỳ, âm như nguồn.
- **Lãi vay đã trả ÷ chi phí lãi vay**: số của kỳ; chi phí lãi vay không dương thì để trống (như "Thuế đã nộp ÷ chi phí thuế").
- **Chi phí phải trả ngắn hạn** và **Chi phí phải trả dài hạn**: số cuối kỳ, mỗi dòng riêng (không cộng khi thiếu một phần).

## Dấu hiệu "Lãi vay ghi nhận mà không trả"

Cửa sổ là 5 năm, kết thúc ở năm gần nhất có tiền lãi vay đã trả.

- Chỉ xét năm có chi phí lãi vay từ 10 tỷ.
- Một năm bật khi tiền lãi vay đã trả dưới 50% chi phí lãi vay (chủ sở hữu chọn; 3 trong 42 mã đang theo dõi bật ít nhất một năm 2021–2025, 1 mã ở năm 2025).
- Bật khi có ít nhất một năm bật trong cửa sổ.
- Chi tiết khi bật, lấy năm có tỷ lệ thấp nhất: chi phí lãi vay, tiền đã trả, tỷ lệ, chi phí phải trả cuối năm (ngắn hạn, dài hạn) và nợ vay cuối năm; các năm bật khác nếu có.
- Chi tiết khi tắt: năm có tỷ lệ thấp nhất và tỷ lệ của nó, hoặc "không năm nào chi phí lãi vay từ 10 tỷ".
- Không đánh giá: mã lưu trước `LINES_VERSION` 19 ("Chưa đồng bộ…"), chưa năm nào có tiền lãi vay đã trả, năm có chi phí lãi vay từ 10 tỷ mà thiếu tiền lãi vay đã trả.

## Không làm

- Không tách lãi vay phải trả khỏi chi phí phải trả (nguồn không có; phải đọc thuyết minh).
- Không xét theo quý: lãi trả theo kỳ hạn (6 tháng, 1 năm) làm tỷ lệ một quý dao động mạnh.
