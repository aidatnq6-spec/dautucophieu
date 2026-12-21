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

## Tỷ giá cho các chuỗi có chiều tiền tệ rõ (chủ sở hữu chọn 21/12/2026)

Tỷ giá USD/VND bán Vietcombank, trọng số phụ, dẫn bài học và trang báo cáo mà khâu của chuỗi đã trích.

- Nhập đầu vào bằng USD, bán bằng đồng (đầu vào, tăng là xấu): Sữa, Nhiệt điện khí, Xăng dầu.
- Thu bằng USD, chi phí bằng đồng (đầu ra, tăng là tốt): Dệt may, Cao su tự nhiên, Dịch vụ công nghệ thông tin (một phần doanh thu bằng yên Nhật, chưa có tỷ giá), Khoan dầu khí.
- Không thêm khi chiều lẫn lộn: Phân bón (khí theo USD, 25–30% sản lượng xuất khẩu), Tôn mạ (40% HRC nhập, khoảng 40% sản lượng xuất), Mía đường, Vận tải biển (cước USD, nợ vay USD), Ống nhựa (PVC phần lớn mua trong nước).
- Với số 21/12/2026 (tỷ giá +1,04% một tháng), nhãn tổng đổi ở bốn chuỗi: Khoan dầu khí và Dệt may từ trung tính sang thuận gió, Nhiệt điện khí từ thuận gió sang trung tính, Sữa từ trung tính sang ngược gió. Bảy chuỗi cần duyệt lại.

## Phép so 1 tháng dài hơn 45 ngày (chủ sở hữu chọn 21/12/2026)

Mốc của phép so "1 tháng" là điểm cuối cùng cách số mới nhất ít nhất 30 ngày. Chuỗi số thưa (giá trần xăng dầu khi thiếu kỳ) có thể không có điểm nào gần mốc đó, nên phép so trải dài hơn một tháng: giá RON95 từng đọc −28% so với 22/10, tức 8 tuần. Khi mốc cách số mới nhất hơn 45 ngày, chiều vẫn giữ nhưng số đọc ghi `span_days` và `long_span`; trang Chuỗi giá trị, Sự kiện vĩ mô → ngành và Chuỗi tác động vĩ mô ghi ngày mốc và số ngày; MCP `chuoi_gia_tri`, `su_kien_vi_mo` trả `so_sanh_dai`. Chỉ báo theo quý (hai khoảng cách gần nhất giữa các số đều 80–100 ngày) so với quý trước thì không bị đánh dấu: trang ghi "số theo quý: so với quý trước" (chủ sở hữu duyệt 21/12/2026). Cùng ngày đã đọc bổ sung các kỳ giá trần còn thiếu từ 15/10 (thông cáo Bộ Công Thương), nên RON95 nay so với 12/11.
