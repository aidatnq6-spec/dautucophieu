# Lãi đầu tư không về tiền

Ngày: 13/12/2026. Chủ sở hữu chọn ngưỡng cùng ngày. Đây là một dấu hiệu trong Chất lượng báo cáo, ở bước 3 (Dồn tích), cho các mã phi tài chính.

## Vì sao

Khi đọc thuyết minh KDH (bán niên 2026), thấy một khoản lãi không đi kèm tiền:

- Khi mất quyền kiểm soát Bình Trưng Mới, KDH ghi 874,7 tỷ lãi tài chính.
- Khoản lãi này được chuyển từ lợi nhuận giữ lại của năm trước.
- Tiền thu hồi góp vốn trong quý lại âm (−562,5 tỷ), vì tiền mặt của công ty con đi theo công ty con.

Các dấu hiệu năm không bắt được ca này:

- Báo cáo năm 2026 chưa có.
- Dấu hiệu "Thu nhập tài chính chưa thu được tiền" chỉ so tiền lãi, cổ tức nhận với doanh thu tài chính của năm.

## Nguồn

Báo cáo lưu chuyển tiền tệ gián tiếp theo quý của VNDirect (`data/statements`). `LINES_VERSION` tăng lên 18 với ba dòng mới:

| Mã dòng | Tên | Khóa |
|---|---|---|
| 31110 | Lãi, lỗ từ hoạt động đầu tư (lãi mang dấu âm) | `invest_gain` |
| 32600 | Tiền thu hồi đầu tư góp vốn vào đơn vị khác | `equity_back` |
| 32200 | Tiền thu từ thanh lý, nhượng bán TSCĐ và các tài sản dài hạn khác | `asset_sale_cash` |

Các dòng đã có từ trước: lãi công ty liên kết (`associates`), tiền thu lãi, cổ tức và lợi nhuận được chia (`interest_received`), lợi nhuận trước thuế (`pbt`).

## Cách tính

Cửa sổ là 4 quý liền nhau, kết thúc ở quý gần nhất có dòng 31110.

- Lãi đầu tư = −(tổng dòng 31110) − tổng lãi công ty liên kết. Chủ sở hữu chọn trừ lãi liên kết ra. Lý do: lãi liên kết ghi theo vốn chủ, chưa chia cổ tức, là chuyện khác và dễ bật thường xuyên.
- Tiền thu về từ đầu tư = tổng (thu hồi góp vốn + thanh lý tài sản + lãi và cổ tức nhận), cộng đúng như nguồn ghi, kể cả số âm.
- Bật khi cả hai điều kiện đúng:
  - lãi đầu tư ≥ 20% lợi nhuận trước thuế 4 quý;
  - tiền thu về < 50% lãi đầu tư.
- Chi tiết nêu: từng phần, tỷ lệ so với lợi nhuận trước thuế, và quý có lãi đầu tư lớn nhất.

Các trường hợp không đánh giá được (không bật, không tắt):

- Một trong sáu dòng thiếu ở quý nào: ghi "Thiếu …" kèm quý; không lấp số.
- Lợi nhuận trước thuế 4 quý không dương.
- Mã còn bản lưu cũ hơn phiên bản dòng 18: ghi "Chưa đồng bộ"; lượt 20:00 lấy lại toàn bộ lịch sử của mã.

## Số đếm ngày 13/12/2026

Đếm trên 42 mã phi tài chính đang theo dõi, số VNDirect đọc trực tiếp, không ghi vào `data/`:

- 1 mã bật: KDH, Q4/2025–Q3/2026.
  - Lãi đầu tư trên lưu chuyển tiền tệ 1.346 tỷ; trừ lãi liên kết 133 tỷ còn 1.213 tỷ, bằng 52,1% lợi nhuận trước thuế 2.330 tỷ.
  - Tiền thu về −529 tỷ.
- 40 mã tắt.
- 1 mã không đánh giá được, vì VNDirect thiếu lưu chuyển tiền tệ quý 1/2026.

Các ngưỡng khác đã đếm thử:

- Lãi ≥ 10% hoặc ≥ 30% lợi nhuận trước thuế: kết quả như nhau, vẫn 1 mã bật.
- Nếu tính cả lãi liên kết: 2 mã bật.
- Nếu dùng năm 2025 thay cho 4 quý: không mã nào bật.
