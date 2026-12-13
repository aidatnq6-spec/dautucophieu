# Kết luận soát xét bán niên — thiết kế

Ngày: 13/12/2026. Tiếp theo nhãn Ý kiến kiểm toán (`2026-12-13-y-kien-kiem-toan-design.md`): BCTC bán niên được kiểm toán viên soát xét
khoảng 45 ngày sau 30/6, sớm hơn ý kiến kiểm toán năm khoảng nửa năm. Kết luận soát xét không phải chấp nhận toàn phần là dấu hiệu sớm.

## Đã dò (13/12/2026)

- CafeF `FileBCTC.ashx` ghi BCTC bán niên đã soát xét ở kỳ `Q2/<năm>`, tên có "(đã soát xét)", có bản hợp nhất và công ty mẹ; có mã chưa
  có bản năm 2026.
- Báo cáo soát xét luôn có câu "Theo đó, chúng tôi không đưa ra ý kiến kiểm toán" (phạm vi hẹp hơn kiểm toán): nếu đọc như báo cáo năm,
  câu này bị nhận nhầm là từ chối. Kết luận dùng chữ "kết luận": "Kết luận của Kiểm toán viên … chúng tôi không thấy có vấn đề gì khiến
  chúng tôi cho rằng …" (chấp nhận), "Kết luận ngoại trừ", "Kết luận trái ngược", "Từ chối đưa ra kết luận … chúng tôi không đưa ra kết luận".
- Đọc thử 13 báo cáo thật bằng bộ đọc mới: 1 ngoại trừ (DRH 6 tháng 2025), 1 từ chối đưa ra kết luận (TTF 6 tháng 2026), 10 chấp nhận
  (3 có vấn đề cần nhấn mạnh về khả năng hoạt động liên tục), 1 không nhận ra (chữ OCR quá mờ). 1 tệp không thấy báo cáo soát xét trong
  20 trang đầu.

## Thiết kế

- **Lấy:** cùng lượt `audit-opinions-sync` (20:00, sau văn bản công bố, cùng giới hạn 30 tệp và 20 phút một đêm): BCTC bán niên đã soát
  xét của 2 năm gần nhất, bản hợp nhất trước, 20 trang đầu, giữ nguyên văn trang báo cáo soát xét trong `data/audit-opinions/<MÃ>.json`
  mục `ban_nien`. Năm mới nhất đọc trước (cả báo cáo năm lẫn bán niên). Một mã được liệt kê lại khi chưa có bán niên năm nay (từ tháng 8)
  hoặc năm trước.
- **Đọc lúc xem:** `classify(..., review=True)` với mẫu chữ của báo cáo soát xét (không coi câu "không đưa ra ý kiến kiểm toán" là từ chối,
  bỏ câu phủ định "không đưa ra kết luận ngoại trừ"); `audit_view` trả thêm `ban_nien`, mới nhất trước.
- **Nhãn `review_opinion` "Kết luận soát xét bán niên không phải chấp nhận toàn phần"** (mọi ngành, bước 1 Động cơ): bật khi kết luận
  của kỳ bán niên mới nhất đã đọc là ngoại trừ, trái ngược hoặc từ chối đưa ra kết luận (như lựa chọn của chủ sở hữu cho ý kiến năm:
  chỉ kết luận sửa đổi). Chi tiết ghi từng kỳ, vấn đề cần nhấn mạnh, hoạt động liên tục, trang và đoạn kết luận. Chưa đọc kỳ nào hoặc
  không nhận ra: chưa đánh giá, nói rõ. Có trên bảng Định giá và công cụ MCP `chat_luong_bao_cao`.

## Đọc lại (13/12/2026)

Lượt đọc thật đầu tiên (110 báo cáo của các mã đang theo dõi) có 4 tệp không thấy báo cáo soát xét trong 20 trang đầu. Đọc tới 40 trang
vẫn không thấy: báo cáo nằm ở trang 5–7 nhưng OCR làm méo tiêu đề ("Kiểm tuan viên", "Kết luận cun Kiểm toán viên"). Không tăng số trang;
thêm mốc tìm theo câu mở đầu "Chúng tôi đã soát xét …" và tiêu đề kết luận chịu lỗi OCR, nhận kết luận chấp nhận khi câu "không thấy có
vấn đề gì khiến …" bị méo phần sau. Tệp đã đọc đủ 20 trang mà không thấy báo cáo được đọc lại một lần (`doc_lai`). Sau khi đọc lại: 108
kết luận nhận ra, 1 báo cáo không nhận ra kết luận (trang kết luận không ra chữ), 1 tệp vẫn không thấy báo cáo.

## Không làm

- Không đọc BCTC quý 1, quý 3 (không soát xét bắt buộc). Không dùng AI.
