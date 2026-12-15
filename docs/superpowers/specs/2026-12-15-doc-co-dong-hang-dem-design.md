# Đọc cổ đông và giao dịch nội bộ hằng đêm

Ngày: 15/12/2026. Chủ sở hữu chọn sau ba dấu hiệu của CGBA buổi 2 (Sở hữu cô đặc quá cao, Lãnh đạo nắm ít cổ phiếu, Bán ra quanh đợt
ESOP): các dấu hiệu chỉ có khi đã lưu danh sách cổ đông (`data/company`) và tin giao dịch nội bộ (`data/insider`), mà hai tệp này chỉ
được đọc khi mở trang mã (19 và 17 trong 56 mã ngày 15/12/2026).

## Bước mới của lượt 20:00

`holders-sync --data-dir data` (qua `jobs.step --timeout 600`), ngay sau `esop-news-sync`: với mọi mã đang theo dõi, gọi đúng hai hàm
trang mã dùng (`company_people`, `insider_deals`), nên giữ quy tắc làm mới của chúng: danh sách cổ đông đọc lại sau 30 ngày, tin giao
dịch nội bộ sau một ngày; nguồn lỗi thì giữ bản đã lưu. Nghỉ 0,5 giây giữa hai mã.

In ra số đếm (đọc mới, còn hạn, lỗi cho từng loại), không in mã; exit 1 khi có nguồn lỗi.
