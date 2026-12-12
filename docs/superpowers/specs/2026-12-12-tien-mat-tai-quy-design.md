# Tiền mặt tại quỹ (12/12/2026)

Chủ sở hữu duyệt ngày 12/12/2026 (bước 4 của đề xuất, ngưỡng trên 20% tổng tiền). Kaizen từ bài "Behind the Numbers, buổi 1: Forensic BCTC"
(Long Phan; case JVC: 465 tỷ trong 496 tỷ tiền và tương đương tiền ngày 31/03/2015 là tiền mặt tại quỹ, kiểm quỹ ngày 02/04 chỉ còn 5 tỷ).
Dữ liệu công khai, không gọi AI.

## Đổi so với đề xuất
Đề xuất ban đầu là ô nhập tay vì VNDirect chỉ có "Tiền" và "Tương đương tiền". Khi dò lại, thuyết minh Vietcap (nguồn đã duyệt cho Thuyết minh tự
động) có sẵn các dòng tiền theo loại, nên làm tự động, không cần nhập tay.

## Nguồn
- Vietcap `financial-statement?section=NOTE` (tên kiểm trong `financial-statement/metrics` ngày 12/12/2026): noc1 Tiền và tương đương tiền, noc2
  Tiền mặt, noc3 Tiền gửi ngân hàng, noc4 Tiền đang chuyển, noc5 Các khoản tương đương tiền. JVC 2018: 8,1 + 19,2 + 0 + 105,9 = 133,3 tỷ (khớp noc1).
- Vietcap chỉ có thuyết minh JVC từ 2018: không đối chiếu được con số 465 tỷ năm 2015.
- `FIELDS_VERSION` lên 3: các bản ghi cũ đến hạn đọc lại trước tuần của chúng (tối đa 40 mã một lượt, mã theo dõi trước).

## Hiện ở đâu
- Thuyết minh tự động (trang mã): bảng **Tiền theo loại** (tỷ đồng, 5 năm). Công cụ MCP `thuyet_minh`: nhóm `tien`.
- Chất lượng báo cáo: dấu hiệu **Tiền mặt tại quỹ lớn**, sau "Tiền lớn không sinh lãi mà vẫn vay". Bật khi tiền mặt tại quỹ **hơn 20%** tiền và
  tương đương tiền (cả hai số từ thuyết minh, cùng một nguồn). Hiện tỷ lệ năm trước nếu có. Thiếu thuyết minh hoặc tổng tiền không dương: không đánh giá.
- Bản ghi cơ bản lấy theo năm từ thuyết minh: `cash_on_hand`, `cash_notes_total` (tổng tiền của thuyết minh, tách khỏi số VNDirect).

## Sau khi merge
Lượt Thuyết minh tự động tiếp theo đọc lại các mã (bản 3); sau đó `fundamentals-sync` cho các mã không thuộc ngành tài chính.
