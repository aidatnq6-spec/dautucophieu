# Kiểm chứng quy tắc kỹ thuật (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 1/3 từ DHE Phân tích kỹ thuật trung cấp, Bài 02 (gồm cả quy tắc của Bài 01). Các bài nêu nhiều quy tắc; khối này thử từng quy tắc trên giá thật để biết quy tắc nào đáng dựa
vào. Bài sau (MA, MACD, kênh giá) chỉ thêm dòng. Mô tả quá khứ, không phải tín hiệu mua bán; chỉ dùng dữ liệu công khai.

## Hành vi (trang Thống kê lịch sử)
- Mỗi quy tắc một dòng: bài nói tốt hay kém hơn thường, số lần gặp, mức đứng giữa sau 20 và 60 phiên cạnh mức thường, kết luận "Có", "Không thấy", "Ngược lại", "Lẫn lộn" (hai mốc trái
  nhau) hoặc "Chưa đủ lần" (dưới 8 đợt).
- Cổ phiếu: VN100 hiện hành từ 2016, phần hơn kém VN-Index, chỉ khi mã giao dịch từ 10 tỷ đồng mỗi phiên. VN-Index: từ 2009; hai quy tắc về độ rộng, ngân hàng chỉ từ khi kho đủ mã.
- Các mã đi cùng nhau: phiên được cắt thành đợt h phiên, mỗi đợt là một quan sát (trung bình của quy tắc trừ trung bình thường), kiểm định t hai phía 5%. Giao diện ghi số lần khác biệt do
  may rủi khi thử nhiều quy tắc cùng lúc.
- Bảng nhỏ: theo xu hướng Dow của VN-Index so với mua rồi giữ; quyết định ở giá đóng cửa, có hiệu lực từ phiên sau, mỗi lần đổi mất 0,2%.
- Đỉnh, đáy (`domain/swings.py`): giá đóng cửa đảo chiều từ 10%; chỉ dùng điều đã biết vào ngày đó (có test).

## Chạy
`rule-checks-sync` ở lượt 08:30, mỗi tháng tính một lần (khoảng 1,5 phút tải nến VNDirect); chỉ giữ kết quả trong `data/rule-checks.json`. Dưới 80% số mã đọc được thì giữ kết quả cũ, báo lỗi và
sáng sau thử lại.

## Đã kiểm khi làm (tháng 12/2026, 100 mã)
- 15 quy tắc: không quy tắc nào "Có"; 3 "Ngược lại" (mua đuổi phiên bùng nổ, về sát đáy cũ, lên sát đỉnh cũ); 12 "Không thấy". Riêng may rủi cho khoảng 1,5 trong 30 phép so.
- Từ 2009, 1 đồng thành 5,02 khi mua rồi giữ; 4,48 khi ra lúc xu hướng giảm; 2,20 khi chỉ giữ lúc xu hướng tăng.
- Hạn chế: VN100 là danh sách hôm nay (mã còn trụ lại); VN-Index chưa có cổ tức; chưa trừ phí cổ phiếu.

`domain/rule_checks.py`, `domain/swings.py`, `market/rule_checks.py`, `/internal/history-stats/rules`, `rule-checks.tsx`.
