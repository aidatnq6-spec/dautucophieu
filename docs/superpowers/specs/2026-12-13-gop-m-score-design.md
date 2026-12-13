# Gộp M-Score

Ngày: 13/12/2026. Chủ sở hữu chọn cùng ngày, sau khi rà lại Chất lượng báo cáo. Thay cho hai nhãn của [M-Score theo 5 năm](2026-12-13-m-score-5-nam-design.md).

## Vì sao

Hai dòng "M-Score (Beneish) cao" (năm gần nhất) và "M-Score cao nhiều năm" (từ 2 trong 5 năm) gần như trùng nhau: trên các mã đang theo dõi, 7 trong 8 mã bật dòng năm gần nhất cũng bật dòng nhiều năm, vì chuỗi 5 năm đã tính cả năm gần nhất.

## Hành vi

- Một dòng `m_score` "M-Score (Beneish) cao", bước 3 Dồn tích. Nhãn `m_score_years` bỏ.
- **Bật** khi M-Score vượt −1,78 từ 2 trong 5 năm gần nhất (chủ sở hữu chọn: giữ quy tắc của buổi 3, một năm vượt có thể do cú sốc). Không đánh giá khi các năm không tính được có thể đổi kết luận; tắt khi dù chúng có vượt cũng không đủ 2.
- **Chi tiết**: năm gần nhất trước (M, 8 chỉ số, chỉ số đẩy M lên nhiều nhất), hoặc lý do không tính được; rồi "5 năm: …" với M từng năm, năm vượt kèm chỉ số đẩy lên, năm không tính được kèm lý do ngắn, và số năm vượt.
- **`value`** vẫn là M của năm gần nhất; không có khi năm gần nhất không tính được.

## Chỗ khác đọc `m_score`

Cờ đổi nghĩa từ "năm gần nhất vượt" sang "từ 2 trong 5 năm", nên các chỗ đọc cờ theo cùng:

- Lọc cổ phiếu, tiêu chí "M-Score bật": theo cờ mới.
- Chỉ báo luận điểm "Mô hình sai sót bật": ghi "ngưỡng −1,78 từ 2/5 năm"; năm gần nhất không tính được thì ghi "M-Score năm gần nhất chưa tính được (bật …)".
- Cảnh báo quý mới: "M-Score −1,46: mới bật năm 2025"; không có M năm gần nhất thì bỏ con số.

## Số liệu ngày 13/12/2026

Trên 42 mã phi tài chính đang theo dõi: 12 mã bật, 27 tắt, 3 không đánh giá được (như dòng nhiều năm cũ). Mã chỉ vượt ở năm gần nhất nay tắt, chi tiết vẫn ghi năm đó vượt.
