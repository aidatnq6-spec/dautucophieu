# Báo cáo kết quả kinh doanh: lãi cổ đông thiểu số, thuế hoãn lại, EPS trên mệnh giá, vốn lưu động ròng (22/12/2026)

Kaizen từ bài "Báo cáo kết quả kinh doanh — thuyết minh chuyên sâu" (Đọc BCTC, Phần I, Long Phan). Chủ sở hữu chọn cả bốn bước.

## Vì sao
- Bài: LNST hợp nhất gồm cả phần của cổ đông không kiểm soát; LNST của cổ đông công ty mẹ mới là giá trị cho cổ đông và là căn cứ EPS.
  EPS so với mệnh giá 10.000 đ (VNM: 5.478 đ, 54,78%). Thuế TNDN = hiện hành + hoãn lại. Vốn lưu động ròng = tài sản ngắn hạn − phải trả
  ngắn hạn quay vòng tạo ra doanh thu.
- Đã có trước: EBIT, EBITDA, phân bổ EBIT, EPS báo cáo so LNST công ty mẹ ÷ cổ phiếu, thuế suất thực tế và dấu hiệu thuế suất thấp, dồn tích,
  lãi không có tiền, vốn chủ đổi ngoài lợi nhuận.

## Nguồn (thử 22/12/2026)
Kho VNDirect có sẵn `npat` (LNST hợp nhất), `minority_profit`, `npat_parent`, `tax_deferred`, `eps`, `current_assets`, `current_liabilities`:
không đồng bộ lại. VNM 2019 khớp bài: EPS 5.478 đ; LNST công ty mẹ 10.581 tỷ, LNST hợp nhất 10.554 tỷ (cổ đông không kiểm soát lỗ 27 tỷ).

## Bước 1: dòng mới trong Bảng số tài chính
- Sau Lợi nhuận trước thuế: LNST hợp nhất, trong đó cổ đông không kiểm soát, phần LNST thuộc cổ đông không kiểm soát (chỉ khi LNST hợp nhất
  dương).
- Nhóm Thuế TNDN: thu nhập thuế hoãn lại ÷ LNST (âm là chi phí hoãn lại), chỉ khi LNST dương và có dòng hoãn lại.
- Nhóm Trên mỗi cổ phiếu: EPS ÷ mệnh giá 10.000 đ.
- Nhóm mới Vốn lưu động ròng (sau Chi phí trả trước): tài sản ngắn hạn − nợ ngắn hạn cuối kỳ; doanh thu thuần ÷ vốn lưu động ròng (bảng quý
  lấy doanh thu 4 quý), không tính khi vốn lưu động ròng không dương. Bài viết "phải trả ngắn hạn"; dùng cả nợ ngắn hạn như công thức Altman.
- Đếm trên 42 mã phi tài chính đang theo dõi có LNST dương (năm gần nhất): vốn lưu động ròng âm 1.
