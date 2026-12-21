# Sự kiện vĩ mô → ngành (MAI buổi 5 mục 8), 21/12/2026

Bài học khép lại bằng trình tự "sự kiện vĩ mô X → biến Y → cơ chế truyền dẫn → ngành". Chuỗi giá trị đã gắn mỗi biến vào khâu nó tác động của từng ngành ([2026-12-21-chuoi-gia-tri-mai-b05-design.md](2026-12-21-chuoi-gia-tri-mai-b05-design.md)); bảng này đọc theo chiều ngược lại: chọn một biến, xem mọi chuỗi chịu tác động. Chủ sở hữu chọn nhóm theo bài và có công cụ MCP.

## Nhóm biến

| Nhóm | Chỉ báo |
|---|---|
| Lãi suất | `deposit_12m`, `vn_interbank_on`, `vn10y` |
| Tỷ giá | `usd_vnd_vcb` (và các chuỗi tỷ giá khác nếu sau này có chuỗi giá trị dùng) |
| Giá dầu | `wti`, `brent`, `vn_ron95_price` |
| Cầu trong nước | `vn_retail_yoy`, `vn_public_invest_yoy`, `vn_credit_ytd`, `vn_fdi_disbursed_yoy`, `vnindex_value` |
| Hàng hóa, cước và chỉ báo khác | mọi chỉ báo còn lại có chuỗi giá trị dùng (giá hàng hóa thế giới, cước, nước về hồ, nhu cầu ở Mỹ, biên lọc dầu) |

## Mỗi dòng

Một yếu tố của một chuỗi: tên chuỗi và ngành ICB, đã duyệt hay chưa, khâu (đầu vào, trung gian, đầu ra), tên yếu tố và chỉ báo, biến tăng là tốt hay xấu cho chuỗi, trọng số, chiều 1 tháng và tác động hiện tại như Chuỗi giá trị đọc (chưa đánh giá được thì kèm lý do). Xếp theo trọng số rồi tên chuỗi. Yếu tố sự kiện (không có chuỗi số) không vào bảng. Mỗi nhóm đếm số dòng tốt, xấu, trung tính, chưa đánh giá được.

## Nơi dùng

- Trang Vĩ mô, dưới Đồng hồ đầu tư: nút chọn nhóm (kèm số chuỗi), bảng các dòng. `GET /internal/macro/sector-impact`, `market/macro_impact.py`. Chỉ đọc dữ liệu thị trường, không cần kho cá nhân.
- MCP `su_kien_vi_mo(nhom)`: cùng hàm, một nhóm hoặc cả năm; tên mã và tên doanh nghiệp niêm yết trong chữ thành `[mã]`, `[doanh nghiệp]` như `chuoi_gia_tri`; không nêu mã nào thuộc chuỗi.

## Giới hạn

Tác động là phép tính trên chiều 1 tháng của chỉ báo theo chiều tốt/xấu đã duyệt, không phải dự báo, không đo độ lớn tác động.

**Bổ sung 21/12/2026 (chủ sở hữu chọn): nhóm Xuất nhập khẩu (Hải quan).** Các chuỗi số xuất nhập khẩu theo tháng của Cục Hải quan (`CUSTOMS_SERIES`) ra khỏi nhóm Khác thành nhóm thứ sáu "Xuất nhập khẩu (Hải quan)" (`xuat_nhap_khau`, trước Khác), có nút và bộ đếm riêng. Chiều của các dòng này là phép so Chuỗi giá trị dùng cho số Hải quan: tổng 3 tháng gần nhất so với cùng 3 tháng năm trước (ngưỡng ±5%), không phải chiều 1 tháng; lời giải thích của khối và của công cụ MCP nói rõ điều đó.
