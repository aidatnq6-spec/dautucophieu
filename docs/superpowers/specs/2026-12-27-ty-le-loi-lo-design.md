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

## Mốc chốt lời tự nhập (Elliott, Bài 20; chủ sở hữu chọn 30/12/2026)
- Ô **Mốc chốt lời của bạn** (nghìn đồng, không bắt buộc) trong Tỷ lệ lời/lỗ của lệnh, hiện cả khi mã chưa có đỉnh cũ. Không gợi ý mức nào. Nêu tỷ lệ, tỷ lệ thắng cần có và số đo ở khoảng cách gần nhất (gần theo tỷ lệ, không nội suy); ngoài khoảng đã đo thì nói chưa đo.
- Lưu cùng kế hoạch lệnh với tên `own` (tối đa ba mốc), theo dõi và tính tỷ lệ thắng ở Nhật ký như hai mốc kia; tệp xuất Nhật ký có thêm cột.
- Đã đo 30/12/2026: VN100 hiện nay từ 2016, 33.839 lần (cách 5 phiên, trung bình 20 phiên khớp từ 10 tỷ đồng), theo giá đóng cửa, tối đa 120 phiên. Mỗi ô: % tới mốc lời trước / % dừng lỗ trước.

| Dừng lỗ | lời 5% | 7% | 10% | 15% | 20% | 30% | 40% | 50% |
|---|---|---|---|---|---|---|---|---|
| 3% | 45/55 | 39/61 | 33/66 | 27/72 | 22/75 | 16/77 | 12/78 | 8/79 |
| 5% | 54/46 | 48/52 | 41/57 | 33/63 | 27/67 | 20/69 | 14/71 | 10/71 |
| 7% | 61/39 | 54/44 | 47/50 | 38/56 | 32/59 | 22/62 | 16/63 | 12/64 |
| 10% | 67/32 | 61/37 | 53/42 | 43/48 | 36/51 | 25/53 | 18/54 | 13/55 |
| 15% | 73/24 | 67/27 | 59/31 | 48/36 | 40/38 | 28/40 | 20/41 | 14/41 |
| 20% | 76/17 | 70/20 | 62/23 | 51/26 | 42/27 | 29/29 | 21/29 | 15/30 |

- Không hiện tỷ lệ riêng từng mã: chia mẫu thành 5 nhóm theo tỷ lệ của chính mã trong quá khứ, nhóm cao nhất về sau lại tới mốc lời ít nhất ở 7 trong 8 cặp khoảng cách đã thử; cặp còn lại (dừng 5%, chốt 5%) các nhóm gần như nhau. Từ 7/2021 mọi ô ở cột mốc lời thấp hơn trước đó, từ 4 đến 11 điểm %.
- Sáu công thức của Bài 20 (vượt B của flat, zigzag; xác nhận yếu, mạnh sau 5 sóng; sóng chéo; tam giác) không tới mốc lời trước nhiều hơn rõ so với cùng khoảng cách ở phiên cùng xu hướng.
