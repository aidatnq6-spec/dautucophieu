# Mốc biên độ sau khi vượt đỉnh cũ (27/12/2026)

Bước 3 của Bài 05, chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bổ sung cho [Phá đỉnh, thủng đáy](2026-12-27-pha-dinh-thung-day-design.md).

## Luật (`market/old_levels.py`)
- Chỉ cho dòng "Đóng cửa vượt đỉnh cũ". Biên độ = đỉnh cũ − giá đóng cửa thấp nhất từ đỉnh đó đến trước phiên vượt.
- Hai mốc: đỉnh cũ + 0,5 lần và + 1 lần biên độ. `reached`: phiên đầu tiên kể từ phiên vượt có giá đóng cửa từ mốc đó trở lên.
- Giá đóng cửa đã về dưới đáy của biên độ trong thời gian đó (`base_lost`) thì ghi rõ. Mốc là chỗ để xem lại, không phải dự báo giá.

## Kết quả đã đo (cố định, 27/12/2026)
VN100 hiện nay từ 2016, 1.811 lần vượt đỉnh cũ, theo dõi tối đa 250 phiên và dừng khi đóng cửa dưới đáy của biên độ. "Phiên bất kỳ": cùng mã, cùng quãng tăng và quãng giảm theo %, 21.703 lần.

| | Vượt đỉnh cũ | Phiên bất kỳ | Số phiên tới mốc (mức đứng giữa) |
|---|---|---|---|
| 0,5 lần | 77% | 69% | 10 |
| 1 lần | 61% | 53% | 29 |

Chênh lệch chưa được kiểm định ý nghĩa thống kê. Các lần phá đỉnh cuối kho có ít hơn 250 phiên để theo dõi.
