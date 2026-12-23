# Đối chiếu lợi nhuận VNDirect với BCTC năm đã kiểm toán

Chủ sở hữu, 13/12/2026. Nối tiếp [Ý kiến kiểm toán](2026-12-13-y-kien-kiem-toan-design.md) và câu hủy niêm yết của nhãn Lỗ nhiều năm liền
(điểm e khoản 1 Điều 120 Nghị định 155/2020/NĐ-CP, sửa đổi bởi Nghị định 245/2025/NĐ-CP: lỗ “trên báo cáo tài chính năm được kiểm toán”).

## Vì sao

Lợi nhuận năm của Chất lượng báo cáo lấy từ VNDirect (dòng 23003, lợi nhuận sau thuế). Điểm e xét lỗ trên BCTC năm đã kiểm toán, nên
câu hủy niêm yết phải ghi “nếu đúng trên BCTC năm đã kiểm toán”. Lượt 20:00 đã đọc 20 trang đầu BCTC năm đã kiểm toán (CafeF) để lấy
ý kiến kiểm toán; báo cáo kết quả kinh doanh nằm trong các trang đó (thử 13/12/2026: 5/5 báo cáo, trang 10–15).

## Hành vi

- **Lưu trang:** lượt đọc BCTC năm (`market/audit_opinions.py`) giữ nguyên văn các trang báo cáo kết quả kinh doanh (tiêu đề “Báo cáo kết
  quả (hoạt động) kinh doanh” hoặc “Báo cáo kết quả hoạt động” của ngân hàng, có dòng lợi nhuận sau thuế; tối đa 3 trang) vào
  `kqkd` của năm. Năm đã đọc trước đây chưa có `kqkd` được đọc lại một lần, dần theo lượt 20:00 (tối đa 30 báo cáo một đêm; chủ sở hữu
  chọn đọc dần, không chạy một lượt dài).
- **Đọc số lúc xem:** dòng lợi nhuận sau thuế (mã số 60; ngân hàng không có mã; bỏ các dòng chưa phân phối, của công ty mẹ, của cổ đông
  không kiểm soát), số đầu tiên sau nhãn trên cùng dòng hoặc dòng kế (nhãn ngắt dòng), trong ngoặc là lỗ; đơn vị theo dòng “Đơn vị
  (tính): …” của trang (triệu, nghìn, đồng/VND). Không thấy trang hay không nhận ra dòng thì ghi rõ, không đoán.
- **So sánh:** đúng từng số. Trang có đơn vị: số VNDirect làm tròn về đơn vị trang rồi so. Trang không ghi đơn vị: chỉ coi là khớp khi số
  đọc được nhân 1, 1.000 hoặc 1.000.000 bằng đúng số VNDirect (ghi rõ “trang không ghi đơn vị: khớp khi tính theo …”); không khớp thì
  “không đối chiếu được”, không coi là lệch.
- **Nhãn mới `audited_profit` “Lợi nhuận VNDirect lệch BCTC năm đã kiểm toán”** (bước 1, mọi ngành, cùng chỗ với Ý kiến kiểm toán): bật
  khi một năm đã đọc lệch (ghi cả hai số, trang và dòng đọc được); tắt khi mọi năm so được đều khớp; chưa có trang nào thì chưa đánh giá.
- **Lỗ nhiều năm liền:** lỗ từ 3 năm liền và mọi năm lỗ đều khớp BCTC đã kiểm toán thì câu hủy niêm yết bỏ “nếu đúng trên BCTC năm đã
  kiểm toán”, ghi “lỗ của các năm … khớp BCTC năm đã kiểm toán”; vẫn giữ “nếu năm … là năm gần nhất”.

## Giới hạn

- BCTC lấy bản hợp nhất nếu CafeF có (như Ý kiến kiểm toán); VNDirect dùng số hợp nhất khi có. Công ty chỉ có bản riêng thì so với bản riêng.
- Chữ đọc bằng OCR có thể sai số; số lệch thì đọc lại trang gốc trước khi kết luận.
- Ngân hàng, công ty chứng khoán, bảo hiểm có mẫu báo cáo khác; dòng không nhận ra thì ghi rõ.

## Đối chiếu theo năm tài chính (chủ sở hữu, 23/12/2026)
- Năm của VNDirect là năm dương lịch (tổng 4 quý). Báo cáo có năm tài chính kết thúc ngày khác 31/12 (ngày đọc trên chính các trang đã lưu
  của báo cáo đó: ngày muộn nhất được nêu, trong năm CafeF xếp báo cáo hoặc năm sau, `audit_opinions.report_year_end`) được so với tổng lợi
  nhuận sau thuế 4 quý của năm tài chính đó (SBT kết thúc 30/06/2025: Q3/2024–Q2/2025), ghi "năm tài chính kết thúc 30/06/2025 … VNDirect
  cộng 4 quý Q3/2024–Q2/2025"; thiếu quý nào thì nói quý đó. Mã có năm tài chính khác 31/12 mà báo cáo không đọc được ngày kết thúc thì
  không đối chiếu. Năm tài chính không vào tập năm lỗ khớp BCTC của Lỗ nhiều năm liền (năm đó không phải năm dương lịch).
- Lý do: CafeF xếp báo cáo khi theo năm bắt đầu (SBT, mã kết thúc 31/03), khi theo năm kết thúc (mã kết thúc 30/06 khác, mã kết thúc
  30/09); trước đây mã kết thúc 31/03 bị bật "lệch" dù số khớp từng đồng. Sau khi sửa, trên 59 mã chỉ 4 mã này đổi kết quả (3 chưa đánh
  giá thành khớp, 1 lệch thành khớp).
- Bản công ty mẹ (chủ sở hữu, 23/12/2026): CafeF chỉ có BCTC công ty mẹ cho năm tài chính kết thúc 30/06/2025 của SBT (817,1 tỷ, lợi nhuận
  riêng công ty mẹ; VNDirect 834,5 tỷ là số hợp nhất, = tổng 4 quý). Báo cáo đã lưu có tiêu đề là bản công ty mẹ (`filings.is_parent_only`)
  thì không so, ghi "BCTC đã lưu là bản công ty mẹ (CafeF chưa có bản hợp nhất năm này), còn VNDirect là số hợp nhất". Đếm cùng ngày: 1/177
  báo cáo năm đã lưu là bản công ty mẹ.
