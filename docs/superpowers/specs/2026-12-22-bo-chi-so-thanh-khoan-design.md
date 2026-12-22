# Bộ chỉ số thanh khoản và khả năng thanh toán (22/12/2026)

Bài: phần 2, IV.1 "Bộ chỉ số thanh khoản – Khả năng thanh toán của doanh nghiệp". Chủ sở hữu chọn cả ba bước.

## Đối chiếu với bài
- Thanh toán hiện hành = tài sản ngắn hạn ÷ nợ ngắn hạn: đã có (VNDirect CURRENT_RATIO_AQ, mốc dưới 1). Bài: chuẩn 2, dưới 1 rủi ro
  (kiểm toán có thể nghi ngờ khả năng hoạt động liên tục), trên 4 là đọng vốn.
- "Quick ratio" của bài lấy (tiền + tương đương tiền) ÷ nợ ngắn hạn: đó là tỷ số tiền mặt. Thanh toán nhanh chuẩn
  (tài sản ngắn hạn − hàng tồn kho) ÷ nợ ngắn hạn ứng dụng đã tự tính (spec 2026-12-22-phuong-phap-phan-tich-design.md).
- Đếm trên 42 mã có báo cáo (22/12/2026, chỉ đếm): thanh toán hiện hành năm gần nhất dưới 1: 1, 1–2: 23, 2–4: 12, trên 4: 6;
  tỷ số tiền mặt dưới 0,1: 8, 0,1–0,2: 9, 0,2–0,5: 14, 0,5–1: 10, từ 1: 1 (quý gần nhất từ 1: 3).

## Bước 1. Thanh toán bằng tiền
- Mã APP_CASH_RATIO, "Thanh toán bằng tiền ((tiền + tương đương tiền) ÷ nợ ngắn hạn, ứng dụng tính)", từ kho báo cáo (cash ÷
  current_liabilities từng quý), hai số lẻ; thiếu dòng hoặc nợ ngắn hạn không dương thì để trống.
- Nằm sau Thanh toán nhanh trong nhóm Khả năng thanh toán của Chỉ số tài chính (VNDirect) trên Bảng số tài chính. Không có mốc
  (chủ sở hữu chọn: mốc 1 của bài chỉ 1–3/42 mã đạt). Các mã cùng ngành không có báo cáo trong kho nên trung vị để trống.
- `chi_so_tai_chinh` doanh nghiệp thường thêm chi_so_ung_dung: thanh toán nhanh và thanh toán bằng tiền theo các quý của công cụ;
  nhom_chi_so vẫn chỉ gồm mã VNDirect.

## Bước 2. Đọng vốn trên 4 lần
- Thanh toán hiện thời (VNDirect CURRENT_RATIO_AQ) trên 4 lần được đánh dấu riêng "Đọng vốn" (chữ màu vàng sẫm, gạch chấm), không
  phải vượt ngưỡng an toàn; mốc dưới 1 giữ nguyên. Hiện 6/42 mã trên 4.
- `rule_of` thêm upper "4" và upper_text; `so_sanh_nganh.quy_uoc_chuan` dòng thanh toán hiện thời thêm dong_von và nguong_tren.

## Bước 3. Thanh toán bằng tiền trong hai nhãn nợ
- Chất lượng báo cáo không thêm nhãn mới (nhãn "nợ ngắn hạn vượt tài sản ngắn hạn" đã là Vốn ngắn hạn tài trợ tài sản dài hạn).
- Chi tiết "Nợ vay đến hạn trong 12 tháng lớn" (khi vay từ 5% tổng tài sản) thêm "thanh toán bằng tiền (tiền ÷ nợ ngắn hạn …) x lần";
  chi tiết "Vốn ngắn hạn tài trợ tài sản dài hạn" thêm "thanh toán bằng tiền x lần" sau hệ số thanh toán hiện hành. Không đổi điều kiện
  bật nhãn; quý thiếu tiền hoặc nợ ngắn hạn thì giữ chi tiết như cũ.
