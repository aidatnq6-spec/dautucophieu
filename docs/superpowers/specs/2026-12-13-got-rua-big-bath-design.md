# Năm gột rửa (Take a Big Bath)

Ngày: 13/12/2026. Chủ sở hữu chọn ngưỡng cùng ngày. Đây là một dấu hiệu trong Chất lượng báo cáo, ở bước 2 (Khoanh vùng, nhánh dìm lãi), cho các mã phi tài chính.

## Vì sao

Behind the Numbers buổi 4, mục 3: *Take a Big Bath* là dồn mọi khoản lỗ, ghi giảm và xóa sổ tài sản kém chất lượng vào một kỳ. Doanh nghiệp thường làm vậy khi ban lãnh đạo mới tiếp quản, hoặc khi đằng nào cũng lỗ. Bảng cân đối được dọn sạch, nên lợi nhuận các năm sau so với một nền thấp và ít khấu hao hơn.

Ví dụ trong bài là HNG khi THACO tiếp quản: ban lãnh đạo mới xóa sổ 2.400 tỷ chi phí chuyển đổi vườn cây (cao su sang cây ăn trái) đã treo ở xây dựng cơ bản dở dang. Số VNDirect khớp:

| HNG | 2019 | 2021 | 2022 |
|---|---|---|---|
| Chi phí khác (22900) | 1.638 tỷ | 129 tỷ | 2.388 tỷ |
| Lợi nhuận khác (23900) | −1.408 tỷ | −124 tỷ | −2.258 tỷ |
| Lợi nhuận trước thuế | −2.375 tỷ | −1.299 tỷ | −3.566 tỷ |
| Tổng tài sản cuối năm trước | 30.532 tỷ | 24.670 tỷ | 14.017 tỷ |

Năm 2022 lỗ khác bằng 16,1% tổng tài sản cuối 2021.

Bài nói HNG có lãi trở lại từ nửa sau 2023. Nhưng số cả năm trên VNDirect vẫn lỗ: 2023 lỗ 1.110 tỷ, 2024 lỗ 1.282 tỷ, 2025 lỗ 980 tỷ (lợi nhuận trước thuế). Vì vậy dấu hiệu không giả định lãi sẽ bật lên sau năm gột rửa. Nó chỉ chỉ ra năm đó và liệt kê lợi nhuận trước thuế các năm sau để người đọc tự so.

## Nguồn

Báo cáo năm VNDirect đã lưu (`data/statements`, phần `years`): lợi nhuận khác (`other_profit`, 23900), tổng tài sản (`total_assets`) và lợi nhuận trước thuế (`pbt`). Không có dòng mới, nên không tăng `LINES_VERSION`.

Nguồn không có thuyết minh chi phí khác, tức không biết khoản nào bị xóa sổ; phải đọc thuyết minh. Khoản xóa sổ ghi qua giá vốn hay chi phí quản lý (như dự phòng) không nằm trong dòng lợi nhuận khác, nên dấu hiệu này không bắt được.

## Cách tính

Cửa sổ là 5 năm, kết thúc ở năm gần nhất có lợi nhuận khác.

- Một năm là năm gột rửa khi lợi nhuận khác âm và phần lỗ ≥ 5% tổng tài sản cuối năm trước (chủ sở hữu chọn).
- Năm đó không cần lỗ trước thuế (chủ sở hữu chọn): một khoản xóa sổ lớn vẫn là gột rửa dù kinh doanh chính đủ bù.
- Bật khi có ít nhất một năm gột rửa trong cửa sổ.
- Chi tiết khi bật, lấy năm lỗ khác lớn nhất (tính theo tỷ lệ):
  - lỗ khác, tỷ lệ so với tổng tài sản cuối năm trước;
  - lợi nhuận trước thuế của năm đó;
  - lợi nhuận trước thuế từng năm sau đó trong cửa sổ;
  - các năm gột rửa khác nếu có.
- Chi tiết khi tắt: năm có lỗ khác lớn nhất và tỷ lệ của nó, hoặc "không năm nào lỗ khác".

Các trường hợp không đánh giá được (không bật, không tắt):

- Không có năm nào có lợi nhuận khác.
- Không có năm gột rửa mà có năm trong cửa sổ thiếu lợi nhuận khác hoặc tổng tài sản cuối năm trước (hay tổng tài sản đó không dương): ghi "Thiếu …" kèm năm; không lấp số.

Ngân hàng, công ty chứng khoán và bảo hiểm không xét (cùng nhóm với các dấu hiệu quý).

## Số đếm ngày 13/12/2026

Đếm trên 42 mã đang theo dõi, từ `data/statements`, chỉ đếm số mã:

- Ngưỡng 5% tổng tài sản: 0 mã bật trong 2021–2025.
- Đã đếm thử: 2% tổng tài sản 1 mã, 3% 0 mã, 10% hay 20% doanh thu 1 mã; lỗ trước thuế ≥ 3% tổng tài sản 1 mã.

Danh mục đang theo dõi hầu như không có năm gột rửa; dấu hiệu chủ yếu có ích khi xem một mã mới.
