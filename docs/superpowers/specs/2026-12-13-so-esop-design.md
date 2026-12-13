# Sổ ESOP nhập tay — thiết kế

Ngày: 13/12/2026. Đề xuất 4 của kaizen từ bài "Behind the Numbers" buổi 2 (Long Phan, kế toán điều tra), mục 2.2: cổ phiếu ESOP bán cho
người lao động dưới thị giá là lương thưởng trả bằng cổ phiếu. Chuẩn mực Việt Nam (VAS) không ghi phần chênh lệch vào chi phí, IFRS 2 thì
bắt buộc ghi, nên lợi nhuận theo VAS cao hơn bản chất (ví dụ trong bài: giá ESOP 10.000 đồng, thị giá 110.000 đồng, chênh 2.500 tỷ so với
lợi nhuận 4.800 tỷ; bài không nêu tên mã nên không đối chiếu được với số thật).

## Đã dò (13/12/2026)

- Kho không có số lượng hay giá phát hành ESOP: lịch sự kiện VNDirect chỉ có tiêu đề lấy ý kiến cổ đông; `share_issues` chỉ phân biệt
  cổ phiếu thưởng và đợt huy động. Vì vậy phải nhập tay.
- Giá ngày đã lưu (`data/price-history`) là giá điều chỉnh, không dùng được cho thị giá ngày phát hành. API công khai VNDirect
  `v4/stock_prices` có `close` (giá chưa điều chỉnh, nghìn đồng) theo từng ngày: FPT 03/06/2024 `close` 136,9, `adClose` 87,823.

## Thiết kế (chủ sở hữu chọn 13/12/2026)

- **Sổ ESOP trên trang hồ sơ mã** (mã đang theo dõi): mỗi đợt có năm tài chính, ngày phát hành, số cổ phiếu, giá phát hành (đồng), thị giá
  (đồng), nguồn của thị giá, nguồn văn bản. Lưu trong kho cá nhân (`settings/esop_<MÃ>`, API `/internal/esop/<MÃ>`), không gửi đi đâu.
- **Thị giá:** để trống thì khi lưu, ứng dụng lấy giá đóng cửa chưa điều chỉnh của VNDirect **đúng ngày đã nhập**
  (`vndirect_market.unadjusted_close`); ngày không có phiên thì từ chối và nói rõ, không lấy ngày gần nhất; VNDirect không trả lời thì
  báo để thử lại hoặc nhập tay. Thị giá do chủ sở hữu tự nhập ghi nguồn "Nhập tay". Sửa một đợt có giá VNDirect thì ô thị giá để trống
  để đọc lại giá theo ngày mới.
- **Theo năm:** chi phí ESOP = số cổ phiếu × (thị giá − giá phát hành), cộng theo năm tài chính, đặt cạnh LNST năm đó từ dữ liệu cơ bản
  đã lưu, kèm LNST nếu ghi khoản này vào chi phí (chưa tính thuế, vì không đoán thuế). Thiếu thị giá hay LNST thì nói rõ, không tính.
- **Nhãn `esop_cost` "Chi phí ESOP lớn so với lợi nhuận"** trong Chất lượng báo cáo (mọi ngành), bước 1 Động cơ của quy trình điều
  tra 5 bước: xét các năm có đợt trong 3 năm gần nhất (tính đến năm báo cáo mới nhất); **báo khi chi phí từ 10% LNST năm** (chủ sở hữu
  chọn) hoặc LNST không dương mà có chi phí. Có năm thiếu số mà không năm nào bật: chưa đánh giá. Chỉ có đợt cũ hơn: không báo, nêu năm
  của đợt gần nhất. Mã chưa nhập đợt nào: không có nhãn. Hiện trên bảng Định giá; công cụ MCP không có (số nhập tay nằm trong kho cá nhân).

## Không làm

- Không đoán số cổ phiếu ESOP từ thay đổi số lưu hành, không đọc tự động nghị quyết hay báo cáo kết quả phát hành.
- Không phân bổ chi phí theo thời gian hạn chế chuyển nhượng (IFRS 2 phân bổ theo thời gian phục vụ); ghi trọn vào năm tài chính của đợt.
