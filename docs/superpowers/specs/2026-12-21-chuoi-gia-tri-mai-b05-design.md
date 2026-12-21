# Chuỗi giá trị theo ba ví dụ của bài MAI buổi 5, 21/12/2026

Bước 3 của [Tương quan ngành và Đồng hồ đầu tư](2026-12-20-chu-ky-nganh-mai-b05-design.md): rà Chuỗi giá trị theo mục 7 của bài (Đầu vào – Quá trình sản xuất – Đầu ra, mỗi biến vĩ mô gắn vào khâu nó tác động). Chủ sở hữu chọn bổ sung trước theo ba ví dụ của bài, với các lựa chọn dưới đây.

## Rà soát (số thật 21/12/2026)

- 25 chuỗi, cả 25 đã duyệt trên web; 47 yếu tố: 28 ở đầu ra, 16 ở đầu vào, 3 ở khâu giữa. 13 chuỗi không có yếu tố đầu vào; 11 chuỗi chỉ có một yếu tố; 3 yếu tố chưa có chuỗi số.
- Không chuỗi nào dùng tỷ giá USD/VND hay tăng trưởng tín dụng dù kho đã có số.

## Yếu tố thêm (nguồn: bài học, không có địa chỉ web)

| Chuỗi | Yếu tố | Khâu | Chỉ báo | Tăng là | Trọng số |
|---|---|---|---|---|---|
| Ngân hàng | Tăng trưởng tín dụng | Đầu ra | `vn_credit_ytd` | tốt | chính |
| Ngân hàng | Lợi suất TPCP 10 năm (danh mục trái phiếu bị đánh giá lại) | Đầu ra | `vn10y` | xấu | phụ |
| Bán lẻ điện thoại, điện máy | Tỷ giá USD/VND bán Vietcombank | Đầu vào | `usd_vnd_vcb` | xấu | chính |
| Bán lẻ điện thoại, điện máy | Giá xăng RON95 (vận chuyển) | Đầu vào | `vn_ron95_price` | xấu | nhỏ |
| Thép | Tỷ giá USD/VND bán Vietcombank | Đầu vào | `usd_vnd_vcb` | xấu | phụ |
| Thép | Vốn đầu tư công | Đầu ra | `vn_public_invest_yoy` | tốt | chính |

- Tiền thuê mặt bằng (CPI nhà ở) của bán lẻ không có nguồn số nên không thêm. Than cốc của thép vẫn chưa có chuỗi số (`com_coal` là than nhiệt).
- Nguồn bài học có tên, đơn vị, tháng, không có địa chỉ web; trang ghi tên nguồn không kèm link.
- Đổi nội dung chuỗi nên ba chuỗi cần chủ sở hữu duyệt lại trên web.

## Tăng trưởng tín dụng so cùng kỳ (chủ sở hữu chọn)

Số NHNN là lũy kế từ đầu năm, trong năm gần như chỉ tăng. Đọc số tháng mới nhất so với cùng tháng năm trước, theo điểm: cao hơn quá 1 điểm là tăng, thấp hơn quá 1 điểm là giảm, còn lại đi ngang. Không có số cùng tháng năm trước thì không có chiều, lý do "chưa có số cùng kỳ năm trước"; không nội suy. Ngày 21/12/2026 số mới nhất là 9/2026, kho có từ 10/2025, nên yếu tố này chưa đánh giá được cho tới khi có số 10/2026.
