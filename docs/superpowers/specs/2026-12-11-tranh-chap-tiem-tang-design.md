# Tranh chấp, kiện tụng trong thuyết minh tiềm tàng — thiết kế

Ngày: 11/12/2026. Đề xuất 1 của kaizen lần hai từ phần III "Thuyết minh gián tiếp" (khóa Đọc BCTC), bài "Các khoản nợ tiềm tàng và các khoản cam kết" (ví dụ VinFast dừng xe xăng: khoản bồi thường nhà cung cấp chưa ghi vào chi phí hay nợ phải trả, chỉ nêu ở thuyết minh nợ tiềm tàng). Chủ sở hữu chọn làm ngày 11/12/2026, nhóm cụm từ kiện tụng, tranh chấp (không tính bảo lãnh).

## Vì sao

Khối Thuyết minh gián tiếp đã tìm sẵn mục cam kết và nợ tiềm tàng trong BCTC đã đọc trên máy, nhưng phải mở từng mã mới thấy. Nhãn mới trong Chất lượng báo cáo cho thấy ngay trên bảng Định giá mã nào có tranh chấp hay kiện tụng được nêu trong mục đó, kèm câu trích để đọc.

## Đã dò trên kho (11/12/2026)

- 177 BCTC trong `data/filings/`, 84 bản (37 mã) có mục cam kết/nợ tiềm tàng.
- Câu khớp thật gồm cả hai chiều: công ty **đi kiện** đòi tiền gửi hay nợ khó đòi (là tài sản tiềm tàng), và **tranh chấp** hợp đồng hợp tác. Không tự phân biệt được bên kiện hay bên bị kiện, nên nhãn trung tính, kèm câu trích.
- "Bồi thường giải phóng mặt bằng" là chi phí dự án, không phải tranh chấp: không tính.
- Cụm "bảo lãnh" có ở 16 bản (10 mã), phần lớn là ngân hàng đã có nhãn Ngoại bảng: không tính.

## Thiết kế

- **Hàm thuần `legal_matters(records)`** trong `market/indirect_notes.py`, không gọi mạng, không dùng AI:
  - Lấy BCTC mới nhất (trong `DOCUMENTS` bản mới nhất) có mục chủ đề `commitments`. Không có thì trả `None`.
  - Ghép các dòng của mục, tách câu theo dấu chấm, chấm phẩy. So trên chữ đã bỏ dấu.
  - Câu khớp khi có một trong: "tranh chấp", "kiện tụng", "vụ kiện", "khởi kiện", "bị kiện", "tòa án", "trọng tài", "bản án", "bồi thường thiệt hại".
  - Bỏ câu có "giải phóng mặt bằng"; bỏ câu phủ định ("không có / không phát sinh / không xảy ra" đứng trước cụm khớp trong cùng câu).
  - Trả báo cáo (tiêu đề, ngày, các trang của mục) và tối đa 3 câu khớp, giữ nguyên chữ đã đọc kể cả lỗi OCR. Câu dài hơn 300 ký tự (bảng
    do OCR đọc thường không có dấu chấm) thì trích 300 ký tự bắt đầu từ một từ khoảng 100 ký tự trước cụm khớp, có "…" ở chỗ cắt.
  - Kết quả lưu tạm trong tiến trình theo mã và thời điểm sửa thư mục của mã, để bảng Định giá không đọc lại 27 MB văn bản mỗi lần.
- **Nhãn `legal_matters`** trong Chất lượng báo cáo, mọi ngành (cả ngân hàng, chứng khoán, bảo hiểm):
  - Nhãn: "Tranh chấp, kiện tụng trong thuyết minh tiềm tàng".
  - Có câu khớp: báo. Chi tiết ghi báo cáo, trang, và câu trích. Quy tắc ghi rõ: "mục cam kết/nợ tiềm tàng của BCTC mới nhất có nêu tranh chấp, kiện tụng; công ty có thể là bên kiện hoặc bị kiện, đọc câu trích".
  - Không có câu khớp: không báo, ghi báo cáo đã đọc.
  - Chưa có BCTC nào có mục này trong kho: chưa đánh giá, ghi lý do.
- **Phạm vi:** chỉ bảng Định giá (Chất lượng báo cáo). Cảnh báo theo quý và Telegram không đổi.

## Chạy thử trên kho (11/12/2026, chỉ đọc)

56 mã theo dõi: 3 mã báo, 34 không báo, 19 chưa đánh giá (chưa có BCTC có mục này). Đọc lần đầu 0,55 giây, lần sau 0,004 giây.

## Không làm

- Không đoán số tiền bồi thường hay khả năng thua kiện.
- Không đọc nghị quyết hay tin; chỉ BCTC đã có trong kho.

## Phụ lục 11/12/2026: công cụ MCP `thuyet_minh_gian_tiep`

Đề xuất 2 của cùng kaizen. Chủ sở hữu chọn làm ngày 11/12/2026, sau nhãn tranh chấp.

- **Tham số:** `ma`; `chu_de` là `cam_ket` hoặc `ben_lien_quan` (bỏ trống: cả hai); `so_bao_cao` 1–3 (mặc định 1).
- **Trả về:** các BCTC mới nhất trong kho văn bản, mỗi bản có tiêu đề, ngày, nguồn, các mục tìm được (chủ đề, tiêu đề mục, trang,
  nội dung nguyên văn tối đa 12.000 ký tự, bị cắt hay không) và chủ đề không thấy mục. Thêm `tranh_chap`: các câu của nhãn tranh chấp,
  từ BCTC mới nhất có mục cam kết, hoặc `null`.
- **Thiếu:** mã không có BCTC trong kho thì cùng một câu cho mọi mã ("Chưa có BCTC của … trong kho văn bản."), nên câu trả lời không cho
  biết mã nào đang được theo dõi.
- Văn bản công khai của chính công ty, chỉ đọc `data/filings/`; không tóm tắt, không dùng AI. Thêm vào hướng dẫn Project
  (`docs/claude-project-instructions.md`), bước 12 của `/dautu-ma`, plugin 0.32.0.
