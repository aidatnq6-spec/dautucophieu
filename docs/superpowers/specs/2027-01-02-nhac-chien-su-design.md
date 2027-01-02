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
Tác động từng ngành của HOSE (bước 4). Không dùng AI, không đọc danh mục.

## Bước 2: khối Chiến sự ở trang Vĩ mô (chủ sở hữu chọn 02/01/2027)
- Đặt đầu tab **Thế giới** (`/macro#chien-su`, `components/war-board.tsx`, `GET /internal/macro/war`, `market/war_board.py`). Đang mở thì tự tải lại mỗi 5 phút.
- **Giá so với trước 01/01/2027:** Brent, WTI, vàng thế giới (PAXG), Bitcoin, USD/VND (Vietcombank), DXY. Mốc là số cuối cùng có ngày từ 25/12 đến
  31/12/2026, cùng nguồn với số mới. Vàng và Bitcoin đọc giá trực tiếp (Coinbase, giữ 1 phút), không đọc được thì dùng giá ngày đã lưu.
  Số mới nhất vẫn là ngày của mốc thì ghi "chưa có số mới", không ghi 0%.
- Dầu là giá cuối OilPrice ghi được trong ngày, đọc ba lượt một ngày, không phải giá thanh toán chính thức. Một phần mức tăng có thể đã nằm trong mốc,
  vì dầu tăng mạnh ngay ngày 31/12. Chênh lệch giá không chứng minh chiến sự là nguyên nhân.
- **Dòng thời gian:** mọi tiêu đề lọt bộ lọc, mới nhất trước, kèm số báo cùng đưa loại đó trong 6 giờ; tin mới có một báo ghi rõ. Bước `war-news`
  lưu vào `data/war-news.json`, giữ 90 ngày, mỗi link một lần. Hiện giờ đọc gần nhất và báo không đọc được; quá 30 phút chưa đọc thì ghi rõ.
- Cách khác đã bỏ: trang đọc RSS mỗi lần mở (chậm, mất tin cũ khi báo đẩy khỏi RSS); đặt ở tab Tổng quan (tab đó đã dài).
- **Qua MCP (chủ sở hữu yêu cầu 02/01/2027):** công cụ `chien_su` trả cùng khối này cho Claude, từ tệp đã lưu; riêng vàng và Bitcoin đọc giá trực tiếp như trang web.

## Bước 3: nhắc khi giá dầu, vàng biến động mạnh (chủ sở hữu chọn mức Vừa 02/01/2027)
- **Ngưỡng: dầu Brent 5%, vàng 3%.** Đo trên số đã lưu: năm 2026 Brent đổi từ 5% trở lên giữa hai ngày liền nhau khoảng 45 lần một năm (khoảng 4 lần
  một tháng); vàng đổi từ 3% so với 24 giờ trước 13 lần trong 129 ngày (giá từng giờ, từ 24/08/2026; khoảng 3 lần một tháng). Các mức khác đã đưa ra:
  3% và 2,5% (khoảng 9 và 5 lần một tháng), 7% và 4% (khoảng 2 và 0,5 lần). Không có giá dầu theo giờ nên số lần thật của dầu có thể cao hơn.
- Chỉ Brent, không thêm WTI, để một cú sốc dầu không bị nhắc hai lần.
- **Mốc so:** Brent so với giá cuối ứng dụng đọc được của ngày trước (ngày New York, như kho vĩ mô; mốc quá 5 ngày thì không so). Vàng (PAXG, Coinbase)
  so với 24 giờ trước do chính nguồn ghi.
- **Nhịp:** lệnh `market-moves` chạy cùng tác vụ `InvestmentAgent-WarNews`; vàng 5 phút, dầu (trang giá OilPrice, chậm khoảng 10 phút) 15 phút một lần.
  Giá dầu có dấu giờ cũ hơn 6 giờ là lúc thị trường nghỉ, không xét.
- **Chống lặp:** mỗi chiều một lần cho mỗi ngày New York (dầu) hoặc 24 giờ (vàng); nhắc thêm khi giá qua thêm trọn một ngưỡng nữa (5%, 10%, 15%…).
- **Ban đêm:** 22:00–06:00 gom đến 06:00, kèm giá lúc gửi. Cùng một chiều thì giữ mức lớn nhất.
- **Nội dung:** giá, mốc, mức đổi, giờ; kèm tối đa 3 tin chiến sự có từ 2 báo trong 6 giờ trước đó, ghi rõ không khẳng định là nguyên nhân.
- Nguồn không đọc được quá 2 giờ thì bước báo lỗi. Trạng thái ở `data/alerts/market-moves.json`. Không dùng AI, không đọc danh mục.
- Cách khác đã bỏ: gộp vào `war-news` (một nguồn tin lỗi sẽ kéo theo cảnh báo giá); ngưỡng theo độ biến động gần đây (khó hiểu, đổi theo ngày).

## Bước 4: nhóm dầu khí khi dầu biến động mạnh (chủ sở hữu chọn khối nhỏ 02/01/2027)
- **Đo thử trước khi làm:** sau các lần Brent tăng từ 10% trong 5 phiên, 2 trong 48 phép đo của mọi ngành vượt mức 5%, riêng may rủi cũng cho 2,4. Ngay trong
  tuần dầu chạy thì nhóm dầu khí phản ứng, và dầu giảm tác động rõ hơn dầu tăng. Hàng không, vận tải, phân bón, nhựa (HVN, VJC, GMD, DPM, DCM, BMP)
  không thấy tác động rõ. Vì vậy chỉ hiện nhóm dầu khí; bảng đủ mọi ngành đã bỏ vì phần lớn là số nhiễu.
- **Đo lại khi làm (02/01/2027):** tính cả tuần dầu chạy, các ngành khác có 6–8 trong 68 phép đo ở mức rõ (tùy mốc đầu của lịch; bản đang dùng: 6) (Y tế, Truyền thông, Dịch vụ tài chính…); 7–15% cách
  dời ngày cũng cho từ ngần ấy (bản đang dùng: 15%). Chưa đủ để kết luận, nhưng không sạch như lần đo đầu; trang ghi đúng con số này thay vì nói là không có.
- **Khối con** "Nhóm dầu khí khi dầu biến động mạnh" trong Chiến sự: ngành Dầu khí (ICB cấp 2), GAS, PVD, PVT, PLX, BSR; hai bảng dầu tăng và dầu giảm.
- **Cách đo** (`domain/oil_shocks.py`): cú sốc là Brent (FRED) đổi từ 10% trong 5 phiên, hai lần cùng chiều cách nhau ít nhất 60 ngày. Từ phiên HOSE cuối
  trước khi dầu bắt đầu chạy, xem 6 phiên (tuần dầu chạy và một phiên sau) và 25 phiên (thêm khoảng 20 phiên). Mức chênh là thay đổi của mã (ngành: mức
  giữa của các mã, ít nhất 3) trừ mức giữa cả sàn (ít nhất 50 mã), rồi trừ mức chênh trung bình của mọi ngày.
- **"Rõ"** khi dưới 5% các cách dời cả loạt ngày sốc đi cho mức chênh lớn bằng hoặc hơn. Dưới 8 lần thì không tính. Một câu cho biết các ngành khác có bao
  nhiêu phép đo ở mức đó và bao nhiêu phần trăm cách dời ngày cũng cho từ ngần ấy (các phép đo liên quan nhau nên không so với 5% số phép đo).
- **Lịch:** `oil-shocks-sync`, lượt 08:30, mỗi tháng tính một lần, chỉ giữ kết quả ở `data/oil-shocks.json`; đổi cách đo thì tăng `VERSION`.
- **Giới hạn ghi trên khối:** mọi cú sốc dầu, không riêng chiến tranh; không có mã đã hủy niêm yết; 5 mã do ứng dụng chọn vì gắn với dầu khí. Phản ứng xảy ra
  cùng lúc dầu chạy nên khi nhận tin thì một phần đã qua. Không phải dự báo hay khuyến nghị.
