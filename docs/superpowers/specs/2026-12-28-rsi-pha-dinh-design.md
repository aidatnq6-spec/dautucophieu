# RSI lúc phá đỉnh (chủ sở hữu duyệt 28/12/2026)

Kaizen từ DHE Phân tích kỹ thuật cao cấp, Bài 04 (chuyên đề RSI). Không làm: công cụ khung 4H, 1H (chỉ có khoảng một năm nến giờ), đếm sóng, cảnh báo "bẫy tăng giá" theo RSI (số đo ngược với bài), mốc hỗ trợ RSI riêng
từng mã (các đáy RSI hầu như không lặp lại ở một mức), khối "VN-Index giảm từ 20%" (8 đợt, kết quả quá rộng).

## Bước 1: RSI trong bảng Phá đỉnh, thủng đáy
- Mỗi dòng ghi RSI(14) ngày ở giá đóng cửa của chính phiên đi qua mức cũ, tính từ kho giá dài hạn, làm tròn số nguyên; chưa đủ phiên thì ghi "chưa có". Nhãn "RSI từ 70" chỉ cho lần đóng cửa vượt đỉnh cũ.
- Dưới nhóm Đóng cửa vượt đỉnh cũ ghi số lần có RSI từ 70 và số đo cố định dưới đây. Không phải tín hiệu mua bán.
- Đã đo (VN100 hiện nay từ 2016, đã trừ VN-Index, so với ngày thường, điểm %, dời mốc cắt đợt 5 cách; một phiên vượt nhiều đỉnh tính một lần):

| | Số lần | 20 phiên | Rõ | 60 phiên | Rõ | Từ 7/2021: 20 và 60 phiên |
|---|---|---|---|---|---|---|
| RSI từ 70 | 829 | +1,7 đến +2,2 | 5/5 | +2,7 đến +3,3 | 2/5 | +1,2 và −0,1, không rõ |
| RSI dưới 70 | 874 | +0,5 đến +1,1 | 1/5 | −0,6 đến +0,5 | 0/5 | −0,3 và −1,8, không rõ |
| Từ 70, chờ RSI dưới 60 (trong 40 phiên) | 728 | +0,1 đến +0,4 | 0/5 | +0,2 đến +0,7 | 0/5 | +0,1 và 0,0, không rõ |

- So thẳng: từ 70 với dưới 70 là +0,8 đến +1,6 (0/5) sau 20 phiên, +2,2 đến +3,9 (1/5) sau 60 phiên. Chờ nguội với mua ngay là −1,8 đến −2,5 (5/5) và −2,2 đến −3,1 (3/5). Trong 827 lần, 805 lần RSI nguội trong 40 phiên, 443 lần
  (55%) giá khi đó thấp hơn giá lúc vượt đỉnh.

`market/old_levels.py`, `components/old-levels.tsx`.

## Bước 2: tám quy tắc "Cao cấp, Bài 04" trong Kiểm chứng quy tắc kỹ thuật

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Kết luận |
|---|---|---|---|---|---|
| RSI ngày 40 đến 60: vùng tranh chấp | kém | 5.209 | −0,4 rõ | −0,9 rõ | Có |
| RSI tuần 40 đến 60: vùng tranh chấp | kém | 5.077 | −0,6 rõ | −1,5 rõ | Có |
| RSI ngày xuống dưới 40, bất kể xu hướng | kém | 6.540 | −0,9 rõ | −0,8 | Có |
| MACD tuần cắt xuống khi RSI tuần 40 đến 60 (bài: nhiễu) | hơn | 1.030 | −1,1 rõ | −1,5 | Ngược lại |
| Vượt đỉnh cũ lúc RSI ngày từ 70 | kém | 829 | +1,8 rõ | +3,3 rõ | Ngược lại |
| Vượt đỉnh cũ lúc RSI ngày dưới 70 | hơn | 874 | +0,8 | −0,6 | Không thấy |
| … từ 70, chờ RSI dưới 60 trong 40 phiên | hơn | 728 | +0,3 | +0,2 | Không thấy |
| Xu hướng giảm, vượt đỉnh cũ mà RSI chưa vượt đỉnh của nó | kém | 84 | +4,4 rõ | +1,0 | Ngược lại, ít lần |

- Chênh lệch là điểm % so với ngày thường, đã trừ VN-Index. Không quy tắc cũ nào đổi kết luận. Chỉ dùng giá đóng cửa nên không cần nến. Hai quy tắc đầu là trạng thái, sáu quy tắc sau là sự kiện.
- Bài coi MACD tuần cắt xuống trong vùng 40 đến 60 là nhiễu, chưa phải lúc bán; ghi "tốt hơn thường" theo nghĩa đó và nói rõ ở Cách tính.
- Không quy tắc nào tính vào mức 5 quy tắc xấu riêng (như mọi quy tắc của khóa cao cấp).

`domain/lesson_rsi_filter.py`.
