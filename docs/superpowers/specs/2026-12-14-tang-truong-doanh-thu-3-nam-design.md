# Tăng trưởng doanh thu 3 năm trong So sánh ngành

Ngày: 14/12/2026. Nguồn ý tưởng: CGBA buổi 1 (Long Phan), bài tập ngành thép, bước 1 "tốc độ tăng trưởng doanh thu 3 năm gần nhất
của các doanh nghiệp đại diện". Chủ sở hữu chọn bước này sau 5 áp lực cạnh tranh.

## Nguồn

VNDirect `v4/ratios`, mã `NET_SALES_TR_GR3YR` ("Tăng trưởng Doanh thu thuần BQ 3 năm gần nhất"), theo quý. Đã đối chiếu với báo cáo
của HPG trong kho ở 5 quý (Q4/2024, Q3/2025, Q4/2025, Q2/2026, Q3/2026): số này là trung bình cộng 3 mức tăng của doanh thu thuần
4 quý so với cùng kỳ (khớp đến chữ số thập phân thứ năm), không phải tăng trưởng kép (CAGR lệch 1–3 điểm %). Nhãn và chú thích ghi
đúng như vậy.

## Hiển thị

- So sánh ngành (MCP `so_sanh_nganh`): thêm sau tăng trưởng doanh thu so cùng kỳ; 17 chỉ số; trung vị, tứ phân vị, thứ hạng như các
  chỉ số khác.
- Bảng số tài chính (nhóm Chỉ số tài chính VNDirect của doanh nghiệp thường): dòng "Tăng trưởng doanh thu 4 quý so cùng kỳ, trung
  bình 3 năm" kèm cột trung vị ngành.

## Đồng bộ

`CODES_VERSION` = 2: tệp `data/financial-ratios-general/` lưu trước khi thêm mã được lấy lại ngay ở lượt sau, không chờ đủ 7 ngày
(lượt 20:00 vẫn 60 mã một lần). Quý nguồn chưa có số thì để trống, không tự tính thay.

## Thêm: tăng trưởng LN ròng 3 năm (14/12/2026)

VNDirect `NET_PROFIT_TR_GR3YR` ("Tăng trưởng LN ròng BQ 3 năm gần nhất"): cùng cách tính trên LNST công ty mẹ 4 quý (khớp HPG ở 5
quý). Trung bình cộng nên một năm giảm sâu làm số vọt: HPG Q3/2025 ghi +160% trong khi LNST 4 quý (14.398 tỷ) thấp hơn 3 năm trước
(17.903 tỷ). Nhãn ghi "trung bình 3 năm", chú thích nói rõ điều này. So sánh ngành có 18 chỉ số; `CODES_VERSION` = 3.
