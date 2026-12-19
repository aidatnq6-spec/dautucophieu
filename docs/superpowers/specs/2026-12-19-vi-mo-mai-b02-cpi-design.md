# Đóng góp vào CPI theo nhóm hàng (MAI buổi 2.2), 19/12/2026

Chủ sở hữu chọn bước này: nhập mức tăng giá giả định của từng nhóm hàng, ứng dụng tính tác động lên CPI.

## Quyền số

- Bài dùng 34% (ăn uống), 19% (nhà ở), 10% (giao thông) của rổ cũ. Từ tháng 11/2025 Cục Thống kê tính CPI theo rổ 2025–2030, năm gốc 2024. Ứng dụng dùng rổ mới, đọc từ [infographic của Cục Thống kê](https://www.nso.gov.vn/wp-content/uploads/2026/01/DVG_Infographics-CPI-1.pdf) ngày 19/12/2026.
- 11 nhóm: ăn uống 35,82% (lương thực 4,15; thực phẩm 22,32; ăn uống ngoài gia đình 9,35), đồ uống và thuốc lá 1,75, may mặc 3,52, nhà ở 22,7, đồ dùng gia đình 5,14, y tế 4,66, giao thông 9,98, thông tin và truyền thông 3,74, giáo dục 5,97, văn hóa 3,14, khác 3,58. Cộng đúng 100%.
- Bảng có 13 dòng vì nhóm ăn uống giữ ba phần đã công bố.

## Cách tính

- Module thuần `domain/cpi_basket.py` giữ quyền số, nguồn và yếu tố dẫn dắt theo bài (thịt lợn; thuê nhà, thép; xăng dầu). Nhóm bài không nêu thì để trống. `GET /internal/macro/cpi-basket`.
- Đóng góp (điểm %) = mức tăng giả định của cả nhóm × quyền số. Trang tự cộng (`contributions` trong `cpi-basket.tsx`), giả định không lưu.
- Nhóm để trống không được tính và không coi là 0. Tổng luôn kèm phần trăm rổ đã nhập; chưa đủ 100% thì ghi rõ đây chưa phải CPI chung.
- Không gọi là dự báo. Không suy từ giá một mặt hàng ra cả nhóm vì nguồn không có quyền số từng mặt hàng.
- Mức tăng so với kỳ nào thì kết quả so với kỳ đó (tháng trước hay cùng kỳ); mọi dòng phải cùng một kỳ.

## Chỗ hiện

Khối "Đóng góp vào CPI theo nhóm hàng" dưới Tăng trưởng GDP Việt Nam trên trang Vĩ mô. MCP không có.

## Ngoài phạm vi

Dự phóng GDP theo khu vực (buổi 2.2, phần 3), lưu kịch bản, giá lợn hơi và giá thuê nhà tự động.
