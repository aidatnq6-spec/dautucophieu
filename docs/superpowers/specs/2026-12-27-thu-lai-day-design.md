# Thử lại đáy khối lượng thấp (27/12/2026)

Bước 1 của Bài 08, chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bài học: tích lũy Wyckoff, pha A tạo đáy với khối lượng lớn, pha C thử lại đáy với khối lượng thấp hơn hẳn, pha D vượt đỉnh hồi.

## Luật (`domain/retest.py`)
- Đỉnh, đáy như trên biểu đồ (giá đóng cửa đảo chiều 10%). Đáy đầu thấp hơn giá cao nhất 120 phiên trước từ 20%; đáy vừa thử là đáy kế tiếp, lệch đáy đầu không quá 7%; đỉnh hồi là đỉnh ở giữa.
- Khối lượng thấp: trung bình quanh đáy vừa thử (5 phiên trước, 5 phiên từ ngày đáy) dưới 0,7 lần quanh đáy đầu. Thiếu khối lượng một phiên thì không xét và nêu tên mã.
- Từ khi biết đáy vừa thử, trong 120 phiên: đóng cửa trên đỉnh hồi là vượt, đóng cửa dưới đáy vừa thử là thủng. Mã đã ngã ngũ được giữ trên danh sách 20 phiên.

## Trang Xu hướng
- `GET /internal/trend/retests`, mọi mã theo dõi. Giá từ kho dài hạn; khối lượng từ nến biểu đồ đã lưu, chỉ tải lại từ VNDirect khi nến đã lưu chưa phủ hai đáy, và chỉ cho mã có đúng hình giá.
- Mã có hình giá nhưng khối lượng không thấp chỉ đếm số.

## Đã đo (cố định, 27/12/2026, VN100 từ 2016, đã trừ VN-Index)
| | Khối lượng thấp | Không thấp |
|---|---|---|
| Số lần: vượt / thủng / hết 120 phiên / đang chờ | 125 / 92 / 4 / 2 | 254 / 111 / 15 / 5 |
| Vượt đỉnh hồi, 20 phiên sau, so với ngày thường | +5,0 đến +6,4 điểm % (88 lần, rõ 5/5 cách cắt đợt) | +2,3 đến +2,5 (202 lần, rõ 5/5) |
| 60 phiên sau | +10,5 đến +15,3 (rõ 2/5) | −1,4 đến +2,3 (không rõ) |

- Nhóm khối lượng thấp: trung bình 4,6%, bỏ 5 lần cao nhất còn 2,4%, mức đứng giữa 1,6% (ngày thường −0,5%). Trước 7/2021 chỉ hơn 0,7 điểm %, từ đó 8,4.
- Đổi ngưỡng khối lượng 0,6 đến 0,85 và độ lệch đáy 5 đến 10%: nhóm khối lượng thấp vẫn hơn 3,4 đến 8,5 điểm % sau 20 phiên. So thẳng hai nhóm: khối lượng thấp hơn 2,4 đến 4,0 điểm % sau 20 phiên nhưng không rõ (0/5); sau 60 phiên rõ 2/5. Đã thử hơn 40 cách đo cho cả bài.
- Không gửi tin nhắn, không phải tín hiệu mua bán.
