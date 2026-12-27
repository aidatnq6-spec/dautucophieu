# Tỷ lệ lời/lỗ của lệnh (27/12/2026)

Bước 3 của Bài 06, chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Bài học: mỗi lệnh có điểm mua, điểm dừng lỗ, điểm chốt lời, và tỷ lệ lời/lỗ ít nhất 2:1.

## Luật
- Điểm mua là giá nhập; dừng lỗ là mức đang chọn ở Khối lượng theo mức chịu lỗ. Tỷ lệ = (mốc lời − giá) ÷ (giá − dừng lỗ). Mốc không cao hơn giá thì không tính.
- Hai mốc lời: **đỉnh cũ gần nhất phía trên** (Dư địa giá) và **mốc theo biên độ sóng trước** (`domain/price_room.py`, `wave_target`).
- Biên độ sóng trước = đỉnh mới nhất đã biết − đáy ngay trước nó; mốc = giá thấp nhất từ đỉnh đó tới nay + biên độ. Chỉ tính khi sóng tăng từ 20% và nhịp điều chỉnh chưa thủng đáy đầu sóng;
  ngoài ra ghi không có. Giá thấp nhất dùng giá đóng cửa trong kho dài hạn vì kho này không có râu nến.

## Kết quả đã đo (cố định, 27/12/2026)
VN100 hiện nay từ 2016, cứ 20 phiên lấy một phiên, mốc lời là đỉnh cũ gần nhất, dừng lỗ ở đáy cũ, theo giá đóng cửa, giữ tối đa 120 phiên, 6.710 lần.

| Tỷ lệ lời/lỗ | Số lần | Tới mốc lời trước | Dừng lỗ trước | Lời trung bình | Mức đứng giữa |
|---|---|---|---|---|---|
| dưới 1 | 4.631 | 70% | 20% | +1,3% | +3,9% |
| 1 đến 2 | 1.058 | 40% | 46% | +1,5% | −1,7% |
| 2 đến 3 | 377 | 32% | 55% | +2,3% | −4,2% |
| từ 3 | 644 | 21% | 71% | +2,5% | −2,9% |

Tỷ lệ cao thì lời trung bình nhỉnh hơn nhưng thua thường xuyên hơn; chưa kiểm định ý nghĩa thống kê, chưa trừ phí. Vì vậy giao diện nêu cả hai, không chấm lệnh đạt hay không đạt.
