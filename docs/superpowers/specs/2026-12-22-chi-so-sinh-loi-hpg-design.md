# Chỉ số sinh lợi HPG: EPS cùng cơ sở, chuỗi tăng trưởng, cây DuPont

Chủ sở hữu (22/12/2026), bài "Chỉ số Sinh lợi HPG" (Phần 2-II): làm cả 3 bước; ngưỡng dấu hiệu từ 10 điểm %.

## Đã có, không làm lại
Phân tích dọc theo doanh thu thuần, biên gộp, biên LNTT, biên ròng, ROA, ROE, phân rã DuPont (dùng tổng tài sản và vốn chủ bình quân),
tăng trưởng % so cùng kỳ và kép 3 năm của doanh thu, lợi nhuận gộp, LNST công ty mẹ.

## Đối chiếu số của bài (VNDirect, HPG)
- Biên gộp 2021: 27,5%, khớp.
- "Tăng trưởng doanh thu 2021: 166,1%" là doanh thu năm nay ÷ năm trước (149.680 ÷ 90.119 tỷ = 1,661); tăng trưởng là +66,1%.
- ROE 2021 của bài 66,72% không khớp: LNST công ty mẹ ÷ vốn chủ công ty mẹ bình quân = 46,1%.
- EPS năm VNDirect không cùng số cổ phiếu qua các năm có thưởng cổ phiếu (2018 → 2019: LNST −12%, EPS −32%): trên các mã theo dõi,
  97/225 cặp năm có tăng trưởng EPS lệch tăng trưởng LNST hơn 10%. Không tính tăng trưởng EPS thẳng từ chuỗi đó.

## Bước 1. EPS % so cùng kỳ (cùng cơ sở cổ phiếu)
- Dòng năm trong Bảng số tài chính, nhóm Trên mỗi cổ phiếu. Số: EPS cơ bản năm nay ÷ EPS năm trước như chính công ty trình bày lại, trên
  trang báo cáo kết quả kinh doanh đã kiểm toán mà Ý kiến kiểm toán đã giữ (`data/audit-opinions/`, `kqkd`).
- Chỉ đọc dòng lãi cơ bản (không đọc dòng suy giảm), hai số cuối sau nhãn (trên dòng, hoặc dòng sau khi nhãn đứng riêng); số ngăn nghìn
  bằng dấu chấm, lỗ trong ngoặc.
- Chỉ nhận khi EPS năm nay đọc được bằng EPS VNDirect của năm, và EPS năm trước trên trang nằm trong khoảng 1/3 đến 3 lần EPS VNDirect năm
  trước (điều chỉnh vì thưởng cổ phiếu làm số năm trước nhỏ đi nhưng không tới 3 lần; OCR từng đọc "1"), như ngưỡng canh_bao_eps. Ô trống
  ghi lý do: chưa giữ trang, không thấy dòng, không đọc được hai số, khác EPS VNDirect, chưa có EPS VNDirect, năm trước lỗ, năm trước lệch
  quá 3 lần.
- Đếm 22/12/2026: 82/177 năm đã giữ trang có số; 53 năm khác EPS VNDirect (20 năm số trên trang cao hơn 3–150%, có thể VNDirect đã điều
  chỉnh EPS năm đó theo đợt thưởng sau; 29 năm chữ mờ; 4 năm lệch dưới 3%).

## Bước 2. Chuỗi tăng trưởng Doanh thu → LNST → EPS
- Mỗi năm: tăng trưởng doanh thu, LNST công ty mẹ, EPS cùng cơ sở; câu đọc: lợi nhuận tăng nhanh hay chậm hơn doanh thu (biên mở rộng,
  thu hẹp); EPS theo kịp LNST hay không.
- Dòng "LNST công ty mẹ tăng nhanh hơn EPS (điểm %)" = tăng trưởng LNST − tăng trưởng EPS cùng cơ sở; ô đánh dấu từ 10 điểm (lợi nhuận không
  về tới cổ phiếu: phát hành thêm, ESOP, chuyển đổi), chỉ là điểm cần xem.
- `bao_cao_tai_chinh` kỳ năm thêm `chuoi_tang_truong`; /dautu-ma trình bày.

## Bước 3. Cây DuPont
- Hình cây trên tab Tài chính: ROE ở đỉnh; ROA và đòn bẩy; biên ròng và vòng quay tài sản. Năm gần nhất cạnh năm trước, mũi tên tăng giảm.
  Dùng các dòng DuPont đã có, không thêm nguồn.
