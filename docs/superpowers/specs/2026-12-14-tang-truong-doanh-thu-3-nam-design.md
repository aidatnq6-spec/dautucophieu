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

## Thêm: tăng trưởng EPS 3 năm trên Bảng số tài chính (14/12/2026)

`EPS_TR_GR3YR` đã có trong So sánh ngành; nay thêm dòng ở Bảng số tài chính kèm trung vị ngành. Cùng cách tính trung bình cộng trên
EPS 4 quý (khớp HPG ở 5 quý). EPS 4 quý của VNDirect chưa điều chỉnh cổ phiếu thưởng (HPG 2021 7.708 đ, 2024 1.879 đ khi số cổ phiếu
tăng từ khoảng 4,47 lên 6,4 tỷ), nên năm có chia thưởng kéo số xuống; nhãn và chú thích ghi rõ. Không thêm mã nguồn, không đổi
`CODES_VERSION`.

## Thêm: tăng trưởng cổ tức 3 năm, ứng dụng tính (14/12/2026)

VNDirect không có mã tăng trưởng cổ tức 3 năm. Chủ sở hữu chọn: lấy `DIVIDEND_PAID_TR` (tiền cổ tức công ty mẹ trả 4 quý liền kề) cho
mọi mã, ứng dụng tính `APP_DIVIDEND_PAID_TR_GR3YR` = trung bình cộng 3 mức tăng so với cùng kỳ ở cùng mốc quý, như các mã 3 năm của
VNDirect. Để trống khi thiếu một trong 4 mốc hoặc một mốc trả dưới 1 tỷ đồng (chủ sở hữu, 14/12/2026: HPG trả 34 triệu đồng tiền cổ phiếu lẻ làm số thành +2.150.560%). Chỉ cổ tức tiền; tổng tiền trả tăng cả khi chỉ do phát
hành thêm cổ phiếu. Tính lúc lưu tệp (`derive_growth`), nên trung vị ngành đọc như các mã khác. `CODES_VERSION` = 4; 19 chỉ số.

## Thêm: tăng trưởng vốn chủ sở hữu 3 năm, ứng dụng tính (14/12/2026)

VNDirect có `OWNERS_EQUITY_AQ_GR3YR` nhưng chỉ ở mốc cuối năm, nên So sánh ngành (quý mới nhất) sẽ trống ba quý mỗi năm. Ứng dụng lấy
`OWNERS_EQUITY_AQ` (vốn chủ cuối quý, cả cổ đông không kiểm soát) và tính `APP_OWNERS_EQUITY_AQ_GR3YR` cho mọi quý theo cùng công thức
(khớp HPG cuối 2024: 8,12%, cuối 2025: 10,98%). Vốn chủ âm hoặc thiếu ở một mốc thì để trống. `CODES_VERSION` = 5; 20 chỉ số.

## Thêm: tăng trưởng tổng tài sản 3 năm, ứng dụng tính (14/12/2026)

Như vốn chủ: `TOTAL_ASSETS_AQ_GR3YR` của VNDirect chỉ có ở cuối năm (khớp HPG cuối 2023, 2024, 2025: 13,78%, 8,45%, 14,89%); ứng dụng
lấy `TOTAL_ASSETS_AQ` và tính `APP_TOTAL_ASSETS_AQ_GR3YR` cho mọi quý. `CODES_VERSION` = 6; 21 chỉ số.

## Thêm: tăng trưởng LN gộp 3 năm (14/12/2026)

VNDirect `GROSS_PROFIT_TR_GR3YR`, có ở mọi quý; cùng cách tính trung bình cộng trên LN gộp 4 quý (khớp HPG ở 11 quý). Trung bình cộng
lệch xa CAGR khi có năm giảm sâu (HPG Q2/2024: +62% so với CAGR −17%); chú thích ghi như với LN ròng. `CODES_VERSION` = 7; 22 chỉ số.

## Thêm: tăng trưởng dòng tiền HĐKD 3 năm (14/12/2026)

VNDirect `CFO_TR_GR3YR`, có ở mọi quý; trung bình cộng 3 mức tăng của dòng tiền HĐKD 4 quý (khớp HPG ở 10 quý; quý 4 lệch dưới 0,5
điểm % vì số cả năm đã kiểm toán). Một mốc dòng tiền âm thì VNDirect không có số (đã thử 4 trường hợp), giữ trống, không tự tính.
`CODES_VERSION` = 8; 23 chỉ số.

## Thêm: tăng trưởng EBITDA 3 năm (14/12/2026)

VNDirect `OPERATING_EBITDA_TR_GR3YR`, có ở mọi quý. EBITDA hoạt động của VNDirect = lãi gộp − chi phí bán hàng − chi phí quản lý +
khấu hao (LN HĐKD lõi + khấu hao): khớp HPG ở 5/6 quý, quý 4 lệch dưới 0,1 điểm % (số cả năm đã kiểm toán); không phải EBITDA của
Bảng số tài chính (LNTT + lãi vay + khấu hao, có lãi tài chính), nên nhãn ghi rõ. `CODES_VERSION` = 9; 24 chỉ số.

## Thêm: tăng trưởng kép 3 năm (CAGR) trong Bảng số tài chính (14/12/2026)

Dòng "Tăng trưởng kép 3 năm (CAGR)" dưới doanh thu thuần và LNST công ty mẹ, ứng dụng tính từ báo cáo VNDirect trong kho = (kỳ đó ÷
cùng kỳ 3 năm trước)^(1/3) − 1; quý: 4 quý tới quý đó so với 4 quý tới cùng quý 3 năm trước. Để trống khi một trong hai mốc không
dương. Để đọc cạnh số trung bình cộng của VNDirect: HPG Q3/2025 LN ròng trung bình +160%, CAGR −7%. Chỉ có ở mã có báo cáo trong kho
(mã đang theo dõi), không có trung vị ngành.
