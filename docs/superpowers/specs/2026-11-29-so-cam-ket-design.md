# Sổ cam kết và nợ tiềm tàng (nhập tay) — thiết kế

Ngày: 29/11/2026. Đây là bước 4 của kaizen từ bài "Thuyết minh gián tiếp là gì" và đề xuất 1 của bài "Các khoản nợ tiềm tàng và các khoản cam kết" (khóa Đọc BCTC, phần III). Chủ sở hữu chọn ngày 29/11/2026.

## Vì sao

VNDirect không có số cam kết, tiền thuê theo kỳ hạn, nợ tiềm tàng hay giao dịch với bên liên quan. Các số này nằm trong thuyết minh gián tiếp, thường chỉ đủ trong báo cáo năm. Khối "Thuyết minh gián tiếp" đã tìm sẵn các mục đó. Sổ này để chủ sở hữu chép số từ đó ra, theo từng năm. Ứng dụng chỉ tính từ số đã nhập, không đoán hay lấp chỗ trống.

## Ví dụ từ bài học (VIC 2021, thuyết minh 39, tỷ đồng)

| Nội dung | Số |
|---|---|
| Cam kết đầu tư xây dựng | 28.396 (đầu năm 24.773) |
| Tiền thuê phải trả (đi thuê) | dưới 1 năm 724, 1–5 năm 3.347, trên 5 năm 15.873, tổng 19.944 |
| Tiền thuê sẽ thu (cho thuê) | dưới 1 năm 4.800, 1–5 năm 8.799, trên 5 năm 7.060, tổng 20.659 |

## Thiết kế

### Lưu trữ

- Kho cá nhân trên máy: `settings/commitment_book_<MÃ>`, có số phiên bản như Sổ phải thu bên liên quan.
- Chỉ cho mã đang theo dõi. Số do chủ sở hữu nhập, không gửi đi đâu.

### Một năm gồm

- `source`: nguồn, bắt buộc. Ví dụ: "BCTC hợp nhất 2021, thuyết minh 39".
- Các ô số, tỷ đồng, không âm, ô nào cũng có thể bỏ trống:
  - `capital`: cam kết vốn, tức đầu tư, xây dựng, mua sắm tài sản. `capital_prior`: số đầu năm của cùng ô, ghi trong cùng thuyết minh.
  - `lease_pay_lt1`, `lease_pay_1to5`, `lease_pay_gt5`, `lease_pay_total`: tiền thuê tối thiểu phải trả, khi công ty đi thuê.
  - `lease_recv_lt1`, `lease_recv_1to5`, `lease_recv_gt5`, `lease_recv_total`: tiền thuê tối thiểu sẽ thu, khi công ty cho thuê.
  - `related_sales`: doanh thu bán cho bên liên quan trong năm. `related_purchases`: giá trị mua từ bên liên quan.
- `contingent`: nợ tiềm tàng, tối đa 10 dòng. Mỗi dòng có mô tả (tối đa 300 ký tự) và số tiền nếu thuyết minh có nêu. Không có số thì để trống, không đoán.
- Phải có ít nhất một ô số hoặc một dòng nợ tiềm tàng.

### Kiểm tra khi lưu

- Một lịch tiền thuê có đủ ba kỳ hạn và có tổng thì ba kỳ hạn phải cộng ra tổng. Cho lệch tối đa 1 tỷ hoặc 0,5% tổng, lấy mức lớn hơn, vì các phần thường đã làm tròn.
- Lệch quá mức đó thì không lưu. Thông báo ghi rõ tổng các phần và tổng đã nhập.

### Ứng dụng tính, chỉ từ số đã nhập

- **Tổng mỗi lịch tiền thuê:** lấy tổng đã nhập. Không nhập tổng thì cộng các phần, khi đủ ba kỳ hạn.
- **Chênh lệch tiền thuê** (tiền thu trừ tiền trả): tính cho từng kỳ hạn có cả hai số, và cho tổng. Với VIC 2021: +4.076, +5.452, −8.813, tổng +715.
- **Mức thay đổi của cam kết vốn:**
  - so với `capital_prior` nếu có (VIC: +14,6%);
  - không có thì so với năm liền trước đã nhập;
  - ghi rõ đang so với số nào.
- **Doanh thu từ bên liên quan / doanh thu thuần của năm:** doanh thu thuần lấy từ báo cáo VNDirect đã lưu (`data/statements`). Chưa có doanh thu của năm đó thì để trống và ghi lý do.

### API và web

- **API:** `GET /internal/commitment-book/{MÃ}`, `PUT /internal/commitment-book/{MÃ}/{năm}` và `POST /internal/commitment-book/{MÃ}/{năm}/delete`. Cả ba có `expected_version` và `request_id`, như Sổ phải thu bên liên quan.
- **Web:** khối "Sổ cam kết và nợ tiềm tàng" trên trang mã, ngay sau khối Thuyết minh gián tiếp.
  - Mỗi năm đã nhập hiện thành một bảng, kèm các số ứng dụng tính.
  - Có một form nhập hoặc sửa một năm.

## Không làm (để bước sau)

- Dòng "Vay nếu tính cả tiền thuê phải trả" trong Bảng số tài chính (đề xuất 2 của bài 2).
- Dấu hiệu trong Chất lượng báo cáo. Ngưỡng do chủ sở hữu chọn sau khi đã nhập vài mã.
- Đọc giúp từ PDF.

## Các cách đã cân nhắc

- **Nối thêm cột vào Sổ phải thu bên liên quan.** Bỏ, vì sổ đó đi theo từng khoản phải thu, còn sổ này đi theo từng năm và từng loại cam kết.
- **Một sổ riêng theo năm.** Chọn cách này.

## Phụ lục 29/11/2026: "Vay nếu tính cả tiền thuê" trong Bảng số tài chính

Đây là đề xuất 2 của bài 2. Chủ sở hữu chọn làm ngày 29/11/2026.

- **Nơi hiện:** bảng theo năm của doanh nghiệp thường, ngay dưới dòng "Vay / vốn chủ". Thêm hai dòng thụt lề:
  - "Tiền thuê phải trả (sổ cam kết, chưa chiết khấu)": tổng tiền thuê phải trả của năm, lấy từ sổ. Đó là tổng đã nhập, không nhập thì là tổng ba kỳ hạn.
  - "Vay + tiền thuê phải trả / vốn chủ (chưa chiết khấu)": (vay ngắn hạn + vay dài hạn + tiền thuê phải trả) chia vốn chủ sở hữu, dùng cùng vốn chủ với dòng "Vay / vốn chủ".
- **Chỉ có ở năm đã nhập.** Năm khác để trống. Bảng theo quý không có hai dòng này, vì sổ ghi theo năm. Mã chưa nhập năm nào thì không hiện hai dòng.
- **Ý nghĩa:** đây là cách đọc gần đúng IFRS 16 như bài học nói. Số chưa chiết khấu về hiện giá, nên lớn hơn nợ thuê thật theo IFRS 16.
- **Khi không đọc được kho cá nhân:** bảng vẫn hiện như cũ, không có hai dòng này.
- **Phạm vi:** chỉ Bảng số tài chính của trang mã. Đèn chỉ báo sớm, So sánh cùng ngành và dữ liệu công khai cho MCP không đọc sổ.
