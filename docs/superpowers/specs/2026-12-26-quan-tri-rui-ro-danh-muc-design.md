# Quản trị rủi ro và tái cơ cấu danh mục (My Portfolio buổi 6)

Chủ sở hữu chọn cả bốn phần theo thứ tự, 26/12/2026, với ngưỡng giảm 15%, đi ngang là biên độ 10% trong 60 phiên. Dữ liệu cá nhân chỉ ở trên máy và kho cá nhân, không gửi AI. Không khuyến nghị, không đặt lệnh.

## 1. Sổ rủi ro TARA (trang Vĩ mô, `domain/risk_book.py`, `settings/risk_book`)
- Tối đa 30 rủi ro, chung hoặc riêng một mã; bạn chấm khả năng (cao, thấp) và ảnh hưởng (lớn, nhỏ), ra bốn ô: tránh, chuyển giao, giảm bớt, chấp nhận. Kèm việc sẽ làm, đèn tín hiệu theo dõi, ngày xem lại. Mỗi lần đổi ô được giữ kèm ngày.
- "Nên chấm lại" khi đèn ở mức khác với lúc chấm, hoặc đến ngày xem lại. Đèn thiếu số hoặc số cũ thì không nhắc. Ứng dụng không tự chấm. Telegram (`risk_remind_run`) nhắc mỗi lý do một lần.

## 2. Thử tái cơ cấu nhiều mã (Danh mục → Cấu trúc danh mục, `domain/restructure.py`)
- Tỷ trọng tính trên cả tài khoản (cổ phiếu và tiền mặt trong sổ), phần còn lại là tiền mặt. Ba cột: hiện nay, phương án của bạn, và chỉ đổi tiền mặt về cùng mức mà giữ tỷ lệ các mã.
- Beta, dao động (250 phiên), tương quan, số cặp đi sát, mức giảm sâu nhất và lời lỗ trên tối đa 750 phiên mọi mã đều có giá, thuế bán (quy tắc thị trường) và phí của bạn. Không lưu.
- Lý do có cột thứ ba: danh mục 1A của bài đi từ beta 1,37, dao động 30,51%, lời vượt lãi suất nền 11,8% xuống 0,95, 21,12%, 3,1%. Chỉ rút 28% tiền mặt đã cho 0,99, 21,97%, 8,5%; Sharpe giữ 0,39 thay vì còn 0,15.

## 3. Ngưỡng giảm của cả danh mục (trang Danh mục, `domain/fall_watch.py`, `settings/fall_limit`)
- Mức giảm từ đỉnh của đường hiệu suất (bỏ tiền nộp và rút). Phần do thị trường = beta cả tài khoản hôm nay × thay đổi của VN-Index từ đỉnh đó; thiếu beta thì không tách.
- Kèm mỗi lần VN-Index giảm đúng ngưỡng từ đỉnh 250 phiên và kết quả sau 120 phiên. Telegram nhắc một lần cho mỗi đỉnh và ngưỡng, là nhắc xem lại, không bảo bán.

## 4. Ngồi yên khi thị trường đi ngang (trang Quy trình danh mục)
- Đoạn dài nhất tới phiên cuối có giá đóng cửa cao nhất không quá 10% so với thấp nhất; từ 60 phiên là đi ngang. Phần đã xoay = trung bình mua và bán chia giá trị bình quân, so với mức 5–10% của bài, kèm phí và thuế.

## Đo thử 26/12/2026
- Lời sau 18 tháng: VN-Index từ 2012 có lời ở 76% số lần, danh mục 6 mã VN100 hiện nay 82%; không đạt 95% như bài nói.
- Trailing stop 15% trên từng mã VN100: chạm ở 91% số lần mua trong một năm, lời bình quân 9% so với 26% nếu giữ; nhóm 10% xấu nhất lỗ 16% so với 28%.

## Không làm
Đặt lệnh tự động; ghi "95% có lời sau 18 tháng"; tự chuyển sang mã beta thấp.
