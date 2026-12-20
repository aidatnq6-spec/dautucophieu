# Trả nợ sớm hay đầu tư, Tiền mới trả nợ trước, Trục thời gian các mục tiêu lớn (20/12/2026)

Từ bài "Vợ chồng trẻ trước ngã ba tài chính: trả nợ, sinh con hay đầu tư?" (VWA). Chủ sở hữu duyệt 20/12/2026 cả ba bước, ngưỡng trả nợ 15%/năm. Dữ liệu cá nhân, không gửi AI, không dự báo, không khuyến nghị. Không đưa tỷ trọng mẫu của bài vào phần mềm (bốn tỷ lệ của bài cộng lại 101%).

## 1. Trả nợ sớm hay đầu tư (Vay & bất động sản, tab Khoản vay)

- Dùng khoản vay đang xem, hoặc chọn một khoản trong sổ khoản vay. Nhập tiền dư mỗi tháng, phí trả trước và số tháng áp dụng phí, lợi suất đầu tư giả định. Tính trên trình duyệt, không lưu.
- Ba cách: trả nợ hết, chia đôi, chỉ đầu tư. Cả ba bỏ ra cùng số tiền mỗi tháng (khoản trả theo lịch cộng tiền dư) đến hết hạn vay. Phần lãi giảm được nhờ trả sớm cũng là tiền dư; hết nợ thì toàn bộ chuyển sang đầu tư. Trả bớt gốc làm ngắn thời gian vay, khoản trả theo lịch giữ nguyên.
- Mỗi cách: tháng hết nợ, tổng lãi vay, phí, tiền đầu tư có được khi hết hạn vay. Không nhập lợi suất thì không có số cuối.
- Lợi suất hòa vốn: mức mà chỉ đầu tư bằng trả nợ hết. Không phí và một mức lãi thì bằng đúng lãi vay. Đặt cạnh lãi tiết kiệm 12 tháng và VN-Index bình quân năm (`GET /internal/property-book/marks`, số công khai).

## 2. Tiền mới tháng này đi đâu: trả nợ trước

- Đổi thứ tự của spec 2026-11-09-tien-moi-hanh-vi: quỹ dự phòng còn thiếu, **khoản vay có lãi hiện tại từ ngưỡng trở lên, lãi cao trước**, rồi các lớp như cũ.
- Ngưỡng `debt_first` nằm trong sổ bất động sản và khoản vay, mặc định 15%/năm, sửa được.
- Tiền trả nợ rời khỏi Tháp nên không tính vào cơ sở mục tiêu của các lớp.
- Quỹ dự phòng luôn đứng trước: chưa có Sổ tài sản thì không xếp phần trả nợ và nói rõ. Khoản dưới ngưỡng, khoản thiếu dư nợ hoặc lãi được nêu tên.

## 3. Trục thời gian các mục tiêu lớn (Hồ sơ & rủi ro, Dòng tiền & mục tiêu)

- Danh sách riêng ở `settings/goal_timeline` (tên, ngày, số tiền, đã dành riêng), có nút lấy mục tiêu từ hồ sơ. Không ghi vào hồ sơ: mục tiêu ở đó không có tên, và đổi một mục tiêu phải xác nhận lại hồ sơ, ảnh hưởng vốn có thể đầu tư.
- Tiền dư mỗi tháng: nhập tay, để trống thì dùng bình quân thu trừ chi 3 tháng gần nhất đã xong. Thu chi có thể đã gồm khoản trả nợ, nên chỉ trừ thêm lịch trả của sổ khoản vay khi chủ sở hữu đánh dấu.
- Mỗi mục tiêu: để dành được bao nhiêu tới lúc đó, đủ hay thiếu; thiếu chỉ vì mục tiêu trước thì nói rõ. Sau một lần thiếu, coi phần thiếu đến từ nguồn khác và đếm lại từ 0.
- Số tiền dư cần mỗi tháng để đủ mọi mục tiêu đúng hạn. Chưa tính lãi trên tiền để dành và chưa tính giá tăng.

## 4. Nhắc mục tiêu lớn bị thiếu tiền (Việc cần xem)

Chủ sở hữu yêu cầu 20/12/2026.

- Một dòng duy nhất, mức thấp, khi **kế hoạch đã lưu** có mục tiêu thiếu từ 1 đồng vào ngày cần: tên mục tiêu thiếu đầu tiên, tháng, số thiếu, bao nhiêu mục tiêu sau đó cũng thiếu, tiền dư cần mỗi tháng cạnh số đang tính. Bấm vào mở tab Dòng tiền & mục tiêu.
- Dòng tự mất khi kế hoạch đủ tiền hoặc mục tiêu đã qua ngày. Không có tiền dư nhập tay lẫn Thu chi hằng tháng thì không có dòng nào, vì không đoán số.
- Khoản vay thiếu số không trừ được thì nêu tên.
- Chỉ hiện trên trang, không vào bản tin tuần Telegram.
- Phép tính có ở trình duyệt (`goal-timeline-calc.ts`) và ở máy chủ (`domain/goal_timeline.py`, `property_book.payments_by_month`). Hai bên cùng kiểm theo `goal-timeline-cases.json`.
