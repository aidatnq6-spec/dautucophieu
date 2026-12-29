# Lợi thế thương mại trong Bảng số tài chính (25/11/2026)

Chủ sở hữu duyệt ngày 25/11/2026 (bước 1 của đề xuất). Kaizen từ bài "Tài sản vô hình và lợi thế thương mại" (ví dụ Novaland 31/12/2021: 5.104 tỷ):
lợi thế thương mại chỉ sinh ra khi mua công ty, là phần trả cao hơn tài sản thuần, phân bổ dần tối đa 10 năm (VAS). Doanh nghiệp thường,
dữ liệu công khai, không gọi AI.

## Nguồn
- Thêm dòng (tên kiểm trong `v4/financial_models` ngày 25/11/2026): 12690 lợi thế thương mại (bảng cân đối), 31111 phân bổ lợi thế thương mại
  (lưu chuyển tiền tệ, khoản cộng lại). Đối chiếu NVL 2021: 5.104,0 tỷ (bài: 5.104). `LINES_VERSION` lên 10 (lấy lại lịch sử một lần).
- Dòng phân bổ của VNDirect thường để trống (NVL cũng vậy, dù lợi thế thương mại giảm mỗi năm), nên chỉ hiện để tham khảo, không dùng tính
  "giảm vượt phân bổ". NVL 2025: VNDirect ghi 0 (2024: 2.476 tỷ); hiện đúng số nguồn, đọc thuyết minh để biết đã xóa sổ hay chưa. NVL 2021 trên bảng: 14,6% vốn chủ công ty mẹ, P/B 5,01 → 5,87 lần khi loại lợi thế thương mại.
- 41 mã theo dõi (năm gần nhất): 16 mã có lợi thế thương mại, không mã nào từ 10% vốn chủ.

## Bảng
- Nhóm Tài sản cố định, sau BĐS đầu tư: **Lợi thế thương mại**; **Lợi thế thương mại ÷ vốn chủ công ty mẹ** (%); **Phân bổ lợi thế thương mại
  (dòng tiền)**.
- Nhóm Quy mô và định giá, sau P/B: **P/B loại lợi thế thương mại** = vốn hoá ÷ (vốn chủ công ty mẹ − lợi thế thương mại), quý và năm như P/B.
  Không trừ TSCĐ vô hình: ở Việt Nam chủ yếu là quyền sử dụng đất, tài sản có giá trị thật. Kỳ không có dòng lợi thế thương mại: để trống.
- Ghi chú "Chưa đồng bộ" cho bản ghi trước phiên bản 10.

## Dấu hiệu "Lợi thế thương mại lớn" (bổ sung 25/11/2026, chủ sở hữu duyệt bước 3, chọn ngưỡng 10%)
- Chất lượng báo cáo, sau "Chi phí trả trước tăng nhanh hơn doanh thu". Bản ghi cơ bản lấy thêm theo năm: lợi thế thương mại, vốn chủ sở hữu,
  lợi ích cổ đông không kiểm soát.
- Bật khi lợi thế thương mại năm gần nhất từ **10% vốn chủ công ty mẹ** (vốn chủ − lợi ích cổ đông không kiểm soát). NVL 2021: 14,6%.
- Ý nghĩa: phần trả cao hơn tài sản thuần khi mua công ty; nếu thương vụ không như kỳ vọng, khoản này có thể bị xóa sổ và làm giảm vốn chủ.
  Hiện số hai năm. Nhắc đọc thuyết minh hợp nhất kinh doanh (có thể ghi ở Thương vụ mua bán, sáp nhập).
- Thiếu dòng hoặc vốn chủ công ty mẹ không dương: không đánh giá được. Lợi thế thương mại bằng 0: không bật.
- Chỉ hiện trên trang. Hiện chưa mã nào trong 41 mã theo dõi bật.

## Từ năm 2026: nguồn không tách riêng (29/12/2026, chủ sở hữu duyệt)
- Mẫu bảng cân đối của Thông tư 99 đưa lợi thế thương mại vào nhóm tài sản dài hạn khác. VNDirect trả 0 cho dòng 12690; số thật nằm trong
  12680 "Tài sản dài hạn khác" (đối chiếu BCTC của MSN, KDC, DXG, NVL, VIC, VSC). Phải thu về cho vay (11345, 12140) cũng vậy: trả 0, số thật
  nằm trong đầu tư nắm giữ đến ngày đáo hạn.
- `market/statements.drop_unsplit`, áp khi đọc kho: số 0 của ba dòng này từ kỳ 2026 là **thiếu**, không phải bằng 0. Số khác 0 (công ty còn
  dùng mẫu cũ) giữ nguyên. Lợi thế thương mại bằng 0 khi cả dòng 12680 bằng 0. `LINES_VERSION` lên 24 để lấy dòng 12680. Tệp trong kho giữ
  đúng số nguồn trả về.
- Nhãn "Lợi thế thương mại lớn" từ 2026: cả dòng 12680 dưới 10% vốn chủ công ty mẹ thì chắc chắn không bật; từ 10% thì **chưa đánh giá được**.
  Đo trên 42 mã ở quý 3/2026: 39 mã kết luận được, còn VHM, VIC, KDC.
- P/B loại lợi thế thương mại, lợi thế thương mại ÷ vốn chủ: để trống khi chưa có số từ BCTC (mục dưới). Bảng cân đối rút gọn: gộp vào "Tài sản dài hạn khác" và so với năm
  trước trên cùng cách gộp.
- Nhãn "Tiền tăng vốn chạy vào trả trước, đầu tư, cho vay" và "Dồn tích dịch chuyển": cho vay dài hạn năm trước cộng vào đầu tư dài hạn năm
  trước, để việc chuyển dòng không bị coi là tiền chạy ra.
- Các nhãn và ghi chú coi đầu tư ngắn hạn như tiền (nợ vay ròng, khả năng thanh toán) nhắc rằng từ 2026 dòng đó có thể gồm cả khoản cho vay.

## Lấy lại từ BCTC đã lưu (29/12/2026, chủ sở hữu duyệt bước 2)
- `market/goodwill_notes.py`, chạy cuối `filings-sync` (lượt 20:00 và lượt đọc bù 08:30): với kỳ từ 2026 mà VNDirect không tách, tìm trên trang
  bảng cân đối (có dòng 270, hoặc 260 ở mẫu cũ) của BCTC trong `data/filings/` dòng "Lợi thế thương mại" (mã 279, có công ty ghi 275; mẫu cũ 269).
- **Chỉ nhận khi** số đó, một mình hoặc cộng "Tài sản dài hạn khác" (274) của công ty, đúng bằng dòng 12680 của VNDirect, theo đơn vị của
  BCTC (đồng, nghìn đồng, triệu đồng). OCR sai một chữ số thì không khớp và để trống. Hai cách đọc khác nhau cùng khớp thì không chọn.
- Lưu `data/goodwill-bctc/<MÃ>.json` kèm tên BCTC, trang và số VNDirect đã đối chiếu; VNDirect đổi số thì bỏ và tìm lại. Đặt vào dòng lợi thế
  thương mại lúc đọc kho báo cáo và bản ghi cơ bản; tệp gốc trong `data/statements/` không đổi. Nhãn "Lợi thế thương mại lớn" ghi BCTC và trang.
- Đo trên 42 mã, ba quý đầu 2026 (29/12/2026): 60 kỳ có dòng 12680 khác 0, 42 kỳ khớp.
