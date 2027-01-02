# Nhắc chiến sự Trung Đông qua Telegram

Chủ sở hữu yêu cầu ngày 02/01/2027, sau khi Mỹ và Israel không kích lại Iran ngày 01/01. Mục đích: biết sớm diễn biến đủ lớn để ảnh hưởng đến
cổ phiếu trước giờ HOSE mở cửa, không phải đọc mọi tin chiến sự. Chủ sở hữu chọn gom tin đêm đến 06:00 và làm bước này trước.

## Các cách đã cân nhắc
- **RSS của các báo, lọc bằng từ khóa trên máy (đã chọn):** miễn phí, không gửi gì ra ngoài, chậm vài phút so với lúc báo đăng.
- GDELT (kho tin toàn cầu): ngày 02/01/2027 từ chối 2 trong 3 lần gọi (HTTP 429), không làm nguồn chính được.
- AI đọc tin: hiểu câu tốt hơn nhưng tốn ngân sách và ngoài phạm vi `config/ai-policy.json`.

## Nguồn (`market/war_news.py`)
- BBC (Trung Đông), France 24 (Trung Đông), NPR (thế giới), Tuổi Trẻ (thế giới), Thanh Niên (thế giới). robots.txt xem ngày 02/01/2027.
- Không dùng: VnExpress; Al Jazeera (cấm phần mềm đọc tự động); CNBC (403); RSS VietNamNet, Người Lao Động (đang trả tin cũ nhiều tháng).
- Chỉ giữ tiêu đề, link, tên báo, giờ đăng. Giờ của Tuổi Trẻ viết kiểu Mỹ, không có múi giờ: đọc là giờ Việt Nam.

## Loại tin
Năm loại, chỉ xét tiêu đề: tấn công (tách hai chiều: Iran bị tấn công, Iran tấn công), Hormuz và tàu dầu, cơ sở dầu khí, thêm nước tham chiến,
ngừng bắn. Tiêu đề nói về khả năng ("cân nhắc", "cảnh báo", "weighs"), bình luận, câu hỏi, bản tổng hợp trong ngày thì bỏ.
"Iran strikes" trong tiếng Anh không rõ ai đánh ai nên bỏ.

## Khi nào nhắc (`services/war_alerts.py`, lệnh `war-news`)
- Một loại chỉ thành sự kiện khi ít nhất 2 báo đăng cách nhau tối đa 6 giờ, trong 12 giờ gần nhất.
- Tin cùng loại đăng trong 6 giờ sau khi đã nhận sự kiện được coi là cùng sự kiện, không nhắc lại.
- Từ 22:00 đến 06:00 không gửi; gom thành một tin ở lượt đầu từ 06:00.
- Tối đa 6 tin một ngày; sự kiện quá mức đó chờ tin 06:00 hôm sau, không bị bỏ.
- Telegram không nhận thì lượt sau gửi lại. Tắt gửi tự động thì bỏ qua, không dồn lại.
- Tin ghi loại, tên báo, giờ đăng, tiêu đề nguyên văn, link, và báo nào không đọc được. Không khuyên mua bán.
- Dưới 2 báo đọc được thì bước báo lỗi (exit 1), Tình trạng hệ thống sẽ nhắc sau 2 lần liên tiếp.
- Trạng thái ở `data/alerts/war-news.json`.

## Lịch
Tác vụ riêng `InvestmentAgent-WarNews`, 5 phút một lần cả ngày (`InvestmentAgent-Alerts` chỉ chạy 09:00–16:35). Máy tắt hay ngủ thì không đọc được.

## Giới hạn
- Hai báo có thể cùng dẫn một hãng tin, nên "2 báo" không phải kiểm chứng độc lập.
- Lọc theo từ khóa có thể sót hoặc nhầm; hai đợt tấn công cùng chiều cách nhau dưới 6 giờ được nhắc một lần.

## Không làm ở bước này
Khối trên trang Vĩ mô, ngưỡng giá dầu và vàng, tác động từng ngành của HOSE (các bước sau). Không dùng AI, không đọc danh mục.
