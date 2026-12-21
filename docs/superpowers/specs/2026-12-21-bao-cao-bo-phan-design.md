# Báo cáo bộ phận và kho toàn văn BCTC

Chủ sở hữu duyệt ngày 21/12/2026, từ bài Đọc BCTC IV.2 "Báo cáo bộ phận (FPT, thuyết minh 34)".

## Vì sao
Số hợp nhất không cho thấy mảng nào tạo lãi, mảng nào ngốn vốn. Báo cáo bộ phận (VAS 28) cho doanh thu, LNTT, tài sản, nợ phải trả theo lĩnh vực
hoặc khu vực, có cột loại trừ hợp nhất và năm trước.

## Nguồn có gì, thiếu gì (thử 21/12/2026)
- VNDirect không có dòng nào theo bộ phận (v4/financial_models của FPT: 696 dòng, mọi nhóm).
- Chỉ có thuyết minh trong BCTC trên CafeF. 8/8 bản thử là bản scan (52–134 trang), OCR trọn mất 35–123 giây một bản.
- OCR trọn 3 bản: 2 bản chỉ có một bộ phận (chỉ đoạn chữ), 1 bản có bảng tài sản, nợ theo lĩnh vực và doanh thu, giá vốn theo khu vực; OCR lệch chữ
  số trong bảng (một mảng đọc ra lớn hơn cột Tổng), nên chỉ nhận dòng cộng khớp.

## Các bước (chủ sở hữu chọn cả bốn)
1. **Kho toàn văn BCTC** (`market/statement_text.py`, `data/bctc-text/<MÃ>/<năm>.json.gz`): BCTC năm gần nhất đã kiểm toán của mỗi mã đang theo
   dõi (tệp của Ý kiến kiểm toán), OCR trọn một lần, giữ chữ từng trang nguyên văn. Chạy riêng ban ngày, cuối lượt 08:30 (chủ sở hữu chọn), tối đa
   30 phút, mỗi bản tối đa 5 phút, lỗi thì thử lại 3 ngày; tệp nguồn đổi thì đọc lại. Đọc trọn trình bày lại (lượt 20:00) dùng kho khi đã có bản đó.
2. **Thuyết minh Báo cáo bộ phận** trên trang mã và công cụ MCP: nguyên văn mục; "chỉ một bộ phận" khi công ty nói vậy; có bảng thì doanh thu, LNTT,
   tài sản, nợ theo mảng chỉ khi các mảng (cùng loại trừ) cộng đúng cột Tổng; tỷ trọng, tài sản thuần, LNTT/tài sản thuần, so năm trước.
3. **Dấu hiệu mảng ngốn vốn** (Chất lượng báo cáo): ngưỡng chủ sở hữu chọn sau khi kho đọc xong, theo số đếm thật.
4. **Gợi ý nhập Số liệu vận hành**: từ bảng đã đọc, gợi ý nhóm "Doanh thu theo mảng"; chủ sở hữu xác nhận từng số trước khi lưu.

## Không làm
Không suy ra bộ phận khi BCTC không trình bày, không sửa số OCR, không phân bổ phần "không phân bổ".
