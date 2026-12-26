# Bốn việc từ bài Tài chính cá nhân WI buổi 1 (chủ sở hữu duyệt 26/12/2026)

Kaizen từ tài liệu "Quản lý tài chính cá nhân: Wealth Intelligence buổi 1". Dữ liệu cá nhân chỉ tính trên máy, không gửi AI, không nằm trong MCP
công khai. Thiếu số thì ghi thiếu kèm lý do; không ước lượng. Mọi kết quả là so sánh, không phải dự báo hay khuyến nghị.

## 1. Thử mốc tự do bằng lịch sử (khối Mục tiêu dòng tiền thụ động)
- Câu hỏi: rút cố định mỗi tháng theo sức mua (tăng theo CPI) thì vốn có hết trước hạn không, nếu lặp lại lịch sử VN-Index.
- Dữ liệu: giá đóng cửa VN-Index cuối tháng (kho `trend-sources`), CPI bình quân năm của World Bank (FP.CPI.TOTL.ZG, đọc một lần một ngày vào
  `data/macro/vn-cpi-year.json`, giữ nguyên số của nguồn). CPI năm được chia đều theo 12 tháng của năm đó: đây là cách quy đổi, ghi trên trang.
- Cách thử: mỗi tháng của lịch sử là một tháng bắt đầu; đầu tháng rút 1/12 của tỷ lệ rút trên vốn ban đầu, phần còn lại tăng giảm theo VN-Index đã
  trừ lạm phát. Tỷ lệ rút 3, 4, 5, 6, 7%/năm; hạn 10, 15, 20 năm. Kỳ thử bắt đầu từ cuối tháng 12 đầu tiên có đủ dữ liệu đến tháng 12 của năm CPI
  mới nhất; thiếu tháng hoặc năm ở giữa thì không tính và nói thiếu gì.
- Bảng cho mức chi của chủ sở hữu (dòng tiền mong muốn): mỗi tỷ lệ rút cần bao nhiêu vốn, bao nhiêu phần trăm tháng bắt đầu bị hết tiền trong từng hạn,
  lần xấu nhất hết sau bao nhiêu năm và bắt đầu tháng nào. Thêm một dòng "Vốn hiện có" với tỷ lệ rút tương ứng.
- Ghi rõ: chỉ giá, chưa gồm cổ tức, phí, thuế; toàn bộ vốn theo VN-Index; các kỳ chồng lên nhau nên không phải là xác suất.

## 2. Cấp độ tài chính 1–8 (tab Dòng tiền & mục tiêu)
| Cấp | Điều kiện |
|---|---|
| 2 Có khả năng thanh toán | Dòng tiền tháng > 0 |
| 3 Ổn định | Tiền và tương đương tiền (Tiền theo kỳ hạn của Sổ tài sản: rút được ngay và sổ đến hạn trong 3 tháng) ≥ 6 tháng chi tiêu |
| 4 Không nợ | Tài sản ròng > 0 và dư nợ bằng 0 |
| 5 An toàn | Tài sản ròng > 0 và tài sản tài chính ≥ 12 tháng chi tiêu (ghi thêm đã đủ mốc 1, 5, 10 năm nào) |
| 6 Độc lập | Dòng tiền từ tài sản, kể cả tiền thuê, ≥ chi tiêu Mức độc lập (chưa đặt thì chi tiêu hằng tháng) |
| 7 Tự do | Dòng tiền từ tài sản ≥ chi tiêu Mức tự do |
| 8 Hạnh phúc | Chủ sở hữu tự đánh dấu có đóng góp cho cộng đồng |
- Cấp hiện tại là cấp cao nhất mà mọi điều kiện từ cấp 2 trở lên đều đạt. Riêng cấp 4: còn nợ mà tài sản ròng > 0 thì vẫn được xét cấp 5 trở đi và ghi
  "còn nợ" (chủ sở hữu duyệt); tài liệu xếp "Không nợ" trước cấp 5, giữ đúng chữ thì người vay mua nhà dừng ở cấp 3.
- Dòng tiền ≤ 0: tài sản ròng ≤ 0 là cấp 1; tài sản ròng > 0 thì tài liệu không xếp, trang ghi đúng như vậy.
- Thu nhập, chi tiêu: trung bình ba tháng gần nhất đã xong của Thu chi hằng tháng; chưa có thì số nhập ở Sức khỏe tài chính. Ghi nguồn.
- Mỗi điều kiện: đạt, thiếu bao nhiêu, hoặc chưa xét được vì thiếu số nào. Điều kiện chưa xét được chặn các cấp sau, không coi là đạt.
- Lưu theo tháng vào `settings/financial_level` (cấp, còn nợ, ngày) cùng lượt ảnh chụp Tháp tài sản; trang ghi lên, xuống hay giữ so với tháng lưu trước.

## 3. Gia tốc đầu tư (Năm tài chính)
- Gia tốc của một năm = tiền đưa vào đầu tư ÷ thu nhập, chỉ trên các tháng đã xong có Thu chi và không trước tháng đầu của sổ giao dịch.
- Tiền đưa vào đầu tư: nộp trừ rút của sổ giao dịch cộng các lần mua ở Kế hoạch tích sản. Tiền gửi ngân hàng, bất động sản không tính vì Sổ tài sản không có
  ngày nộp; ghi rõ.
- So với năm liền trước và mốc tăng ít nhất 1 điểm phần trăm. Ghi số tháng của mỗi năm; thiếu năm trước thì không so.

## 4. Rà soát 6 tháng (Năm tài chính)
- Kỳ: 6 tháng đã xong gần nhất; sổ giao dịch mới hơn thì từ cuối tháng đầu tiên của sổ, ghi đúng số tháng.
- Kế hoạch: giá trị đầu kỳ tăng theo tỷ suất giả định của Mục tiêu dòng tiền thụ động, cộng mức Góp vốn đều cuối mỗi tháng. Phần lệch so với kế hoạch tách thành ba
  phần cộng lại đúng bằng phần lệch:
  - thị trường: nếu toàn bộ tiền ở VN-Index thì lãi bao nhiêu, trừ lãi theo kế hoạch (khách quan);
  - chọn mã và quản trị danh mục: lãi thật trừ lãi nếu ở VN-Index (chủ quan);
  - góp vốn: tiền góp thật trừ tiền góp theo kế hoạch (chủ quan).
- Đặt cạnh: CPI mới nhất so với lạm phát giả định (khách quan); tỷ lệ tiết kiệm của kỳ so với mục tiêu năm (chủ quan).
- Lệch dưới kế hoạch: phần âm lớn hơn thuộc khách quan thì gợi ý xem lại mục tiêu; thuộc chủ quan thì xem lại cách làm. Không dưới kế hoạch thì không gợi ý.

## Thứ tự
1 → 2 → 3 → 4, mỗi phần một nhánh nối tiếp, TDD, verify ở nhánh cuối rồi merge.

## Đã làm (26/12/2026)
- Phần 1: `market/vn_cpi_year.py`, `domain/withdrawal_history.py`, `withdrawal-history.tsx`.
- Phần 2: `domain/financial_level.py`, `services/financial_level.py`, `/internal/financial-level`, `financial-level.tsx`; dấu đánh cấp 8 ở `settings/financial_level_gives`.
- Phần 3: `domain/invest_rate.py`, `services/plan_review.py`, `/internal/invest-rate`, `invest-rate.tsx`.
- Phần 4: `domain/half_review.py`, `/internal/half-review`, `half-review.tsx`. Chưa đặt Góp vốn đều thì bỏ phần góp vốn; chưa đặt tỷ suất thì dùng lãi tiền gửi 12 tháng và ghi rõ.

## 5. Nhắc qua Telegram (chủ sở hữu chọn 26/12/2026)
- Hai mục trong Việc tài chính hôm nay, không ghi số tiền, chỉ gửi khi đang bật gửi theo lịch.
- Cấp độ đổi: nhắn khi cấp mới còn nguyên ở lượt lưu của ngày thứ hai, để giá dao động quanh ngưỡng không gây tin qua lại. Lần đầu chỉ ghi lại; ngày không xếp được cấp
  thì bỏ qua; gửi lỗi thì hôm sau thử lại. Cấp đã báo và cấp đang chờ nằm trong `settings/financial_level`.
- Rà soát 6 tháng: một tin trong tháng 1 và một tin trong tháng 7, kèm kết luận (đúng kế hoạch, do thị trường, do cách làm). Chưa có VN-Index của tháng vừa xong thì chờ tối đa 5 ngày
  rồi vẫn nhắc; chưa có sổ giao dịch thì không nhắc. Tháng đã nhắc ở `settings/half_review_reminded`.
