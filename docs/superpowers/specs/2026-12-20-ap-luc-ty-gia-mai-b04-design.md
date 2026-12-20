# Áp lực tỷ giá và cán cân thanh toán (MAI buổi 4), 20/12/2026

Chủ sở hữu chọn bước 1, 2, 3 trong bốn bước đề xuất, với các nhãn và ngưỡng dưới đây. Bước 4 (chênh lệch lạm phát Việt Nam–Mỹ) duyệt sau đó cùng ngày, xem mục cuối. Không làm dự phóng CPI, GDP của bài vì phải ước lượng.

Câu hỏi cần trả lời: tỷ giá căng do nền tảng xấu đi hay do tiền nằm ngoài thống kê.

## Nhãn và ngưỡng chủ sở hữu chọn

- Cán cân từng quý, "nền tảng" là vãng lai cộng vốn và tài chính:
  - nền tảng âm: **nền tảng yếu**;
  - nền tảng dương mà cán cân tổng thể âm: **nghi găm giữ, vốn chảy ngầm**;
  - còn lại: **thặng dư**.
- Chênh lệch lãi suất: liên ngân hàng 1 tuần trừ SOFR âm từ 10 trong 20 phiên gần nhất là **áp lực tỷ giá**; dưới 20 phiên thì không gắn nhãn. Bằng 0 không tính là âm.
- Nhãn chung: có một dấu hiệu dẫn dắt (chênh lệch lãi suất, hoặc tỷ giá Vietcombank cách trần dưới 1% như khối Thanh khoản và tỷ giá) là "áp lực", kèm nhãn cán cân của quý mới nhất. "Chưa có áp lực" chỉ khi biết đủ cả hai dấu hiệu.

## Nguồn

- NHNN, trang "Cán cân thanh toán quốc tế": chỉ có quý mới nhất, ra khoảng ba tháng sau khi hết quý. Đọc mỗi ngày một lần vì NHNN trả 403 khi bị hỏi dày.
- IMF, API dữ liệu công khai (`IMF.STA:BOP`, `IMF.STA:IL`): các quý từ 2022 và dự trữ theo tháng (không gồm vàng), chậm khoảng bốn tháng. Đọc mỗi tuần một lần. Trang chính của IMF không cấm đọc tự động các đường dẫn này; máy chủ API không có robots.txt (20/12/2026).
- IMF ghi cán cân tài chính là tài sản trừ nợ, ngược dấu với NHNN: bộ đọc đổi về dấu của NHNN. Cán cân vốn lấy từ dòng gộp vãng lai và vốn của IMF.
- Quý nào các phần cộng lại lệch cán cân tổng thể quá 3 triệu USD thì không nhận. Khi IMF có quý đó, số IMF thay số NHNN vì đã gồm các lần sửa.
- Lưu `data/bop.json`, khóa `bop` trong `macro-sync`, quá 200 ngày từ cuối quý mới nhất là cũ.
- SOFR, liên ngân hàng, tỷ giá: các chuỗi đang có. Mỗi phiên so với SOFR gần nhất trong 5 ngày trước đó, không lấy số của ngày sau.

## Cách đọc

- Lỗi và sai sót của Việt Nam âm ở 18/19 quý từ 2022, nên đặt cạnh trung vị các quý trước thay vì cảnh báo theo dấu như bài.
- Số tháng nhập khẩu: dự trữ chia nhập khẩu hàng hóa và dịch vụ bình quân tháng của quý trọn vẹn gần nhất tính tới tháng đó; thiếu quý đó thì để trống.

## Hiển thị

- Trang Vĩ mô: khối "Áp lực tỷ giá và cán cân thanh toán" (`/internal/macro/fx-pressure`), dòng "Áp lực tỷ giá" trong Bảng tóm tắt vĩ mô.
- MCP: công cụ `ap_luc_ty_gia`. Chỉ mô tả, không dự báo tỷ giá, không khuyến nghị.

## Số thật 20/12/2026

19 quý: 4 nền tảng yếu, 8 nghi găm giữ, 7 thặng dư. Quý III/2026 (NHNN): vãng lai 0,908, tài chính 2,346, lỗi và sai sót −2,809, tổng thể 0,445 tỷ USD. Dự trữ tháng 8/2026: 84,6 tỷ USD, 1,6 tháng nhập khẩu. Chênh lệch 1 tuần ngày 17/12 là −1,12 điểm, âm 2/20 phiên: chưa có áp lực.

## Bước 4: chênh lệch lạm phát Việt Nam – Mỹ (chủ sở hữu duyệt 20/12/2026)

- CPI Việt Nam trừ CPI Mỹ, đều so cùng kỳ. CPI Việt Nam lấy của Cục Thống kê, tháng chưa có thì của World Bank, ghi nguồn từng tháng. CPI Mỹ và USD/VND bình quân tháng (World Bank) là các chuỗi đang có, không thêm nguồn.
- Nhãn trên 12 tháng liền tới tháng mới nhất có cả hai số, cần ít nhất 10 tháng đủ số: Việt Nam cao hơn từ 9 tháng là **bất lợi cho VND về dài hạn**; tối đa 3 tháng là **thuận lợi cho VND về dài hạn**; còn lại **không rõ xu hướng**. Bằng nhau không tính là cao hơn.
- Tháng thiếu để trống kèm lý do. Mỹ không công bố CPI tháng 10/2025 nên tháng 10/2026 cũng không có mức so cùng kỳ.
- Chỉ là bối cảnh: không nằm trong nhãn "Áp lực tỷ giá", không thêm dòng vào Bảng tóm tắt vĩ mô. Trang và công cụ nêu hệ số tương quan với mức đổi USD/VND so cùng kỳ từ 01/2013, tính lại mỗi lần xem.
- Hiện trong khối Áp lực tỷ giá và khóa `lam_phat` của `ap_luc_ty_gia`.
- Số thật 20/12/2026: tháng 11/2026 là 3,14% và 3,68%, chênh −0,54 điểm; 12 tháng có 11 tháng đủ số, Việt Nam cao hơn 10 tháng, bình quân +0,98 điểm: bất lợi cho VND về dài hạn. Tương quan 0,02 (163 tháng).
