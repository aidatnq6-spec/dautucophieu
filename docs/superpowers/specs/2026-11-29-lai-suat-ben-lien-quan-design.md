# Lãi suất cho bên liên quan vay so với chi phí vay — thiết kế

Ngày: 29/11/2026. Bước 1 của kaizen từ bài "Giao dịch với bên liên quan và phân tích BCTC" (khóa Đọc BCTC, phần III, case HAG 2021). Chủ sở hữu chọn làm lần lượt bước 1 → 2 → 3 và ngưỡng 1 điểm % ngày 29/11/2026.

## Vì sao

Bài học đặt câu hỏi đầu tiên với mọi giao dịch bên liên quan là **giá giao dịch**: có theo giá thị trường độc lập không. Ở HAG 2021, khoản cho bên liên quan vay dài hạn chịu lãi 4,8%/năm, còn khoản ngắn hạn 8,0–8,6%. Sổ phải thu bên liên quan đã có ô lãi suất (chữ tự do) nhưng chưa so với gì.

Phép so có căn cứ trên số công khai là **chi phí vay của chính công ty**: cho bên liên quan vay rẻ hơn tiền mình phải trả khi đi vay là một ưu đãi chi phí vốn cho bên đó.

## Đã kiểm trên VNDirect (29/11/2026)

- HAG 2021: chi phí lãi vay (22510) 972 tỷ; vay ngắn hạn (13110) + dài hạn (13340) cuối 2020 là 18.103 tỷ, cuối 2021 là 8.287 tỷ; bình quân 13.195 tỷ; chi phí vay ≈ 7,4%/năm.
- VNDirect không có dòng nào riêng cho bên liên quan; lãi suất vẫn do chủ sở hữu chép từ thuyết minh.
- Tính được chi phí vay cho 41/42 mã phi tài chính đang theo dõi (năm 2025).

## Thiết kế

- **Chi phí vay của năm Y** (`borrowing_costs`, hàm thuần trong `domain/related_receivables.py`): chi phí lãi vay năm Y chia trung bình của (vay ngắn hạn + vay dài hạn) cuối năm Y−1 và cuối năm Y, từ báo cáo năm VNDirect đã lưu (`data/statements/`).
  - Thiếu một trong các số, hoặc dư nợ bình quân bằng 0: không tính, ghi lý do.
  - Dưới 2%/năm (`LOAN_COST_FLOOR` của Bảng cân đối): không so, vì chi phí lãi vay trên báo cáo có thể đã trừ phần lãi vốn hóa vào dự án hay tài sản dở dang.
  - Ngân hàng, chứng khoán không có các dòng này nên không tính.
- **Đọc ô lãi suất** (`parse_rate`): chỉ nhận một con số phần trăm hoặc một khoảng hai con số có dấu gạch, có `%`, tùy chọn kèm "/năm" hay "năm". Ví dụ "4,8%/năm", "8%–8,6%/năm", "8,0% - 8,6%". Ghi kiểu khác ("LIBOR + 3%", "theo hợp đồng") thì không đọc, và năm đó ghi tên các dòng "lãi suất không đọc được".
- **Kỳ hạn của dòng** (trường mới `term`: `short` ngắn hạn, `long` dài hạn, trống là không rõ). Các dòng đã lưu trước đây không có trường này. Bước 2 dùng tiếp trường này.
- **Hai điều mới được báo:**
  - `cheap_to_related`: dòng bên liên quan có lãi suất đọc được, và mức cao nhất của lãi suất thấp hơn chi phí vay của năm đó **từ 1 điểm %** trở lên (chủ sở hữu chọn).
  - `long_below_short`: trong cùng một năm, các khoản bên liên quan dài hạn có lãi suất (mức cao nhất) thấp hơn mức thấp nhất của các khoản bên liên quan ngắn hạn. Bình thường vay dài hạn đắt hơn ngắn hạn.
- **API:** `GET /internal/related-receivables/{MÃ}` trả thêm `borrowing_cost` cho từng năm: chi phí vay, chi phí lãi vay, dư nợ bình quân, hoặc lý do không tính. Số công khai, không ghi gì vào `data/`.
- **Web:** cột "Kỳ hạn" và ô chọn ngắn/dài hạn. Dưới mỗi năm ghi chi phí vay của công ty kèm cách tính, hoặc lý do không có. Hai nhãn mới: "Cho vay rẻ hơn chi phí vay", "Dài hạn lãi thấp hơn ngắn hạn".

## Không làm

- Không so với lãi suất ngân hàng hay "mặt bằng thị trường": không có nguồn công khai đáng tin theo từng năm trong kho.
- Không đoán lãi suất khi ô ghi không rõ.
- Không gửi gì cho AI.
