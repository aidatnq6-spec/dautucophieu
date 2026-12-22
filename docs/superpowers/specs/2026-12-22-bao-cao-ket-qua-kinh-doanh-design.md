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

## Bước 2: Lãi hợp nhất chảy nhiều cho cổ đông thiểu số (Chất lượng báo cáo, bước Dồn tích)
- `minority_profit`: năm gần nhất, LNST hợp nhất dương, phần của cổ đông không kiểm soát từ 20% (chủ sở hữu chọn; 10%: 17/42 mã, 20%: 10,
  30%: 5, tăng từ 10 điểm trong 3 năm: 5). Chi tiết: LNST hợp nhất, phần thiểu số và tỷ trọng, LNST công ty mẹ (hợp nhất − thiểu số). Lỗ:
  không xét. Kho fundamentals thêm `minority_profit` (VNDirect 23500); chạy `fundamentals-sync` cho các mã phi tài chính sau khi triển khai.

## Bước 3: Lợi nhuận nhờ thuế hoãn lại (Chất lượng báo cáo, bước Dồn tích)
- `deferred_tax_profit`: năm gần nhất, LNST dương, thu nhập thuế hoãn lại (chi phí hoãn lại âm) từ 10% LNST (chủ sở hữu chọn; 5%: 6/42,
  10%: 2, 20%: 0). Chi phí hoãn lại dương không bật.
- Thử trên kho (lãi thiểu số ghép từ kho báo cáo trong bộ nhớ): bật 10 và 2 trên 42 mã, khớp số đếm lúc chọn ngưỡng.

## Bước 4: /dautu-ma trình bày kết quả kinh doanh tầng nấc
- Mục Kết quả kinh doanh của skill: năm gần nhất từ doanh thu thuần, lợi nhuận gộp, EBITDA, EBIT, LNTT, thuế (hiện hành, hoãn lại), LNST
  hợp nhất, phần cổ đông không kiểm soát (% LNST), LNST công ty mẹ; EBIT, EBITDA tự tính từ dòng của `bao_cao_tai_chinh` và ghi công thức;
  EPS kèm EPS ÷ mệnh giá. Mục Chất lượng báo cáo nêu thêm hai dấu hiệu mới. Plugin 0.79.0.

## Theo sau 1: 10 mã bật cờ lãi thiểu số (22/12/2026, chỉ đếm)
7 mã tỷ trọng cao ổn định (từ 20% ít nhất 4/5 năm: cấu trúc tập đoàn), 2 mã vừa tăng (một mã từ khoảng 2% lên 36% trong năm gần nhất),
1 mã dao động 15–24%.

## Theo sau 2: Lãi dịch dần sang cổ đông thiểu số (chủ sở hữu chọn)
- `minority_profit_shift` (bước Dồn tích): tỷ trọng LNST hợp nhất thuộc cổ đông không kiểm soát năm gần nhất cao hơn 3 năm trước từ 10 điểm %,
  cả hai năm LNST dương, không xét mức. Bật 5/42 mã (3 trùng cờ từ 20%, 2 chỉ cờ này), 3 mã chưa xét được (năm lỗ).

## Theo sau 3: LNST công ty mẹ ngoài EPS (chủ sở hữu chọn)
- Bài tính EPS trên LNST công ty mẹ (dòng 20); ở Việt Nam EPS cơ bản còn trừ quỹ khen thưởng, phúc lợi và chia cổ phiếu bình quân. VNDirect chỉ
  có số dư quỹ (14310), không có số trích trong năm: dòng `eps_gap` của Bảng số tài chính (năm) = LNST công ty mẹ − EPS × cổ phiếu cuối kỳ,
  nhãn nói rõ gồm cả quỹ và chênh do cổ phiếu bình quân, không tách. VNM: 1.040 tỷ (9,8%) năm 2019, khoảng 10,5% các năm 2023–2025.
- /dautu-ma giải thích phần chênh này ở mục EPS (plugin 0.80.0).

## Theo sau 4: dấu hiệu LNST công ty mẹ ngoài EPS bất thường — không làm (chủ sở hữu chọn, 22/12/2026)
Đếm trên 42 mã: phần chênh chủ yếu do cổ phiếu bình quân (27 mã vốn góp đổi trong năm gần nhất; 12 mã chênh âm, 4 trong đó vốn góp không
đổi: cổ phiếu quỹ, EPS điều chỉnh hồi tố). Chỉ xét năm vốn góp không đổi 4 năm liền: 8 mã đủ, 0 bật ở 5 và 10 điểm trên trung bình 3 năm.
Dấu hiệu sẽ chủ yếu bắt năm phát hành (đã có cờ riêng); giữ dòng trong Bảng số tài chính.

## Theo sau 5: /dautu-ma bảng lợi nhuận và dòng tiền 5 năm (chủ sở hữu chọn)
Nguyên tắc 5 của bài: so LNST với CFO. Skill lấy `bao_cao_tai_chinh` năm 5 kỳ (trước 3) và trình bày LNST hợp nhất, CFO, CFO ÷ LNST từng
năm (năm lỗ không tính), cộng dồn 5 năm; dẫn sang dấu hiệu lãi không có tiền, dồn tích khi bật. Plugin 0.81.0.
