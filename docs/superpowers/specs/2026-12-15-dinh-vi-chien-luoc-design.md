# Định vị chiến lược (Porter)

Ngày: 15/12/2026. Nguồn ý tưởng: CGBA buổi 2 (Long Phan, 02/07/2021), mục 7 "Mô hình ba chiến lược tổng quát của Michael Porter" và bẫy
"Stuck in the Middle". Chủ sở hữu chọn: gọi tên nhóm theo Porter, ghi rõ là gợi ý.

## Vòng quay tổng tài sản 4 quý (mã ứng dụng tính `APP_ASSET_TURNOVER_TR`)

Thêm mã VNDirect `NET_SALES_TR` (doanh thu thuần 4 quý liền kề, đã dò 15/12/2026) vào chỉ số doanh nghiệp thường (`CODES_VERSION` 10).
Vòng quay = `NET_SALES_TR` ÷ trung bình `TOTAL_ASSETS_AQ` cuối quý đó và cùng quý năm trước, như vòng quay DuPont của Bảng số tài chính
(HPG Q3/2025–Q3/2026 khớp đến 2 chữ số: 0,63; 0,65; 0,70; 0,73; 0,82). Thiếu một đầu hoặc bình quân không dương thì không có số.
Hiện ở chỉ số doanh nghiệp của Bảng số tài chính và là chỉ số thứ 25 của So sánh ngành (trung vị, tứ phân vị, thứ hạng).

Sau khi merge: `general-ratios-sync --data-dir data --limit 450` để đọc lại mọi tệp.

## Nhóm định vị (So sánh ngành, `dinh_vi`; dòng trên bảng chỉ số theo quý)

Biên gộp 4 quý (`GROSS_MARGIN_TR`) và vòng quay so với trung vị cùng nhóm ngành của So sánh ngành; bằng trung vị tính là cao:

| Biên gộp | Vòng quay | Nhóm |
|---|---|---|
| cao | thấp | Gần chiến lược khác biệt hóa |
| thấp | cao | Gần chiến lược chi phí thấp |
| cao | cao | Vượt trội cả biên và vòng quay |
| thấp | thấp | Kẹt ở giữa (biên và vòng quay đều thấp hơn ngành) |

Thiếu số của mã hoặc trung vị ngành thì ghi lý do, không xếp. Chỉ doanh nghiệp thường (ngân hàng, chứng khoán, bảo hiểm không có biên gộp).
Lời ghi: chỉ là gợi ý từ số; ngành nhiều mảng hay mã đang đầu tư lớn dễ lệch; đọc chiến lược trong báo cáo thường niên để kết luận.

Công cụ MCP `so_sanh_nganh` trả cùng `dinh_vi`.
