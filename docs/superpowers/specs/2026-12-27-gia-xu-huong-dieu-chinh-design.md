# Kho giá Xu hướng theo kịp cổ tức và chia tách (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 1/5 từ DHE Phân tích kỹ thuật trung cấp, Bài 03. Sau cổ tức hoặc chia tách, nguồn điều chỉnh lại toàn bộ giá quá khứ của mã, còn lượt cập nhật chỉ đọc 60 ngày cuối: giá
cũ trong `data/trend-sources` ở lại thang cũ và trông như một cú rơi. Ngày 27/12/2026: 31/84 mã trong kho lệch, trong đó 14 mã theo dõi lệch ngay trong 4 năm gần nhất, có mã gấp đôi.
MACD, RSI, mức sụt giảm, mức tăng 3 tháng và các phần đọc kho này sai theo.

- Lúc cập nhật (15:30): trong 60 ngày đọc lại, hơn 5 phiên khác giá đã lưu thì tải lại trọn chuỗi từ ngày đầu đã lưu.
- Lượt 20:00, cuối bước `price-history-sync`: mỗi mã trong kho được so với kho giá dài hạn; hơn 5 phiên lệch trên 0,5% (và hơn một phần trăm làm tròn) thì tải lại trọn chuỗi. Tối đa 40 mã
  một đêm, kết quả ở `trend_scale` trong nhật ký.
- Giá luôn lấy lại từ nguồn. Riêng phần cũ hơn nguồn (VNDirect bắt đầu từ 01/2013, kho có mã từ 2006) được nhân đúng một tỷ lệ, chỉ khi cả 60 phiên trùng đầu tiên cho cùng tỷ lệ đó
  trong sai số làm tròn (chạy thử trên bản sao: 30/31 mã về đúng thang, 1 mã không khớp); không khớp thì giữ chuỗi cũ và báo lỗi.
- Nguồn trả dưới 90% số phiên đã lưu (tính từ ngày đầu nguồn có) thì giữ chuỗi cũ và báo lỗi. Chỉ số và tiền số không bao giờ được điều chỉnh nên không xét.

`market/trend_scale.py`, `market/trend.py` (`_refresh`), `cli.py` (`_realign`).
