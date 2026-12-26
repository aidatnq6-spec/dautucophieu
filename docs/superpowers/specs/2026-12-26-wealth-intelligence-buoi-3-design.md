# Bốn việc từ bài Tài chính cá nhân WI buổi 3 (chủ sở hữu duyệt 26/12/2026)

Kaizen từ tài liệu "Danh mục và chu kỳ kinh tế: Wealth Intelligence buổi 3". Dữ liệu cá nhân chỉ tính trên máy, không gửi AI, không nằm trong MCP công khai.
Thiếu số thì ghi thiếu kèm lý do; không ước lượng. Mọi kết quả là so sánh, không phải dự báo hay khuyến nghị.

## Các cách đã cân nhắc
- Chọn (chủ sở hữu, 26/12/2026): bốn khối thêm vào trang đang có, đọc các sổ đã có. Không chọn: sổ ba tài khoản ngân hàng nhập tay (phải ghi lại số đã có ở Thu chi và sổ giao dịch).
- Không chép từ bài: bảng tích lũy 40 năm (60 triệu/tháng, trích 20%, 10%/năm cho khoảng 64 tỷ, không phải 8,7 tỷ); công thức "phi rủi ro + lạm phát + phần bù" (lợi suất trái
  phiếu 10 năm là lợi suất danh nghĩa, thường đã gồm lạm phát kỳ vọng). Bài xếp cổ phiếu phòng thủ vào suy thoái, Đồng hồ đầu tư (bài MAI) xếp vào đình lạm: giữ bảng đang có, ghi chỗ khác.

## 1. Vòng lặp khép kín (Năm tài chính)
- Bạn đặt tỷ lệ trích x% thu nhập. Tháng được tính như Gia tốc đầu tư: đã xong, có Thu chi, từ tháng đầu của sổ giao dịch. Mỗi tháng: phải trích, đã đưa vào, dư hoặc thiếu.
- Mỗi lần rút khỏi tài khoản chứng khoán chọn một mục đích: chuyển sang tài sản khác; mua ở Kế hoạch tích sản; chi tiêu; trả nợ. Chi tiêu và trả nợ là tiền rời vòng đầu tư.
- Đã đưa vào = tiền nộp + mua ở Kế hoạch tích sản − tiền rút, riêng tiền chuyển sang tài sản khác không trừ vì vẫn là đầu tư (mua ở Kế hoạch tích sản thì phải trừ, vì lần mua đã được cộng).
- Khoản rút chưa chọn mục đích: tạm trừ và nêu ra; tháng nào kết luận phụ thuộc vào khoản đó thì ghi chưa kết luận.
- Lưu ở `settings/closed_loop`. Khoản rút đã hủy trong sổ thì mục đích của nó bỏ đi ở lần lưu sau.

## 2. Từng mã so với gửi tiết kiệm (dưới Hiệu quả danh mục)
- Mỗi mã đang nắm, trong đợt nắm hiện tại: tiền mua (cả phí), tiền bán (sau phí, thuế), cổ tức tiền mặt sau thuế (kể cả chờ về) và giá trị hôm nay, so với gửi đúng số tiền đó, đúng ngày
  đó ở lãi tiền gửi 12 tháng, và ở lãi đó cộng x% bù rủi ro bạn đặt (chưa đặt thì chỉ so với tiền gửi).
- Dưới 12 tháng kể từ lần mua đầu: hiện số, chưa kết luận. Mã có từ số dư đầu kỳ: không biết ngày mua nên tính từ ngày mở sổ và không kết luận. Thiếu giá hoặc có sự kiện sổ chưa hỗ trợ: không tính.
- Lãi tiền gửi hiện tại dùng cho cả kỳ, ghi rõ. Chưa trừ phí, thuế khi bán. Lưu x% ở `settings/return_hurdle`.

## 3. Cổ phiếu của bạn theo pha kinh tế (cạnh Phân bổ mục tiêu theo chu kỳ)
- Mỗi pha của Đồng hồ đầu tư: tỷ trọng cổ phiếu đang nắm thuộc ngành bài nêu, mã nào, và các ngành đó hơn thị trường mấy năm trên mấy năm của pha. Một ngành có thể thuộc nhiều pha nên không cộng thành 100%.
- Pha hiện tại lấy của Đồng hồ (kể cả "đang nghiêng"). Kèm tỷ trọng beta dưới 1 và trên 1 (beta VNDirect). Mã thiếu giá, ngành hoặc beta thì nêu tên. Không gợi ý mua bán.

## 4. Nếu trích thêm thì sao (dưới Đường tăng trưởng tài sản)
- Thu nhập: trung bình ba tháng đã xong của Thu chi hằng tháng, chưa có thì Sức khỏe tài chính. Các mức 20, 30, 40, 50%, mỗi mức giữ nguyên và tăng 1 điểm mỗi năm (tối đa 100%), trên
  vốn hiện có, cùng công thức với Đường tăng trưởng. Thu nhập giữ nguyên suốt kỳ.
- Thời gian vốn gấp đôi khi không góp thêm: tính đúng theo ghép lãi hằng tháng. Không lưu.

## Thứ tự
1 → 2 → 3 → 4, mỗi phần một nhánh nối tiếp, TDD, verify ở nhánh cuối rồi merge.

## Đã làm (26/12/2026)
- Phần 1: `domain/closed_loop.py`, `/internal/closed-loop` (`settings/closed_loop`), `closed-loop.tsx`.
- Phần 2: `domain/return_hurdle.py`, `/internal/return-hurdle` (`settings/return_hurdle`), `return-hurdle.tsx`.
- Phần 3: `domain/phase_stocks.py`, `/internal/phase-stocks`, `phase-stocks.tsx`.
- Phần 4: `savings-scenarios.tsx` (chỉ tính trên trang).
