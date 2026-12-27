# Ý kiến kiểm toán — thiết kế

Ngày: 13/12/2026. Đề xuất 2 của kaizen từ bài "Behind the Numbers" buổi 2 (Long Phan, kế toán điều tra), mục 4 "Báo cáo kiểm toán và 4
dạng ý kiến kiểm toán" (ca HAG đẩy dự phòng về quá khứ để năm 2020 không bị ngoại trừ năm thứ ba). Chủ sở hữu chọn làm ngày 13/12/2026.

## Vì sao

Ý kiến kiểm toán là màng lọc đầu tiên về độ tin cậy của BCTC. Ứng dụng chưa đọc nó. Ý kiến ngoại trừ ba năm liên tiếp, hay ý kiến trái
ngược hoặc từ chối cho ý kiến, là trường hợp hủy niêm yết bắt buộc.

## Đã dò (13/12/2026)

- Kho văn bản `data/filings/` chỉ giữ văn bản công bố từ 01/04/2026 (`SINCE`): có 3 báo cáo năm đã kiểm toán, còn lại là báo cáo quý và
  bán niên. Không đủ để xét ba năm liền.
- CafeF (`FileBCTC.ashx`, nguồn BCTC đang dùng) có báo cáo năm đã kiểm toán từng năm, `Time` dạng `CN/2020`, hợp nhất và công ty mẹ.
- **Đối chiếu bài giảng:** đọc 12 trang đầu BCTC hợp nhất HAG: 2018 và 2019 "Ý kiến kiểm toán ngoại trừ" (Ernst & Young, khả năng thu hồi
  phải thu bên liên quan An Phú); 2020 "Ý kiến của Kiểm toán viên" chấp nhận, kèm "Các vấn đề cần nhấn mạnh" về khả năng hoạt động liên
  tục và việc điều chỉnh số liệu năm trước. Khớp bài.
- **Bẫy:** thư giải trình của công ty đặt trước BCTC cũng nhắc "ngoại trừ" ("giúp cho BCTC năm 2020 không tiếp tục bị ý kiến kiểm toán
  ngoại trừ"); báo cáo soát xét có câu "Mặc dù không đưa ra kết luận ngoại trừ". Chỉ đọc trong Báo cáo kiểm toán độc lập, bỏ câu phủ định.
- Báo cáo kiểm toán HAG 2020 nằm ở trang 11–12 (sau hai thư giải trình): đọc 20 trang đầu.
- **Quy định:** điểm h khoản 1 Điều 120 Nghị định 155/2020/NĐ-CP (hủy niêm yết bắt buộc; các mã PXS, LCM bị hủy năm 2022 vì ngoại trừ
  2019–2021; KHB vì từ chối cho ý kiến năm 2020). Đã đọc bản ký số (13/12/2026, qppl.dienbien.gov.vn, trang 102): ngoại trừ cần
  3 năm liên tiếp; trái ngược, từ chối cho ý kiến với BCTC năm gần nhất hoặc kiểm toán không nhận kiểm toán là đủ. Nghị định
  245/2025/NĐ-CP không sửa điểm h. Nguyên văn ở [market-rules.md](../../decisions/market-rules.md).
- **Câu hủy niêm yết (chủ sở hữu, 13/12/2026):** khi năm mới nhất đã đọc là trái ngược hoặc từ chối đưa ra ý kiến, hay là
  năm ngoại trừ thứ 3 liền, phần chi tiết ghi thêm “trường hợp hủy niêm yết bắt buộc nếu đây là BCTC năm gần nhất (điểm h
  khoản 1 Điều 120 Nghị định 155/2020/NĐ-CP)”. Chữ “nếu” vì năm mới nhất đã đọc có thể chưa phải năm gần nhất (BCTC năm mới
  chưa ra hoặc chưa đọc). Ca kiểm toán không nhận kiểm toán không đọc được từ BCTC nên không báo.

## Thiết kế

- **Đọc (`market/audit_opinions.py`, lệnh `audit-opinions-sync`, lượt 20:00 sau `filings-sync`):**
  - Mỗi mã theo dõi: danh sách CafeF, lấy báo cáo năm đã kiểm toán (`Time` `CN/<năm>`) của 3 năm gần nhất có báo cáo; hợp nhất trước,
    công ty mẹ khi năm đó không có hợp nhất. Theo robots.txt.
  - Đọc 20 trang đầu (OCR trên máy khi trang là ảnh). Tìm Báo cáo kiểm toán độc lập theo trang có "Trách nhiệm của kiểm toán viên" (mục
    lục không có câu này), giữ nguyên văn trang trước nó đến 2 trang sau nó vào `data/audit-opinions/<MÃ>.json` theo năm, kèm tiêu đề,
    nguồn, trang. Không thấy thì ghi năm đó là "không thấy báo cáo kiểm toán trong 20 trang đầu".
  - Năm đã đọc không đọc lại. Tối đa 30 tệp và 20 phút một đêm (bước dừng ở 25 phút; lượt 20:00 ngày 12/12 xong lúc 20:31, tác vụ dừng ở 90 phút); tệp hỏng thử lại tối đa 3 lần; tệp quá 30 MB bỏ.
- **Phân loại (hàm thuần, chạy lúc xem nên sửa quy tắc không cần tải lại):** trên chữ đã bỏ dấu của các trang đã giữ, sau khi bỏ câu phủ định
  ("không … ý kiến/kết luận ngoại trừ"):
  - từ chối cho ý kiến: "cơ sở của việc từ chối đưa ra ý kiến", "từ chối đưa ra ý kiến", "chúng tôi không đưa ra ý kiến";
  - trái ngược: "ý kiến (kiểm toán) trái ngược";
  - ngoại trừ: "ý kiến (kiểm toán) ngoại trừ", "theo ý kiến của chúng tôi, ngoại trừ";
  - chấp nhận toàn phần: có "ý kiến của kiểm toán viên" hoặc "theo ý kiến của chúng tôi" và không có ba loại trên;
  - không có gì: không nhận ra, nói rõ.
  - Kèm: có "vấn đề cần nhấn mạnh" hay không; có nghi ngờ về khả năng hoạt động liên tục ("nghi ngờ đáng kể về khả năng hoạt động liên
    tục", "không chắc chắn trọng yếu liên quan đến hoạt động liên tục") hay không; câu trích đoạn ý kiến (tối đa 400 ký tự, nguyên văn).
- **Nhãn `audit_opinion` trong Chất lượng báo cáo, mọi ngành:** "Ý kiến kiểm toán không phải chấp nhận toàn phần". Báo khi năm gần nhất đã
  đọc là ngoại trừ, trái ngược hay từ chối. Chi tiết: từng năm đã đọc (loại ý kiến, nhấn mạnh, trang), số năm ngoại trừ liền đến năm gần
  nhất, và câu trích. Chưa đọc năm nào: chưa đánh giá, nói lý do. Có trên bảng Định giá và công cụ MCP `chat_luong_bao_cao`.

## Chạy thử trên kho (13/12/2026, ghi vào thư mục tạm, không ghi `data/`)

- 56 mã theo dõi, 165 báo cáo năm, khoảng 1 giờ 50 phút lần đầu (OCR), sau đó mỗi năm chỉ thêm báo cáo mới.
- 55 mã có đủ 3 năm; 1 mã không có báo cáo năm đã kiểm toán trên CafeF.
- Năm gần nhất: 54 chấp nhận toàn phần, 1 ngoại trừ (khả năng thu hồi một khoản tài sản thiếu chờ xử lý); 7 có vấn đề cần nhấn mạnh,
  1 nêu nghi ngờ về khả năng hoạt động liên tục.
- Không xác định được 2 năm: một tệp CafeF chỉ có 7 trang bảng số; một bản OCR quá méo. Cả hai ghi rõ lý do.
- Sửa sau lần chạy: tiêu đề ý kiến bị OCR đọc lệch ("Ý hiển của Kiểm toán viên", "y kin cua kim toan vien"); trang báo cáo kiểm toán dài
  khi đoạn trách nhiệm bị méo; trang ký số chỉ có một dòng chữ nằm trên bản quét (OCR cả trang dưới 400 ký tự); tệp pypdf không mở được
  (giới hạn giải nén) thì đếm trang bằng PDFium để OCR; câu trích lấy đúng đoạn ý kiến, không lấy câu nhắc trước đó.

**Chủ sở hữu chọn (13/12/2026):** chỉ bật khi ý kiến sửa đổi (ngoại trừ, trái ngược, từ chối) — 1 mã. Vấn đề cần nhấn mạnh và nghi ngờ
hoạt động liên tục ghi trong chi tiết, không bật nhãn (bật thêm thì 2 hoặc 8 mã).

## Không làm

- Không đọc báo cáo soát xét bán niên (không thuộc điều kiện hủy niêm yết).
- Không kết luận cổ phiếu sẽ bị hủy niêm yết; chỉ ghi số năm và căn cứ.
- Không dùng AI, không tóm tắt.

## Bổ sung 27/12/2026: mã đang nắm giữ đọc trước

- Chủ sở hữu duyệt 27/12/2026, như Văn bản công bố ([spec](2026-11-28-van-ban-cong-bo-design.md), "Bổ sung 27/12/2026 (2)"), có ích nhất vào tháng 3 khi
  báo cáo kiểm toán ra dồn dập. Năm mới nhất vẫn đọc trước năm cũ; trong cùng một năm, mã đang nắm đọc trước. Phần đọc trọn BCTC trình bày lại cũng vậy.
- Danh sách đang nắm chỉ dùng để xếp thứ tự, không ghi vào nhật ký hay `data/`; không đọc được sổ thì dùng thứ tự cũ, kết quả ghi `held_first: false`.
