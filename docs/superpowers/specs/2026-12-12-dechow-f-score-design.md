# F-Score Dechow trong Chất lượng báo cáo (12/12/2026)

Chủ sở hữu duyệt ngày 12/12/2026 (ngưỡng trên 1,85; phát hành chỉ tính cổ phiếu). Kaizen từ bài "Behind the Numbers, buổi 1: Forensic BCTC"
(Long Phan; mô hình Dechow F-Score), sau M-Score Beneish. Doanh nghiệp thường, dữ liệu công khai, không gọi AI.

## Nguồn
- Báo cáo lưu đã có mọi dòng; bản ghi cơ bản lấy thêm theo năm: đầu tư tài chính ngắn hạn (11200), vay dài hạn (13340), hàng tồn kho (11400).
  Đã có: tiền, đầu tư tài chính dài hạn, vay ngắn hạn, phải thu ngắn hạn, TSNH, nợ ngắn hạn và dài hạn, TSCĐ hữu hình, doanh thu, LNST, tiền
  thu từ phát hành cổ phiếu.
- Đối chiếu bài học: TTF 2014: 2,01 (đáng kể), 2015: 2,50 (cao); JVC năm tài chính 2014/15: 1,27 (cao hơn bình thường), kỳ sau 1,45.
- 41 mã theo dõi tính được, năm gần nhất: trên 1: 17 mã, trên 1,85: 10 mã, trên 2,45: 2 mã.

## Cách tính (Dechow, Ge, Larson & Sloan 2011, mô hình 1)
- Dồn tích RSST = (ΔWC + ΔNCO + ΔFIN) ÷ tổng tài sản bình quân; WC = (TSNH − tiền − đầu tư ngắn hạn) − (nợ ngắn hạn − vay ngắn hạn);
  NCO = (tổng tài sản − TSNH − đầu tư dài hạn) − (nợ dài hạn − vay dài hạn); FIN = (đầu tư ngắn hạn + dài hạn) − (vay dài hạn + vay ngắn hạn).
- Thay đổi phải thu, thay đổi tồn kho: chênh lệch trong năm ÷ tổng tài sản bình quân.
- Tài sản mềm = (tổng tài sản − TSCĐ hữu hình − tiền) ÷ tổng tài sản.
- Doanh thu thu tiền = doanh thu − thay đổi phải thu; tốc độ thay đổi so với năm trước (cần phải thu của 3 năm).
- Thay đổi ROA = LNST ÷ tổng tài sản bình quân, năm nay trừ năm trước (cần tổng tài sản 3 năm).
- Phát hành = 1 khi có tiền thu từ phát hành cổ phiếu, nhận vốn góp trong năm. Không tính đi vay: VNDirect không tách vay dài hạn khỏi vay ngắn
  hạn quay vòng (tính cả thì 39/41 mã bằng 1).
- Giá trị dự báo = −7,893 + 0,790·RSST + 2,518·phải thu + 1,191·tồn kho + 1,979·tài sản mềm + 0,171·doanh thu thu tiền − 0,932·ROA + 1,029·phát hành;
  xác suất = eᵛ ÷ (1 + eᵛ); F = xác suất ÷ 0,37%.

## Dấu hiệu "F-Score (Dechow) cao"
- Chất lượng báo cáo, sau "Tiền mặt tại quỹ lớn". Bật khi F **lớn hơn 1,85**. Luôn hiện F, mức của Dechow (bình thường; trên 1 cao hơn bình
  thường; trên 1,85 đáng kể; trên 2,45 cao), xác suất và 7 biến.
- Thiếu một dòng, tổng tài sản hoặc doanh thu thu tiền năm trước không dương: không đánh giá được. Chỉ hiện trên trang.

## Sau khi merge
`fundamentals-sync` cho các mã không thuộc ngành tài chính (khóa mới trong bản ghi cơ bản; báo cáo lưu không đổi).
