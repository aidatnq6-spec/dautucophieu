# Hỏi đáp qua Telegram

Chủ sở hữu yêu cầu ngày 02/01/2027: hỏi thẳng trên Telegram ở điện thoại và phần mềm trả lời. Mục đích: xem nhanh một mã, danh mục, tiền sắp về
khi không ngồi trước máy; trang web chỉ mở được trên máy này.

## Các cách đã cân nhắc
- **Từ khóa và nút bấm, trả lời trên máy (đã chọn):** không tốn tiền, không gửi câu hỏi cho AI, cùng số với trang web. Câu lạ thì bot nói chưa hiểu.
- Thêm AI để hiểu câu tự do: tốn ngân sách, và câu hỏi về danh mục không được gửi cho AI.
- Chỉ gửi link về trang web: điện thoại không mở được trang trên máy.

## Các bước
1. **Bước 1 (làm trước):** sáu câu hỏi nhanh của Trợ lý, hỏi theo mã, `/menu`.
2. Bước 2: thị trường, vĩ mô, vàng, chiến sự, mùa báo cáo.
3. Bước 3: giữ trên máy các câu bot chưa hiểu; mỗi tháng chủ sở hữu chọn câu nào cần dạy.

## Quy tắc
- Chỉ trả lời **một tài khoản Telegram đã ghép**, trong **chat riêng** hoặc trong **nhóm chỉ có chủ sở hữu và bot** (chủ sở hữu chọn 02/01/2027, vì bản tin
  đang gửi vào một nhóm như vậy). Mỗi câu hỏi trong nhóm đều hỏi Telegram số thành viên; có người thứ ba, hoặc không biết được số, thì không đưa số nào.
  Người khác nhắn thì bot im lặng. Chưa ghép mà gõ `/menu` thì bot chỉ cách ghép.
- Chỉ đọc: không sửa sổ, không đặt lệnh, không khuyên mua bán. Câu trả lời không dùng AI; tin thoại được chuyển thành chữ bằng mô hình chạy trọn trên máy
  ([nghe giọng nói](2027-01-02-nghe-giong-noi-design.md), chủ sở hữu đồng ý 02/01/2027).
- Thiếu số thì nói thiếu. Không đọc được phần mềm thì nói không đọc được, không coi là "không có gì".
- Máy tắt hay ngủ thì im lặng; bật lại thì trả lời tin còn chờ, ghi rõ trả lời muộn và giờ đã hỏi. Telegram giữ tin chờ tối đa 24 giờ.
- Câu trả lời đi qua máy chủ Telegram, như các tin nhắc hiện nay.
- Nhật ký (`logs/telegram-chat.log`) chỉ ghi lỗi, không ghi câu hỏi, câu trả lời, ID tài khoản hay token.

## Ghép tài khoản
Chat nhận bản tin là một nhóm, nên ID đã lưu không cho biết ai là chủ sở hữu. Cài đặt → Hỏi đáp qua Telegram → **Tạo mã ghép** hiện mã 6 số, dùng một lần
trong 10 phút, hỏng sau 5 lần nhập sai. Nhắn mã cho bot (chat riêng, hoặc nhóm chỉ có hai bên) là ghép xong. Ghép lại thì thay tài khoản cũ; **Bỏ ghép** thì bot ngừng trả lời.
Lưu ở `data/telegram-chat/` (mã chỉ lưu dạng băm).

## Cách chạy
- Tác vụ Windows `InvestmentAgent-TelegramChat`, chạy từ lúc đăng nhập, tự chạy lại khi dừng; `update-app.ps1` khởi động lại cùng ứng dụng.
- Hỏi Telegram bằng `getUpdates` chờ dài 50 giây, không mở cổng nào ra Internet.
- Số lấy từ API nội bộ có chữ ký, cùng đường với trang web, nên không tính lại ở chỗ thứ hai.
- Cách hiểu câu chuyển từ `apps/web/src/lib/assistant.ts` sang Python; hai bên chạy chung một tệp ca kiểm tra (`assistant-cases.json`) để không lệch nhau.
  Phần mở trang của Trợ lý web không có ở Telegram.
- "Bản tin" gửi trọn bản tin phiên gần nhất, nhiều phần khi dài.
- Tình trạng hệ thống báo khi đã ghép mà phần nghe tin không chạy quá 5 phút.

## Bước 2: số công khai (chủ sở hữu chọn 02/01/2027)
Bốn nút ở cuối menu, hoặc nhắn bằng chữ; mỗi câu trả lời có nút sang ba mục còn lại. Mọi số kèm ngày hoặc giờ của nó; phần nào không đọc được
thì nói riêng phần đó.
- **Thị trường:** VN-Index (phiên, 20 phiên, trung bình 20 phiên), P/E và P/B của VN-Index kèm ngày và trung vị từ 2013 (số của trang Định giá), độ rộng cả sàn HOSE, giá trị giao dịch, khối ngoại, chỉ số châu Á.
- **Vĩ mô:** các dòng của bảng tóm tắt ở trang Vĩ mô, giữ nguyên nhãn và ngưỡng; ⚠ là dòng đang cảnh báo.
- **Vàng:** vàng miếng SJC và nhẫn tròn 999.9 của Phú Quý, Ngọc Thịnh (đồng/chỉ), giá thế giới, chênh lệch SJC với giá thế giới quy đổi.
- **Chiến sự:** 3 tiêu đề mới nhất kèm link và số báo cùng đưa; giá dầu, vàng, Bitcoin, tỷ giá so với trước 01/01/2027. Chênh lệch giá không
  chứng minh chiến sự là nguyên nhân.
- Trợ lý trên web vẫn mở trang khi gõ các từ này.

## Mùa báo cáo (chủ sở hữu chọn 02/01/2027)
Nút "Mùa báo cáo", nút "Báo cáo quý" dưới mỗi mã, hoặc nhắn "mùa báo cáo", "báo cáo FPT". Số và dấu hiệu lấy nguyên từ trang Mùa báo cáo.
- **Cả mùa:** bao nhiêu mã theo dõi đã có báo cáo, số mã tăng và giảm so cùng kỳ, mã mới trong 3 ngày, mã chưa có kèm ngày VNDirect đưa số cùng quý năm
  trước lên (không phải ngày công ty công bố), mã đang nắm chưa rà luận điểm, mã lãi chưa thành tiền và tiền vượt xa lợi nhuận. Danh sách dài thì cắt và ghi còn bao nhiêu.
- **Một mã:** lợi nhuận quý, so cùng kỳ, so quý trước, lũy kế, % kế hoạch năm, so dự phóng đã nhập, nhãn đổi (mùa quý 4), điều kiện bị phá.
- Chỉ xem: kết luận sau báo cáo vẫn ghi trên web.

## Nút dưới bản tin (chủ sở hữu chọn 02/01/2027)
Tin cuối của bản tin sau phiên có ba nút: "Hôm nay cần để ý gì", "Danh mục hôm nay", "Tất cả câu hỏi"; bot trả lời ngay trong nhóm đó, theo quy tắc ở trên.
Chỉ có nút khi đã ghép tài khoản. Telegram từ chối nút thì bản tin vẫn gửi, không có nút. Bản tin vẫn gửi một lần và không sửa.

## Margin (chủ sở hữu hỏi 02/01/2027)
Nhắn "margin", "dư nợ", "ký quỹ": dư nợ cho vay của các công ty chứng khoán cuối quý mới nhất, so với quý trước, so với vốn chủ và mức cao nhất từ 2021.

## Bước 3: câu bot chưa hiểu (chủ sở hữu yêu cầu 02/01/2027)
- Câu bot chưa hiểu được lưu trên máy (`data/telegram-chat/unknown.json`, tối đa 200 câu, mỗi câu 200 ký tự, câu cũ nhất rời đi trước), kèm số lần hỏi và lần
  gần nhất. Không vào nhật ký, không gửi cho AI. Không đọc được danh sách theo dõi thì không lưu, vì câu đó có thể là một mã.
- Cài đặt → Hỏi đáp qua Telegram → Câu bot chưa hiểu: chọn câu trả lời rồi bấm **Dạy**; bot hiểu ngay, kể cả khi các chữ đó nằm trong một câu dài hơn.
  **Bỏ câu này** thì xóa khỏi danh sách; **Quên** thì bỏ điều đã dạy.
- Điều đã dạy chỉ dùng khi bot chưa hiểu câu theo từ khóa, nên không đổi được câu bot đã hiểu. Chỉ có ở Telegram, Trợ lý web không dùng.
- Đầu mỗi tháng, từ 08:00, bot nhắc một lần nếu còn câu chờ; tin nhắc chỉ ghi số câu, không ghi nội dung.

## Giới hạn
- Trong nhóm, Telegram chỉ đưa cho bot các lệnh `/…` và lượt bấm nút; muốn bot đọc câu gõ thường thì đặt bot làm quản trị viên của nhóm.
- Chỉ trả lời mã đang theo dõi.
- Ai cầm được điện thoại hoặc tài khoản Telegram của chủ sở hữu thì hỏi được; mất máy thì bấm Bỏ ghép.
