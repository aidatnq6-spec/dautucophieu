# Thuyết minh gián tiếp trên trang mã — thiết kế

Ngày: 29/11/2026. Đây là bước 3 của kaizen từ bài "Thuyết minh gián tiếp là gì" và bài "Các khoản nợ tiềm tàng và các khoản cam kết" (khóa Đọc BCTC, phần III). Chủ sở hữu chọn thứ tự này ngày 29/11/2026.

## Vì sao

Bài học nêu ba nhóm thuyết minh gián tiếp: nợ tiềm tàng, cam kết, giao dịch với bên liên quan. Không nhóm nào gắn với một dòng số trên báo cáo, và VNDirect không có số cho các nhóm này. Tuy vậy, lượt 20:00 đã đọc BCTC của các mã theo dõi vào kho Văn bản công bố (`data/filings/<MÃ>/`, từng trang chữ, có OCR). Khối mới tìm sẵn các mục đó để chủ sở hữu đọc ngay trên trang mã, không phải lật cả báo cáo.

## Điều đã kiểm trên kho (29/11/2026, 33 BCTC: 29 quý hoặc bán niên, 4 năm)

- **Tìm cụm từ trong toàn văn sẽ báo nhầm.** Cụm "nợ tiềm tàng" và "thuê hoạt động" có trong phần **chính sách kế toán** của hầu hết báo cáo. Vì vậy chỉ nhận **tiêu đề mục**.
- **Dạng tiêu đề thật:**
  - một số nguyên, rồi dấu chấm hoặc phẩy (có khi có khoảng trắng trước dấu), rồi chữ in hoa;
  - ví dụ: "33. NGHIỆP VỤ VỚI CÁC BÊN LIÊN QUAN", "31 . CÁC KHOẢN MỤC NGOÀI BẢNG CÂN ĐỐI KẾ TOÁN VÀ CAM KẾT HOẠT ĐỘNG", "36. CÁC CAM KẾT VÀ CÁC TÀI SẢN TIỀM TÀNG";
  - OCR làm sai dấu: "CAM KÉT", "BỀN LIÊN QUAN", "CÂN ĐÔI". So chữ sau khi bỏ dấu thì vẫn khớp.
- **Ba loại dòng không phải tiêu đề:**
  - mục chính sách kế toán "2.37 . Các bên liên quan": số có phần thập phân, chữ thường;
  - dòng trong bảng "5 Các cam kết khác 32.319.442": chữ thường, có số tiền;
  - dòng "(tiếp theo)": là phần nối của mục trước sang trang sau.
- **Số bản có mục:** "Bên liên quan" có ở 28/33 bản. "Cam kết / nợ tiềm tàng / ngoại bảng" chỉ có ở 5/33 bản, vì báo cáo quý thường lược mục này.

## Thiết kế

- **Module mới `market/indirect_notes.py`**, hàm thuần, không gọi mạng, không dùng AI.
- **Tiêu đề mục:** một dòng đúng mẫu `số nguyên 1–99` + `.` hoặc `,` (không bắt buộc) + chữ, thỏa đủ ba điều kiện:
  - ít nhất 70% chữ cái là chữ in hoa;
  - có ít nhất 8 chữ cái;
  - không có số tiền dạng `1.234` trở lên.
- **Chủ đề của tiêu đề**, so trên chữ đã bỏ dấu:
  - `commitments` khi có "cam ket", "no tiem tang", "tai san tiem tang", "ngoai bang" hoặc "ngoai bao cao tinh hinh tai chinh";
  - `related` khi có "ben lien quan".
- **Một mục** chạy từ tiêu đề của nó tới tiêu đề mục kế tiếp, bất kể chủ đề nào, có thể qua nhiều trang.
  - Tiêu đề "(tiếp theo)" cùng chủ đề với mục đang đọc thì nối vào mục đó.
  - Văn bản giữ nguyên như đã đọc, kể cả lỗi OCR, tối đa 12.000 ký tự. Bị cắt thì ghi rõ.
  - Ghi lại các trang mục đi qua.
- **Báo cáo nào:** ba BCTC mới nhất của mã trong kho. Với mỗi bản: tiêu đề, ngày, nguồn, các mục tìm được, và chủ đề nào "không thấy mục" trong bản đó.
- **API:** `GET /internal/indirect-notes/{MÃ}`, chỉ cho mã đang theo dõi, giống Sổ phải thu bên liên quan. Không đọc gì từ Firestore.
- **Web:** khối "Thuyết minh gián tiếp" trên trang mã, đặt sau Sổ phải thu bên liên quan.
  - Mỗi báo cáo một nhóm. Mỗi mục là một ô mở được (`<details>`): tiêu đề mục, các trang, rồi văn bản gốc.
  - Mục không có thì ghi "Không thấy mục … trong báo cáo này (báo cáo quý thường lược)".
  - Kho chưa có BCTC của mã thì ghi rõ là chưa có, và lượt 20:00 sẽ đọc.

## Không làm

- Không trích số, không tính toán. Số do chủ sở hữu nhập ở bước sau (sổ nhập tay "Cam kết và nợ tiềm tàng").
- Không gửi văn bản cho AI.
- Không đổi cách lượt 20:00 tải văn bản.

## Các cách đã cân nhắc

- **Tìm cụm từ trong toàn văn.** Bỏ, vì phần chính sách kế toán gây báo nhầm.
- **Tìm theo tiêu đề mục.** Chọn cách này.
- **Hỏi AI tìm mục.** Bỏ, vì không cần: tiêu đề đủ rõ, và quy tắc của dự án là hạn chế dùng AI.
