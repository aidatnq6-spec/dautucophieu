# Bộ chỉ số hoạt động: vòng quay tài sản và chu kỳ tạo tiền

Ngày: 22/12/2026 · Bài học: Phần 2-III, "Bộ chỉ số Hoạt động Vòng quay tài sản và chu kỳ tạo tiền".

## Mục tiêu
Đưa vòng quay tồn kho, số ngày tồn kho, thu tiền, trả người bán và chu kỳ chuyển đổi tiền mặt vào Bảng số tài chính; nhắc khi doanh nghiệp kéo dài trả người bán lúc thiếu tiền; cho Claude đọc chu kỳ tiền từng năm.

## Bước 1 — Chỉ số hoạt động trong Bảng số tài chính
- Nhóm "Chỉ số hoạt động (số dư bình quân, 365 ngày)" gồm vòng quay hàng tồn kho (x), DIO, DSO, DPO, CCC (ngày, một chữ số thập phân).
- Số dư bình quân đầu và cuối kỳ. Năm: cuối năm và cuối năm trước. Quý: cuối quý và cùng quý năm trước, trên 4 quý giá vốn, doanh thu; nhãn kỳ quý thêm "(4 quý)".
- DSO trên phải thu khách hàng ÷ doanh thu thuần; DPO trên phải trả người bán ngắn hạn ÷ |giá vốn| (báo cáo không có số hàng mua vào); CCC = DIO + DSO − DPO.
- Thiếu một số dư hay dòng lưu chuyển thì ô trống, không ước lượng.
- Chỉ số tài chính VNDirect thêm "Số ngày phải trả" (DPO_TR_AVG5Q) vào nhóm Hoạt động.
- Nhãn dòng giữ ngắn để bảng 8 quý không cuộn ngang ở 1440px (ô nhãn không xuống dòng); nguồn số dư ghi trong chú thích bảng.

## Bước 2 — Kéo dài trả người bán khi thiếu tiền (Chất lượng báo cáo)
- Nhãn `supplier_stretch`, "Kéo dài trả người bán khi thiếu tiền", năm gần nhất so năm trước.
- Bật khi đủ cả ba: DPO tăng từ 30 ngày (`STRETCH_DAYS`), lưu chuyển tiền từ hoạt động kinh doanh âm, tiền và đầu tư ngắn hạn nhỏ hơn vay ngắn hạn. Ngưỡng do chủ sở hữu chọn.
- Thiếu giá vốn hay phải trả người bán ngắn hạn 3 năm thì nhãn là "chưa đủ số" kèm lý do; báo cáo cơ bản VNDirect thêm `cogs`, `payables_st` từ lần dựng lại 20:00.

## Bước 3 — Chu kỳ tiền cho Claude
- `bao_cao_tai_chinh` kỳ năm trả `chu_ky_tien` từng năm: `vong_quay_ton_kho`, `so_ngay_ton_kho`, `so_ngay_thu_tien`, `so_ngay_tra_nguoi_ban`, `chu_ky_tien_mat`.
- `/dautu-ma` thêm đoạn "Chu kỳ tiền", `/dautu-sosanh` thêm dòng "Chu kỳ tiền" (plugin 0.89.0).

## Đối chiếu khi làm
- 42/42 mã có ít nhất 4 năm số ngày; CCC năm gần nhất trung vị 98 ngày.
- CCC VNDirect = DIO + DSO − DPO cho 42/42 mã.
- `supplier_stretch` năm gần nhất: 1 bật, 40 không, 1 chưa đủ số.
