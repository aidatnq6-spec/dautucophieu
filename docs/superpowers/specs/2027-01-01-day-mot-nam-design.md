# VN-Index ở đáy 1 năm: các lần trước ra sao (01/01/2027, chủ sở hữu duyệt 01/01/2027)

Bước 3/3 của kaizen từ bài "Chứng khoán về đáy 1 năm" (25/12/2026). Trong khảo sát của bài, một nửa người xem chọn mua khi chỉ số về đáy. Khối này cho thấy các lần trước đã ra sao. Chỉ mô tả, không khuyến nghị.

## Định nghĩa
- **Đáy 1 năm:** giá đóng cửa VN-Index thấp nhất trong 250 phiên, tính cả phiên đó.
- **Một lần:** phiên đáy 1 năm đầu tiên sau ít nhất 60 phiên không có. Chỉ dùng giá đến phiên đó, nên đúng với điều người xem biết vào lúc ấy.
- **Bình thường:** mốc cứ 20 phiên. **Đang giảm nhưng chưa thủng đáy:** thấp hơn đỉnh 250 phiên từ 12% đến 25% và không phải đáy 1 năm, mốc cứ 5 phiên.

## Đã đo (VN-Index từ 28/07/2000 đến 31/12/2026)
12 lần trước lần này (24/12/2026, 1.571,11 điểm). Mỗi ô: số lần tăng / số lần đủ phiên, mức giữa.

| Sau | Đáy 1 năm | Bình thường | Đang giảm, chưa thủng đáy |
|---|---|---|---|
| 20 phiên | 6/12, +1,5% | 173/309, +0,7% | 180/342, +0,3% |
| 60 phiên | 7/12, +2,1% | 172/307, +1,3% | 188/339, +1,5% |
| 120 phiên | 6/12, +3,6% | 174/304, +3,0% | 204/339, +2,4% |
| 250 phiên | 8/12, +8,6% | 196/297, +9,6% | 200/336, +4,7% |

- 8/12 lần, chỉ số còn giảm thêm hơn 10% trong 250 phiên sau đó; nặng nhất là lần 14/01/2008 (−65,9%).
- Từ 2013 có 5 lần: sau 60 phiên tăng 4/5, mức giữa +8,0%. Đẹp hơn nhưng quá ít lần để kết luận; hai trong 5 lần vẫn giảm thêm hơn 26%.
- Kết luận ghi trên giao diện: đáy 1 năm **không** cho biết chỉ số sắp hồi hay còn giảm.

## Hành vi (trang Thống kê lịch sử, ngay sau "Rẻ như 2022, nhưng khác gì?")
Khối **VN-Index ở đáy 1 năm: các lần trước ra sao**:
1. Câu đầu về hiện tại: phiên gần nhất cách đáy 1 năm bao nhiêu phần trăm, đáy đó vào ngày nào. Nếu một lần mới bắt đầu trong 60 phiên gần đây thì nói rõ.
2. Câu kết luận ở trên, kèm số lần.
3. Bảng so ba nhóm như bảng trên, tính lại từ kho mỗi lần xem.
4. Bảng từng lần: ngày, điểm, thấp hơn đỉnh 1 năm bao nhiêu, giảm thêm sâu nhất trong 250 phiên sau và sau bao nhiêu phiên, mức đổi sau 60 và 250 phiên. Lần chưa đủ phiên ghi "chưa đủ".
5. Chú thích: trước 2013 thị trường còn nhỏ và ít mã; các mốc của hai nhóm so sánh gối lên nhau nên không phải các lần độc lập.

`domain/index_year_low.py` (thuần), đường dẫn `/internal/history-stats/year-low`, `year-low.tsx`. Dùng VN-Index đã có trong kho, không tải thêm.

## Các cách đã cân nhắc
- **A. Khối riêng, so với hai nhóm (đề xuất).** Nhóm "đang giảm, chưa thủng đáy" tách được tác dụng của việc thủng đáy khỏi việc thị trường đang giảm.
- B. Thêm một dòng vào "Rẻ như 2022": gọn hơn nhưng khối đó tính theo lần giảm từ 20%, khác định nghĩa.
- C. Thêm vào Kiểm chứng quy tắc: nơi đó đo trên từng mã, không đo chỉ số.

## Không làm
Không nhắc mua, không Telegram, không dự báo đáy, không đưa kết quả khảo sát của bài vào.

## Tôi tự quyết, chủ sở hữu có thể đổi
250 phiên là 1 năm; các lần cách nhau ít nhất 60 phiên; dùng dữ liệu từ năm 2000 và nêu riêng số từ 2013.
