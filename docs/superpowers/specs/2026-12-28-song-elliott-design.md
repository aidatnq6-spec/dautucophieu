# Sóng Elliott, Bài 01: đo từng dấu hiệu, không đếm hộ

Kaizen từ DHE Phân tích và giao dịch theo sóng Elliott, Bài 01. Chủ sở hữu duyệt cả ba bước 28/12/2026, mỗi bước một nhánh.
Không làm: tự động đếm sóng, nhắc mua ở sóng 3, khung 4 giờ (chỉ có khoảng một năm nến giờ), dự báo sóng tiếp theo.

## Vì sao không tự động đếm
- Trong 105 lần đếm đủ 5 sóng đúng ba nguyên tắc (VN100 hiện nay, từ 2016, đảo chiều 10%), chỉ 5 lần ra cùng các điểm khi đổi mức đảo chiều sang 8% và 12%.
- 721 chuỗi đỉnh, đáy cao dần: 74% gãy trước đỉnh thứ 3, 14% dừng đúng ở đỉnh thứ 3 (5 sóng), 11% đi xa hơn.
- Sóng 2 giảm 70 đến 90% sóng 1: 12% trong 1.370 lần; 46% thủng chân sóng 1. Sóng 3 dài nhất: 36% của 203 lần có đủ 5 sóng tăng dần. Khối lượng sóng 1 đến 5 đúng cả bảng của bài: 8%.
- Bài ghi một chu kỳ có 89 sóng 4 giờ; đúng cách chia của bài thì là 144 (2, 8, 34, 144), 89 chỉ là phần tăng.

## Bước 1: chín quy tắc "Elliott, Bài 01" trong Kiểm chứng quy tắc kỹ thuật
Sóng là các đỉnh, đáy đã biết của `domain.swings` (đảo chiều 10%). Chỉ bắt đầu đếm từ một đáy thấp hơn đáy trước. Mỗi quy tắc là một sự kiện, chỉ dùng những gì đã biết vào ngày đó.

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Kết luận |
|---|---|---|---|---|---|
| Đóng cửa vượt đỉnh sóng 1 | hơn | 371 | +3,2 rõ | +3,1 rõ | Có |
| Như trên, sóng 2 giảm từ 70% sóng 1 | hơn | 86 | +4,1 rõ | +2,8 | Có |
| Như trên, khối lượng sóng 2 thấp hơn sóng 1 | hơn | 175 | +2,2 | +0,1 | Không thấy |
| Đỉnh thứ 3, đáy thứ 3 cao dần | hơn | 297 | +0,4 | −0,6 | Không thấy |
| Đỉnh thứ 3, đáy thứ 3 thấp dần | kém | 216 | −1,2 | +0,9 | Không thấy |
| Vượt đỉnh sóng 3 sau sóng 4 đúng luật | kém | 101 | −1,5 | −3,8 | Không thấy |
| Đủ 5 sóng đúng ba nguyên tắc, giá rời đỉnh 10% | kém | 89 | −0,9 | −1,5 | Không thấy |
| Như trên, khối lượng sóng 5 thấp hơn sóng 3 | kém | 27 | −2,4 | +0,7 | Không thấy |
| Hồi lên đỉnh thấp hơn, khối lượng thấp hơn nhịp giảm | kém | 676 | −0,4 | +0,6 | Không thấy |

- Chênh lệch là điểm % so với ngày thường, đã trừ VN-Index.
- Vượt đỉnh sóng 1 theo mức đảo chiều, sau 20 phiên: 8% +0,4 (không rõ), 10% +3,2, 12% +3,4, 15% +3,4 (đều rõ). Trước 7/2021 +4,8 (rõ), từ 7/2021 +1,8 (không rõ). Hơn VN-Index 52% số lần, ngày thường 47%.
- Không quy tắc nào tính vào mức 5 quy tắc xấu riêng. Ba quy tắc khối lượng cần đủ nến ngày; thiếu thì không nêu.

`domain/elliott.py`.

## Bước 2: Chờ vượt đỉnh sóng 1
- Đáy mới (thấp hơn đáy trước), đỉnh, đáy cao hơn: sóng 1 và sóng 2 theo cách gọi của bài. Đang chờ: chưa đóng cửa trên đỉnh đó, chưa đóng cửa dưới đáy sóng 2, chưa có đỉnh, đáy tiếp theo. Vừa vượt: trong 20 phiên; nếu sau đó đã thủng đáy sóng 2 thì ghi rõ và không kèm câu "Đã đo" (`wave_now`).
- Dòng Đỉnh, đáy dưới biểu đồ Ngày (`GET /internal/trend/swings/{mã}`, trường `wave`; `components/first-wave.tsx`): thêm mức chờ vượt, phần sóng 2 đã lùi lại, câu "Đã đo" kèm chỗ chưa chắc. Nút Đặt cảnh báo của mức trên dùng lại; chỉ thêm nút khi mức đó khác đỉnh sóng 1. Chỉ số không có vì chỉ đo trên cổ phiếu.
- Khối Chờ vượt đỉnh sóng 1 ở tab Đã đo được (`market/wave_board.py`, `GET /internal/trend/waves`, `components/wave-board.tsx`), từ kho giá dài hạn: đang chờ (gần nhất trước), vừa vượt (mới nhất trước), lọc mã đang nắm. Không có mã nào thì một dòng.
- Không vào Telegram, không tự nhắc.

## Bước 3: Kiểm tra cách đếm của bạn
- Nút Đếm sóng cạnh các công cụ vẽ, chỉ ở biểu đồ Ngày của cổ phiếu và chỉ số (`lib/wave-count.ts`, `components/wave-count.tsx`). Chủ sở hữu bấm lần lượt điểm 0 đến 5; điểm 0 nằm ở phía (cao nhất, thấp nhất) gần chỗ bấm hơn, sau đó đỉnh, đáy xen kẽ; app lấy giá cao nhất hoặc thấp nhất trong 2 nến quanh chỗ bấm. Đủ 6 điểm thì về Con trỏ. Đếm sóng giảm cũng được, xét ngược chiều.
- Ba nguyên tắc của bài: sóng 2 không chạm hoặc qua điểm đầu sóng 1; sóng 3 không ngắn nhất (theo giá); sóng 4 không chạm vùng giá sóng 1 (trừ sóng chéo). Chưa đủ điểm thì ghi "Chờ". Thêm phần sóng 2, sóng 4 lùi lại, sóng 5 bị cụt, và nến nào vượt quá điểm đã chọn.
- Khối lượng trung bình một phiên từng sóng so với bảng của bài, chỉ khi đếm sóng tăng; thiếu khối lượng ở nến nào thì nói không đủ, không ước lượng.
- Chỉ lưu ngày và phía của từng điểm trên trình duyệt (`trend-wave-count`), giá đọc lại từ biểu đồ nên theo đúng giá đã điều chỉnh. Không ghi vào kho hình vẽ, không gửi đi đâu.
- App không tự chọn điểm và không đoán sóng tiếp theo.
