# Chỉ số hoạt động HPG: vòng quay phải thu, phải trả, so ngành, biểu đồ chu kỳ tiền, tồn kho phình

Ngày: 22/12/2026 · Bài học: Phần 2-III, "Chỉ số Hoạt động HPG" (BCTC hợp nhất 2021). Tiếp theo spec [Bộ chỉ số hoạt động](2026-12-22-bo-chi-so-hoat-dong-design.md).

## Đối chiếu bài với VNDirect (HPG 2021)
- Số gốc của bài khớp VNDirect: giá vốn 108.571 tỷ, tồn kho 42.134 / 26.286, doanh thu thuần 149.680, phải thu ngắn hạn 7.662 / 6.124, phải trả người bán ngắn hạn 23.729 / 10.915.
- Bài tính sai ba kết quả: DIO ghi 110,01 ngày (365 ÷ 3,17 = 115,1; ứng dụng 115,0); DPO ghi khoảng 250 ngày (365 ÷ 6,27 = 58,2; ứng dụng 58,2); CCC ghi −120 ngày, thực tế dương: 67,7 ngày (ứng dụng, DSO trên phải thu khách hàng 10,9 ngày) hoặc 73,6 ngày (DSO trên toàn bộ phải thu ngắn hạn 16,8 ngày như bài).
- Ứng dụng giữ DSO trên phải thu khách hàng: phải thu ngắn hạn gồm cả trả trước cho người bán và phải thu khác, không phải tiền khách hàng nợ.

## Bước 1 — Vòng quay phải thu và phải trả
- Nhóm Chỉ số hoạt động của Bảng số tài chính thêm "Vòng quay phải thu" (doanh thu ÷ phải thu khách hàng bình quân) và "Vòng quay phải trả" (giá vốn ÷ phải trả bình quân), lần/năm, sau vòng quay hàng tồn kho; quý tính trên 4 quý.
- `bao_cao_tai_chinh` kỳ năm: `chu_ky_tien` thêm `vong_quay_phai_thu`, `vong_quay_phai_tra` (plugin 0.90.0).
- Nhãn dòng giữ ngắn (ô nhãn không xuống dòng, bảng 8 quý ở 1440px).

## Bước 2 — DPO trên trang Ngành
- So sánh cùng ngành thêm Số ngày phải trả (DPO_TR_AVG5Q của VNDirect) giữa số ngày tồn kho và chu kỳ tiền; tệp chỉ số HOSE có mã này từ bộ mã đầu tiên (352/398 tệp có DPO quý gần nhất lúc làm).
- Lưu ý của trang thêm "phải trả" vào các chỉ số mà cao hơn không phải lúc nào cũng tốt.

## Bước 3 — Biểu đồ chu kỳ tiền
- Góc nhìn năm của Bảng số tài chính, dưới Cây DuPont: mỗi năm đang hiện một cột, tồn kho và thu tiền chồng phía trên đường 0, trả người bán phía dưới, chấm CCC kèm số ngày.
- Số như nhóm Chỉ số hoạt động của bảng; năm thiếu một trong bốn số để trống và chú thích ghi tên năm cùng lý do; không có năm nào đủ số thì không vẽ.

## Bước 4 — Tồn kho phình nhanh hơn doanh thu (Chất lượng báo cáo)
- Nhãn `inventory_piling`, bước 3 "Dồn tích", năm gần nhất so năm trước.
- Bật khi số ngày tồn kho tăng từ 30 ngày (`PILING_DAYS`, chủ sở hữu chọn) và tồn kho tăng nhanh hơn doanh thu từ 20 điểm % (`PILING_GAP`).
- Thiếu giá vốn, tồn kho 3 năm hay doanh thu 2 năm thì "chưa đủ số" kèm lý do. Chỉ là điểm cần đọc thuyết minh hàng tồn kho, không kết luận.
- Đếm lúc làm (42 mã đang theo dõi): DIO tăng từ 30 ngày 5 mã, trong đó 4 mã có tồn kho tăng nhanh hơn doanh thu từ 20 điểm %.
