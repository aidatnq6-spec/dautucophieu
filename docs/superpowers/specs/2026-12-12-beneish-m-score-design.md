# Beneish M-Score trong Chất lượng báo cáo (12/12/2026)

Chủ sở hữu duyệt ngày 12/12/2026 (bước 1 của đề xuất, ngưỡng −1,78). Kaizen từ bài "Behind the Numbers, buổi 1: Forensic BCTC" (Long Phan;
case TTF và JVC, mô hình Beneish M-Score). Doanh nghiệp thường, dữ liệu công khai, không gọi AI.

## Nguồn
- Đã có trong bản ghi cơ bản: doanh thu thuần, lãi gộp, chi phí bán hàng, chi phí quản lý, LNST, tổng tài sản, tài sản ngắn hạn, nợ ngắn hạn,
  nợ dài hạn, TSCĐ hữu hình còn lại, khấu hao (lưu chuyển tiền tệ), dòng tiền kinh doanh.
- Thêm vào báo cáo lưu (tên kiểm trong `v4/financial_models` ngày 12/12/2026): 12500 "Các khoản đầu tư tài chính dài hạn" (`lt_investments`).
  `LINES_VERSION` lên 16. Bản ghi cơ bản lấy thêm theo năm: phải thu khách hàng ngắn hạn (11310, đã lưu) và đầu tư tài chính dài hạn.
- Đối chiếu bài học: JVC năm tài chính kết thúc 31/03/2015 (VNDirect ghi kỳ "2014"): M = −1,46; TTF 2014: −0,39, 2015: −1,44 (bài: TTF có
  1.100 tỷ tồn kho khống phát hiện năm 2016; JVC xóa 573 tỷ ngay kỳ sau, VNDirect ghi dự phòng −573,1 tỷ).
- 42 mã theo dõi, năm gần nhất: 9 mã trên −1,78, 18 mã trên −2,22.

## Cách tính (Beneish 1999, 8 biến)
Năm gần nhất t so với năm t−1:
- DSRI = (phải thu KH ÷ doanh thu)ₜ ÷ (phải thu KH ÷ doanh thu)ₜ₋₁
- GMI = biên gộpₜ₋₁ ÷ biên gộpₜ
- AQI = [1 − (TSNH + TSCĐ hữu hình + đầu tư tài chính dài hạn) ÷ tổng tài sản]ₜ ÷ [cùng tỷ số]ₜ₋₁
- SGI = doanh thuₜ ÷ doanh thuₜ₋₁
- DEPI = [khấu hao ÷ (khấu hao + TSCĐ hữu hình)]ₜ₋₁ ÷ [cùng tỷ số]ₜ
- SGAI = [(bán hàng + quản lý) ÷ doanh thu]ₜ ÷ [cùng tỷ số]ₜ₋₁
- LVGI = [(nợ ngắn hạn + nợ dài hạn) ÷ tổng tài sản]ₜ ÷ [cùng tỷ số]ₜ₋₁ (nguồn không tách vay dài hạn khỏi nợ dài hạn khác: dùng nợ dài hạn)
- TATA = (LNST − dòng tiền kinh doanh)ₜ ÷ tổng tài sảnₜ
- M = −4,84 + 0,920·DSRI + 0,528·GMI + 0,404·AQI + 0,892·SGI + 0,115·DEPI − 0,172·SGAI + 4,679·TATA − 0,327·LVGI

## Dấu hiệu "M-Score (Beneish) cao"
- Chất lượng báo cáo, sau "Có thể bị pha loãng". Bật khi M **lớn hơn −1,78**. Hiện M và 8 chỉ số; quy tắc ghi rõ hệ số ước lượng trên doanh
  nghiệp Mỹ, chỉ là dấu hiệu cần đọc kỹ, không kết luận gian lận.
- Không đánh giá được (không ước lượng, không gán chỉ số bằng 1): thiếu một dòng của năm t hoặc t−1; doanh thu, phải thu KH năm t−1, lãi gộp,
  tổng tài sản, (bán hàng + quản lý), (khấu hao + TSCĐ) không dương; hoặc phần tài sản "khác" (1 − tỷ số AQ) năm t−1 dưới 1% tổng tài sản
  (mẫu số quá nhỏ làm AQI vọt: JVC 2013 cho AQI 43,9 và M = 14,35). Ghi rõ chỉ số nào không tính được và vì sao.
- Chỉ hiện trên trang (Định giá, hồ sơ mã); không vào Bản tin, không gửi Telegram.

## Sau khi merge
`statements-sync --data-dir data --all` (bản 16), rồi `fundamentals-sync` cho các mã không thuộc ngành tài chính.
