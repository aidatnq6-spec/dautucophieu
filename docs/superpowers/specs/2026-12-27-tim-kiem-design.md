# Tìm kiếm theo từ khóa

Chủ sở hữu duyệt ngày 27/12/2026 (cách A). Ví dụ của chủ sở hữu: không nhớ mục TARA nằm ở đâu, gõ TARA là tới.

## Các cách đã cân nhắc

- **A. Danh mục lấy tự động từ mã nguồn giao diện, thêm từ đồng nghĩa nhập tay (đã chọn).** Khối mới tự có trong tìm kiếm.
- B. Mở rộng danh sách nhập tay của Trợ lý: dễ sót khi thêm khối.
- C. Tìm cả trong dữ liệu đã nhập (ghi chú, nhật ký, luận điểm): lớn hơn nhiều, phải đọc dữ liệu cá nhân mỗi lần tìm. Chưa làm.

## Cách dùng

- Ô "Tìm mã, trang hoặc khối…" trên thanh ở đầu vùng nội dung, luôn hiện khi cuộn (chủ sở hữu chọn 02/01/2027, trước đó là một dòng trong menu); trên điện thoại là nút "Tìm" cạnh tên phần mềm. Hoặc `Ctrl+K` ở mọi trang. Gõ tới đâu hiện tới đó, tối đa 8 kết quả, không cần dấu. Mũi tên và Enter, hoặc bấm; Esc để đóng.
- Mỗi kết quả ghi tên khối, trang và tab chứa nó, và đoạn chú thích có từ khóa khi từ khóa không nằm trong tên.
- Chọn xong thì mở đúng trang, đúng tab, cuộn tới khối và làm sáng khối 2 giây. Khối đang ẩn vì chưa có số liệu thì nói rõ, không im lặng.
- Gõ mã đang theo dõi thì có trang của mã đó; gõ mã kèm từ khóa ("HPG tồn kho") thì tới khối đó của mã. Khối của trang mã mà không gõ mã thì mở ở mã
  xem gần nhất (chưa có thì mã đầu danh sách theo dõi), và kết quả ghi rõ là mã nào.

## Thứ tự kết quả

Trang của mã; tên khối trùng hoặc bắt đầu bằng từ khóa; tên khối chứa từ khóa; từ đồng nghĩa; tên trang, tên tab; chú thích.

## Danh mục

- Dựng từ mã nguồn (`src/lib/search-build.ts`): đi từ từng trang qua các khối, lấy tiêu đề (h2, h3), chú thích, tab. Kết quả ở `src/lib/search-index.json`,
  chỉ tải khi mở ô tìm. Chỉ có chữ của giao diện, không có số liệu hay dữ liệu cá nhân.
- Test dựng lại và so với tệp đã lưu: thêm, đổi, chuyển khối mà chưa dựng lại thì test đỏ. Dựng lại: `npm.cmd --prefix apps/web run search-index`.
- Tiêu đề chỉ biết lúc chạy (tên phương án, câu kết luận) không vào danh mục; test giữ danh sách các chỗ đó để không sót thêm.
- Từ đồng nghĩa ở `src/lib/search-words.ts`; test kiểm tra mỗi từ trỏ tới khối có thật.
- Trợ lý không hiểu câu hỏi thì tìm trong danh mục này ("TARA ở đâu").
- Chạy trên máy, không dùng AI, không gửi gì ra ngoài, không lưu từ đã tìm.
