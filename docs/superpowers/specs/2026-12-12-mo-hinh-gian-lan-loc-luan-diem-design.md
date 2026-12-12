# M-Score và F-Score Dechow trong Bộ lọc và Luận điểm (12/12/2026)

Chủ sở hữu chọn ngày 12/12/2026 (bước 1 của các bước tiếp theo, sau [M-Score](2026-12-12-beneish-m-score-design.md) và
[F-Score Dechow](2026-12-12-dechow-f-score-design.md)): được nhắc khi một mã chuyển sang bật. Dữ liệu công khai, không gọi AI.

## Bộ lọc tín hiệu
- Tiêu chí mới **M-Score / F-Score Dechow**, giá trị: "M-Score bật", "Dechow bật", "Không bật" (một mã có thể có cả hai giá trị bật; trong một tiêu
  chí là "hoặc", như Chuỗi giá trị).
- "Không bật" khi mô hình nào tính được cũng không bật (mô hình kia có thể chưa tính được). Cả hai chưa tính được (thiếu số liệu, ngân hàng, chứng
  khoán, bảo hiểm): thiếu, kèm lý do "Chưa tính được M-Score và F-Score Dechow".
- Bộ lọc đã lưu có bật nhắc thì được nhắc như các tiêu chí khác. Ma trận tín hiệu không đổi (nhóm và cách đếm giữ nguyên).
- 42 mã theo dõi lúc làm: 1 mã bật cả hai, 6 chỉ M-Score, 9 chỉ Dechow, 25 không bật, 1 bật M-Score còn Dechow chưa tính được.

## Luận điểm đầu tư
- Điều kiện mới **M-Score hoặc F-Score Dechow bật** (doanh nghiệp thường, không tham số, kiểm sau giờ đóng cửa): vỡ khi một trong hai bật. Hiện
  cả hai điểm, có bật không và ngưỡng (−1,78; 1,85). Cả hai chưa tính được: chưa rõ, kèm lý do.
- Chất lượng báo cáo trả thêm `value` (điểm làm tròn 2 chữ số) cho hai dấu hiệu này.
