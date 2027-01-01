# Mức rơi của cả sàn (01/01/2027, chủ sở hữu duyệt 01/01/2027)

Bước 1/2 của kaizen từ bài "Call margin tổ chức và cú bán tháo lịch sử". VN-Index thấp hơn đỉnh 1 năm 18% trong khi một nửa số mã đã giảm từ 30%; phần này cho thấy khoảng cách đó, và so với các đáy trước. Chỉ mô tả.

## Định nghĩa
- **Mức rơi của một mã:** giá đóng cửa (đã điều chỉnh) so với giá đóng cửa cao nhất 250 phiên. Mã phải có từ 200 phiên trên HOSE trong 250 phiên đó.
- **Mã từ HNX:** chỉ tính giá từ ngày vào HOSE (28/12/2026), nên 299 mã này chưa được tính cho tới khi đủ 200 phiên. Nhờ vậy số hôm nay so được với các đáy cũ; trộn vào thì tỷ lệ từ 30% tụt từ 51% xuống 47%.
- **Giảm sát sàn:** giá đóng cửa giảm từ 6,5% so với phiên trước (biên độ HOSE là 7%, trừ làm tròn bước giá). Mã từ HNX được tính từ ngày vào HOSE. Phiên có dưới 150 mã thì không xét.

## Đã đo
| Phiên | VN-Index so với đỉnh | Mã đứng giữa | Giảm từ 30% | Từ 50% | Từ 70% |
|---|---|---|---|---|---|
| 03/01/2019 | −27,1% | −22,1% | 35% | 10% | 2% |
| 24/03/2020 | −35,7% | −34,3% | 58% | 18% | 1% |
| 15/11/2022 | −40,3% | −57,3% | 83% | 61% | 31% |
| 31/10/2023 | −17,4% | −23,3% | 30% | 2% | 1% |
| 09/04/2025 | −18,1% | −29,1% | 48% | 5% | 1% |
| 23/03/2026 | −16,4% | −23,7% | 33% | 4% | 0% |
| 31/12/2026 (407 mã) | −18,0% | −30,3% | 51% | 18% | 2% |

Phiên có từ 10% số mã giảm sát sàn: 45 phiên năm 2022, 6 năm 2025, 3 năm 2026. Từ 2013, sau 60 phiên VN-Index tăng 28/41 lần, mức giữa +4,3%; nhưng những phiên VN-Index giảm từ 3% cũng cho 28/38, +5,6%. Số mã giảm sàn vì vậy **không** cho biết thêm điều gì về nhịp hồi.

## Hành vi (Thị trường, trong khối Độ rộng thị trường, trước Phiên một chiều)
1. Câu đầu: VN-Index thấp hơn đỉnh 1 năm bao nhiêu, mã đứng giữa bao nhiêu, bao nhiêu phần trăm số mã giảm từ 30% và từ 50%.
2. Bảng hôm nay cạnh các đáy trước. Các đáy lấy tự động: điểm thấp nhất của mỗi đợt VN-Index giảm từ 15%, cùng quy tắc với bảng ở Dư nợ cho vay. Đợt chưa kết thúc ghi "thấp nhất đến nay".
3. Giảm sát sàn: số mã phiên gần nhất; phiên nhiều nhất trong 60 phiên; số phiên từ 10% của năm nay và từng năm trước (thu gọn).
4. Chú thích: thiếu mã đã hủy niêm yết, nên các năm cũ có thể còn tệ hơn; mỗi mã tính như nhau, kể cả mã ít giao dịch.

`domain/market_falls.py` (thuần), thêm khóa `falls` vào `/internal/market/breadth`.

## Các cách đã cân nhắc
- **A. Phần mới trong Độ rộng thị trường (đề xuất).** Cùng câu hỏi "cả sàn có giống VN-Index không", dùng chung lượt đọc kho.
- B. Khối riêng trên trang Thị trường: dễ thấy hơn, nhưng trang đã nhiều khối.
- C. Đưa vào bản tin Telegram 15:30: kho giá cả sàn tới 20:00 mới có phiên mới, nên số sẽ chậm một phiên.

## Không làm
Không Telegram, không nhắc mua, không nhãn "hoảng loạn" hay "đã quét sạch margin".

## Tôi tự quyết, chủ sở hữu có thể đổi
Các mốc 30%, 50%, 70%; 6,5% là sát sàn; 200 phiên tối thiểu.
