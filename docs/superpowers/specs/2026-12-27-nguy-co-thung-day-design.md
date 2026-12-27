# Nguy cơ thủng đáy (27/12/2026)

Bước 2 của Bài 07, chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bài học: MACD âm thì cấm mua, vì giá còn làm đáy mới.

- Đã đo: sau khi vượt kênh điều chỉnh, MACD âm có 53% lần thủng đáy 60 phiên trong 60 phiên sau, MACD dương 24%. Nhưng ngày thường ở cùng khoảng cách với đáy cũng có 44%, nên phần lớn là do giá còn gần đáy.
- Vì vậy ứng dụng nêu khoảng cách thay cho lệnh cấm: `domain/price_room.py` `recent_low`, giá đóng cửa thấp nhất 60 phiên (tính cả phiên cuối). Chưa đủ 60 phiên thì không hiện.
- Khối Dư địa giá của Kiểm tra trước khi mua nêu số lần giá cách đáy như vậy đã thủng đáy trong 60 phiên sau, và số lần xuống dưới đáy trên 10%.
- Bảng cố định, đo trên VN100 từ 2016, cứ 20 phiên một lần, 8.979 lần, tính cả mức chung 39%:

| Cách đáy | Lần | Thủng đáy | Dưới đáy trên 10% | Trước / từ 7/2021 |
|---|---|---|---|---|
| dưới 3% | 1.343 | 81% | 37% | 77% / 83% |
| 3 đến 6% | 1.069 | 63% | 29% | 59% / 65% |
| 6 đến 10% | 1.267 | 50% | 22% | 47% / 52% |
| 10 đến 15% | 1.280 | 38% | 17% | 34% / 40% |
| 15 đến 20% | 1.044 | 25% | 12% | 18% / 30% |
| 20 đến 30% | 1.279 | 17% | 8% | 11% / 20% |
| từ 30% | 1.697 | 8% | 4% | 4% / 12% |

Dời ngày lấy mẫu 7 và 13 phiên, tỷ lệ thủng đáy lệch không quá 3 điểm. Gần đáy thì dễ thủng hơn nhưng lỗ tới đáy cũng ngắn hơn; đây không phải lời khuyên nên chờ.
