# Vì sao nợ vay ròng đổi (25/12/2026)

Bài: phần 2, IV.4 "Chỉ số cấu trúc vốn HPG", đọc lại. Bốn chỉ số của bài đã có từ [23/12](2026-12-23-cau-truc-von-hpg-design.md). Bài nói HPG làm
Dung Quất bằng phát hành và lợi nhuận giữ lại; số VNDirect (tỷ đồng) cho thấy lúc xây chủ yếu là vay:

| Giai đoạn | Nợ vay ròng đổi | CFO | CAPEX | Cổ tức tiền | Phát hành thuần | Phần còn lại |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2016–2017 | −4.946 | 12.877 | 12.292 | 1.106 | 5.057 | −410 |
| 2018–2019 | +31.982 | 15.358 | 48.419 | 19 | 12 | −1.087 |
| 2020–2021 | −14.255 | 38.308 | 23.537 | 3.113 | 13 | −2.584 |
| 2022–2025 | +47.884 | 44.895 | 96.505 | 2.311 | 923 | −5.114 |

## Bước 1. Bảng số tài chính (năm)
- Hai nhóm sau Cấu trúc vốn: trong năm và cộng 3 năm. Nợ vay ròng như nhóm Cấu trúc vốn. Mỗi dòng ghi tác động lên nợ (dương là làm tăng), các
  dòng cộng lại bằng thay đổi. Phần các dòng tiền không giải thích có dòng riêng; dòng cổ tức, phát hành nguồn thiếu thì để trống và nằm trong
  phần còn lại. Thiếu CFO, CAPEX hoặc số dư đầu, cuối thì để trống cả nhóm. Không có trong bảng quý.
- Đếm 42 mã phi tài chính, 3 năm: phần còn lại trung vị bằng 21% khoản lớn nhất, vượt 50% ở 8 mã.

## Bước 2. Nhãn "Đầu tư lớn chủ yếu bằng nợ vay" (`debt_funded_capex`, bước 1 Động cơ)
- 3 năm gần nhất: CAPEX vượt CFO; nợ vay ròng tăng từ 50% phần thiếu và từ 10% vốn chủ, cuối kỳ còn dương (chủ sở hữu chọn ngưỡng).
- Phần thiếu chủ yếu do kinh doanh âm tiền (CAPEX nhỏ hơn phần CFO âm) thì không bật, vì đó không phải đầu tư.
- Năm VNDirect ghi số mâu thuẫn được nêu tên như các nhãn nhiều năm khác.

## Bước 3. Claude
- `bao_cao_tai_chinh` (ky nam, nam_tai_chinh) thêm `no_rong_doi`; `/dautu-ma` nêu một câu vì sao nợ tăng, giảm trong 3 năm. Plugin 0.103.0.
