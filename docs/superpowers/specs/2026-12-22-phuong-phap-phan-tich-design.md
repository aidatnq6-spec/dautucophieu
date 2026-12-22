# Các phương pháp phân tích BCTC: kết cấu chi phí, quy ước chuẩn, 5 nhóm chỉ số

Kaizen từ bài "Các phương pháp phân tích BCTC" (Đọc BCTC, Phần II-I, Long Phan). Chủ sở hữu chọn cả ba bước và bộ ngưỡng "An toàn tối thiểu"
(22/12/2026).

## Vì sao
- Bài: so sánh ngang (với đối thủ, trung bình ngành, chuỗi thời gian), so sánh dọc (tỷ trọng chi phí, lợi nhuận trên doanh thu; tài sản
  trên tổng tài sản), so với quy ước chuẩn (ngưỡng an toàn thanh toán, nợ vay), và 5 nhóm chỉ số: thanh toán, hoạt động, nợ và đòn bẩy,
  sinh lợi, cổ tức và thị trường.
- Đã có trước: trung vị và tứ phân vị ngành (so_sanh_nganh, trang Định giá), trung vị ngành theo quý, /dautu-sosanh, chuỗi quý và năm của
  Bảng số tài chính, tỷ trọng từng dòng trong Bảng cân đối rút gọn, biên gộp, biên EBIT, biên EBITDA, biên ròng.
- Thanh toán nhanh của VNDirect (QUICK_RATIO_AQ) âm ở 32/42 mã đang theo dõi: không dùng. Tự tính (tài sản ngắn hạn − hàng tồn kho) ÷ nợ
  ngắn hạn từ kho BCTC; thanh toán hiện thời tự tính cho cùng số mã dưới mỗi ngưỡng như số VNDirect.

## Bước 1: kết cấu theo doanh thu thuần
- Bảng số tài chính (doanh nghiệp thường), nhóm "Kết cấu theo doanh thu thuần (so sánh dọc)" sau Phân bổ EBIT: giá vốn, chi phí bán hàng,
  chi phí quản lý doanh nghiệp, chi phí lãi vay, chi phí tài chính ngoài lãi vay (chi phí tài chính − lãi vay), LN HĐKD lõi, mỗi dòng ÷
  doanh thu thuần của cùng kỳ; giá vốn, bán hàng, quản lý kèm "so cùng kỳ (điểm %)" (năm trước, hoặc cùng quý năm trước). Doanh thu thuần
  không dương hoặc thiếu dòng thì để trống.
- Số thật 22/12/2026: giá vốn ÷ doanh thu năm gần nhất trong 0–100% ở 42/42 mã.

## Bước 2: so với quy ước chuẩn
- `market/ratio_benchmarks.py`, bộ "An toàn tối thiểu": thanh toán hiện thời dưới 1 lần, thanh toán nhanh (ứng dụng tính) dưới 0,5 lần, nợ
  vay ÷ vốn chủ trên 1 lần, khả năng trả lãi vay 4 quý dưới 1,5 lần, nợ vay ÷ EBITDA 4 quý trên 4 lần hoặc âm (EBITDA âm). Chỉ là dấu
  trên bảng, không vào điểm Chất lượng báo cáo; ngân hàng, chứng khoán, bảo hiểm không có.
- Bảng số tài chính, nhóm Chỉ số tài chính (VNDirect): thêm Nợ vay / EBITDA 4 quý (VNDirect DEBT_EBITDA) và Thanh toán nhanh ngay sau
  thanh toán hiện thời (từ kho BCTC theo quý; trung vị ngành để trống vì các mã cùng ngành không có kho BCTC). Ô vượt ngưỡng chữ đỏ đậm
  gạch chấm, rê chuột thấy quy tắc; chú thích dưới bảng ghi bộ ngưỡng.
- `so_sanh_nganh` (doanh nghiệp thường) thêm `quy_uoc_chuan` riêng: quý so, năm chỉ số với giá trị, ngưỡng, vuot; phần so ngành vẫn
  không gắn nhãn tốt xấu.
- Số thật quý gần nhất (42 mã): thanh toán hiện thời 1, thanh toán nhanh 2, nợ vay ÷ vốn chủ 8, trả lãi 2, nợ vay ÷ EBITDA 11.

## Bước 3: 5 nhóm chỉ số
- `general_ratios.RATIO_GROUPS`: Khả năng thanh toán, Hoạt động, Nợ và đòn bẩy, Sinh lợi, Cổ tức và thị trường (thứ tự của bài), rồi Dòng
  tiền, Tăng trưởng. Thêm Tỷ lệ chi trả cổ tức tiền 4 quý (VNDirect DIVIDEND_PAYOUT_TR) vào bảng; P/E, P/B ở Quy mô và định giá.
- Bảng số tài chính: nhóm Chỉ số tài chính (VNDirect) xếp theo 5 nhóm, mỗi nhóm một dòng tiêu đề "Chỉ số tài chính (VNDirect) · <nhóm>".
- `so_sanh_nganh`: mỗi chỉ số doanh nghiệp thường có `nhom`; `chi_so_tai_chinh` doanh nghiệp thường có `nhom_chi_so`. /dautu-ma xếp bảng
  so ngành theo nhóm và nêu quy_uoc_chuan; /dautu-sosanh xếp chỉ số theo nhóm (plugin 0.85.0).
