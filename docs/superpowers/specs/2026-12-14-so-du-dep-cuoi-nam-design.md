# Số dư đẹp đúng ngày chốt năm

Ngày: 14/12/2026. Chủ sở hữu chọn ngưỡng cùng ngày. Đây là một dấu hiệu trong Chất lượng báo cáo, ở bước 4 (Biến đổi tài sản, cạnh "Tiền mặt tại quỹ lớn"), cho các mã phi tài chính.

## Vì sao

Behind the Numbers buổi 4, mục 8 và 10:

- *Repo 105* (Lehman Brothers 2008): ngay trước ngày chốt sổ, bán tạm tài sản để trả bớt nợ, vài ngày sau vay lại; đòn bẩy trên báo cáo giảm từ 17 xuống 15 lần.
- Tiền mặt ảo (JVC): nộp tiền hoặc vay trong ngày để có số dư ngân hàng cuối kỳ, rút ra ngay sau khi chốt.

Cả hai chỉ làm đẹp số dư đúng ngày lập báo cáo. Dấu vết trên số quý: nợ vay quý 4 thấp hẳn so với cả quý 3 lẫn quý 1 năm sau (giảm rồi quay lại), hoặc tiền quý 4 phình rồi xẹp. Báo cáo năm là báo cáo được kiểm toán, nên ngày chốt năm là ngày đáng làm đẹp nhất.

Bài không có số Việt Nam để đối chiếu (Lehman, JVC đều không có trong nguồn); dấu hiệu dựa trên số quý VNDirect đã lưu.

## Nguồn

Báo cáo quý VNDirect đã lưu (`data/statements`, phần `quarters`): vay ngắn hạn (`st_debt`), vay dài hạn (`lt_debt`), tiền (`cash`), tổng tài sản (`total_assets`). Không có dòng mới.

## Cách tính

Cửa sổ là 5 năm, kết thúc ở năm gần nhất có cả quý 4 và quý 1 năm sau.

Với mỗi năm y trong cửa sổ, nợ vay = vay ngắn hạn + vay dài hạn:

- Chỉ xét khi nợ vay quý 3 từ 5% tổng tài sản quý 3.
- Độ hụt = 1 − nợ vay quý 4 ÷ mức thấp hơn của nợ vay quý 3 và quý 1 năm y+1.
- Năm bật khi độ hụt từ 25% (chủ sở hữu chọn; 3 trong 42 mã đang theo dõi ít nhất một năm 2021–2025).
- Bật khi có ít nhất một năm bật.

Tiền không làm dấu hiệu bật: tiền cuối năm cao có thể là mùa vụ (bán lẻ, thu tiền cuối năm). Chi tiết ghi tiền quý 3, quý 4, quý 1 sau của năm được nêu, để người đọc thấy nợ giảm có đi cùng tiền phình không.

- Chi tiết khi bật, năm độ hụt lớn nhất: nợ vay quý 3, quý 4, quý 1 năm sau, độ hụt; tiền ba quý đó; các năm bật khác.
- Chi tiết khi tắt: năm độ hụt lớn nhất và độ hụt, hoặc "không năm nào nợ vay quý 4 thấp hơn cả quý 3 lẫn quý 1 năm sau".
- Không đánh giá: chưa năm nào có cả quý 4 và quý 1 năm sau; năm trong cửa sổ thiếu một trong các dòng cần dùng (ghi "Thiếu …").

## Không làm

- Không xét giữa năm (quý 2): báo cáo bán niên chỉ soát xét.
- Không xét ngân hàng, công ty chứng khoán, bảo hiểm (cho vay, đi vay là nghề của họ).
