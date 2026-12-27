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

## Đọc trọn báo cáo: thuyết minh Số liệu so sánh (chủ sở hữu, 21/12/2026)
- Thử 21/12/2026: 12 bản đang bật đều là bản scan (59–138 trang). OCR trọn 5 bản (95–236 giây mỗi bản): 2 bản sửa số thật (một bản có thuyết minh
  "Số liệu so sánh" với bảng Số đã trình bày / Điều chỉnh / Số trình bày lại), 3 bản chỉ trình bày lại lãi trên cổ phiếu (VAS 30).
- Lượt 20:00, sau ý kiến kiểm toán: BCTC năm gần nhất của mã có cột "(trình bày lại)" được OCR trọn, tối đa 4 bản và 15 phút một đêm (chủ sở hữu chọn),
  mỗi bản tối đa 5 phút; lỗi thì thử lại 3 đêm. Hết giờ giữa chừng (27/12/2026) thì giữ các trang đã đọc trong `data/bctc-text/_dang-doc/` để lượt sau
  đọc tiếp, không tính là một lần lỗi, ghi ở `dang_doc`; lỗi ghi kèm lý do bằng chữ; tệp đã thôi thử được nêu tên ở `da_bo`. Giữ nguyên văn (`toan_van`) các trang ghi trình bày lại ("(trình bày lại)", "Số trình bày lại",
  "đã được trình bày lại theo…", "điều chỉnh hồi tố số liệu…"; không tính "phi hồi tố", chính sách "điều chỉnh hồi tố những giá trị tạm thời", hay
  "trình bày tại" bị OCR đọc thành "lại") và trang thuyết minh có số thứ tự mang tên "Số liệu so sánh" cùng trang sau nó.
- Trang có nhắc lãi trên cổ phiếu tính là trình bày lại EPS (kể cả tiêu đề cột của báo cáo kết quả kinh doanh). Báo cáo chỉ trình bày lại EPS thì
  nhãn tắt, chi tiết ghi "chỉ trình bày lại lãi trên cổ phiếu" kèm trang (chủ sở hữu chọn); có trang khác thì nhãn bật, trích tối đa 2 dòng và
  1.500 ký tự đầu của thuyết minh Số liệu so sánh. Chưa đọc trọn thì giữ cách cũ và ghi "chưa đọc trọn báo cáo".
- Bước `audit-opinions-sync` của lịch 20:00 được 40 phút (trước là 25); cả lượt vẫn dưới giới hạn 90 phút (các lượt 15–20/12/2026 mất 40–67 phút).

## Bảng điều chỉnh (chủ sở hữu, 21/12/2026)
Trên các trang đã đọc trọn, bảng có tiêu đề cột "Số đã trình bày (đã báo cáo) / Điều chỉnh / Số trình bày lại" (OCR có thể dính chữ hoặc lệch dấu) cho
các dòng vốn chủ sở hữu (ngân hàng: vốn và các quỹ), lợi nhuận chưa phân phối, LNTT, LNST, LNST công ty mẹ (ngân hàng mẹ), giữ nguyên số in và đơn vị
trang ghi. Dòng chỉ được nhận khi số đã trình bày + điều chỉnh = số trình bày lại; dòng không khớp được nêu tên, không sửa số. Bản thử 21/12/2026: 3 dòng
khớp, 2 dòng lệch một chữ số do OCR. Tính lúc xem; dòng vốn chủ cũng được nêu trong `equity_outside_profit`.

## P/B tính lại theo vốn chủ đã sửa (chủ sở hữu, 21/12/2026)
Khi bảng điều chỉnh có dòng vốn chủ cộng khớp, dấu hiệu nêu P/B cuối năm so sánh (năm trước năm của BCTC) trên bảng Định giá (`reference.metrics`:
giá cuối năm × số cổ phiếu ÷ vốn chủ VNDirect) và P/B theo số còn lại của bảng, chỉ khi vốn chủ VNDirect năm đó (quy về đơn vị của bảng) đúng bằng
số đã trình bày hoặc số trình bày lại; cùng giá và số cổ phiếu nên P/B theo số kia = P/B × vốn chủ VNDirect ÷ số kia. Kèm mức vốn chủ đổi khi
trình bày lại. Không khớp số nào, hoặc chưa có P/B năm đó, thì nói rõ và không tính. Có trên Định giá và `chat_luong_bao_cao`; nhắc quý không nêu.
Bản thử 21/12/2026: VNDirect giữ số trình bày lại; vốn chủ tăng 0,05% nên hai P/B cùng là 2,37.

## Báo Telegram bảng điều chỉnh (chủ sở hữu, 21/12/2026)
Phần "BCTC trình bày lại có bảng điều chỉnh" của tin Danh mục hôm nay (lượt 20:00, sau bước đọc trọn báo cáo): mỗi mã đang nắm có BCTC năm gần nhất
đã đọc trọn, trình bày lại không chỉ lãi trên cổ phiếu và bảng điều chỉnh có dòng cộng khớp, một dòng gồm các dòng đó (cũ → mới, điều chỉnh, trang,
đơn vị). Mỗi lần đọc trọn chỉ báo một lần (`data/alerts/restatement-tables.json`), chỉ đánh dấu sau khi gửi. Không có P/B trong tin (xem Chất lượng
báo cáo).

## Đọc trọn BCTC bán niên (chủ sở hữu, 21/12/2026)
BCTC bán niên đã soát xét gần nhất, khi mới hơn BCTC năm gần nhất (6 tháng của năm sau) và trang đã giữ có cột trình bày lại (13/60 mã ngày
21/12/2026, 6 tháng 2026), cũng được đọc trọn như báo cáo năm, chung ngân sách 4 bản, 15 phút một đêm, báo cáo năm đọc trước (chủ sở hữu chọn). Đọc
trọn thấy sửa số không chỉ lãi trên cổ phiếu thì dấu hiệu `restated_comparatives` bật (chủ sở hữu chọn), bán niên nêu trước báo cáo năm trong chi tiết,
kèm bảng điều chỉnh và P/B cuối năm trước (cột đầu kỳ của bảng cân đối bán niên là 31/12 năm trước); tin Telegram cũng báo bán niên. Chưa đọc trọn thì
chỉ nêu, không bật.
`equity_outside_profit` của năm y cũng nêu BCTC bán niên 6 tháng y hoặc y + 1 có trình bày lại (bán niên sửa vốn chủ 31/12 năm trước nó, tức vốn chủ đầu
hoặc cuối năm y), trừ bản đã đọc trọn mà chỉ sửa lãi trên cổ phiếu, kèm dòng vốn chủ của bảng điều chỉnh nếu đọc được (chủ sở hữu, 21/12/2026).
