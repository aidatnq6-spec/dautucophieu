# Nghe giọng nói trên máy

Chủ sở hữu yêu cầu ngày 02/01/2027: gửi tin thoại cho bot Telegram ("định giá HPG") và tìm kiếm bằng giọng nói trên web. Chủ sở hữu đồng ý cài
`faster-whisper` và dùng mô hình chạy trên máy.

## Các cách đã cân nhắc
- **Whisper large-v3 trên card đồ họa của máy (đã chọn):** giọng không rời máy, không tốn phí, khoảng 0,4 giây một câu, thêm khoảng 2 giây khi phải cân mã.
- Bộ nghe của trình duyệt: Chrome gửi giọng lên Google, và không dùng được cho Telegram.
- Dịch vụ chuyển giọng nói trên mạng: tốn phí, gửi câu hỏi về danh mục ra ngoài.

## Quy tắc
- Giọng chỉ nằm trong bộ nhớ: không ghi tệp, không vào nhật ký, không gửi ra ngoài (tin thoại Telegram vốn đi qua máy chủ Telegram).
- Mô hình chỉ chuyển giọng thành chữ. Câu trả lời vẫn theo từ khóa và số của ứng dụng.
- **Không đoán mã.** Nghe ra đúng một mã đang theo dõi thì dùng. Không thì cân từng mã đang theo dõi với âm thanh: mã đầu hơn mã thứ hai từ 6 điểm thì dùng; kém hơn
  thì hiện tối đa 6 mã gần nhất để bấm; câu không giống mã nào thì để nguyên chữ đã nghe.
- Telegram: câu trả lời mở đầu bằng "Mình nghe: …". Chỉ nghe tài khoản đã ghép, tin dài tối đa 30 giây.
- Web: nút micro trong ô Tìm kiếm; tự dừng khi ngừng nói hoặc sau 15 giây; chữ nghe được hiện trong ô để sửa, không tự mở trang.
- Trợ lý trên web (chủ sở hữu yêu cầu 02/01/2027): nút micro cạnh ô gõ; nghe xong thì hỏi luôn, câu nghe được hiện như câu đã gõ; mã chưa chắc thì hiện nút để chọn.
- Bộ nghe là tiến trình riêng, bật khi có người nói, tự tắt sau 10 phút để trả bộ nhớ card. Card bận, thiếu mô hình thì báo chưa nghe được.

## Số đo (02/01/2027)
Giọng đọc của Windows, 30 mã VN30, mỗi mã đọc rời chữ và đọc trong câu "định giá …", so với 70 mã:
- Trả lời thẳng đúng 20 câu, hỏi lại có mã đúng trong 3 mã đầu 33 câu, hỏi lại mà thiếu mã đúng 7 câu, trả lời nhầm mã 0 câu.
- Mã sai hơn mã kế nhiều nhất 5,6 điểm, kể cả khi mã được đọc không có trong danh sách. Đó là căn cứ của mức 6.
- Chưa đo bằng giọng thật. Đo lại với giọng của chủ sở hữu rồi mới chỉnh mức.

## Danh mục tìm kiếm khi trang cũ
Trang mở từ trước lần dựng lại ứng dụng trỏ đến tệp đã bị thay, nên ô Tìm kiếm báo "Chưa tải được danh mục tìm kiếm". Nay trang đó lấy danh mục ở địa chỉ cố định
`/api/search-index`.
