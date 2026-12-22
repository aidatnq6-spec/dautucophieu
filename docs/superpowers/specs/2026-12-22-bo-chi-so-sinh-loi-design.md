# Bộ chỉ số sinh lợi: biên LNTT, đệm lãi gộp, bảng sinh lợi cho Claude

Kaizen từ bài "Bộ chỉ số sinh lợi: doanh nghiệp tạo ra lợi nhuận như thế nào" (Đọc BCTC, Phần II-II, Long Phan). Chủ sở hữu chọn cả ba bước
và ngưỡng lãi gộp mỏng từ 80% (22/12/2026).

## Vì sao
- Bài: tỷ lệ lãi gộp (nguồn trả chi phí bán hàng, quản lý; lãi gộp mỏng thì chi phí nhích là lỗ), lợi nhuận biên = LNTT ÷ doanh thu, ROA,
  ROE ở đỉnh cây DuPont, EPS, P/E.
- Đã có trước: biên gộp, biên EBIT, biên EBITDA, biên ròng, kết cấu chi phí theo doanh thu, ROA và ROE (Phân rã ROE), EPS, P/E. Không làm
  độ ổn định biên qua các năm: độ lệch chuẩn biên ròng 5 năm phụ thuộc mức biên của ngành (từ 5 điểm % ở 14/41 mã), không so chung được.

## Bước 1: biên LNTT và đệm lãi gộp
- Bảng số tài chính: "Biên LNTT (lợi nhuận trước thuế ÷ doanh thu thuần)" ngay sau dòng LNTT; "Chi phí bán hàng + quản lý ÷ lợi nhuận gộp
  (đệm lãi gộp)" cuối nhóm Kết cấu theo doanh thu thuần, để trống khi lợi nhuận gộp không dương.

## Bước 2: dấu lãi gộp mỏng
- Dòng đệm lãi gộp mang ngưỡng (`benchmark`, side "ceil", 0,8): ô từ 80% chữ đỏ đậm gạch chấm như quy ước chuẩn; chú thích dưới bảng ghi
  quy tắc. Không vào điểm Chất lượng báo cáo. Số thật năm gần nhất: 4/42 mã.

## Bước 3: bộ chỉ số sinh lợi cho Claude
- `bao_cao_tai_chinh` ky nam (doanh nghiệp thường) thêm `sinh_loi` {năm: bien_gop, bien_lntt, bien_rong, dem_lai_gop, lai_gop_mong}, cùng hàm
  với Bảng số tài chính. /dautu-ma: bảng sinh lợi 5 năm theo tầng của bài (biên gộp, biên LNTT, biên ròng, đệm lãi gộp, ROA, ROE, EPS, P/E
  hiện tại) và câu lãi gộp mỏng (plugin 0.87.0).
