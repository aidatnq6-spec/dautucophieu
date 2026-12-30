# Phân kỳ MACD tuần và kênh Donchian tuần (chủ sở hữu duyệt 28/12/2026)

Bốn bước từ DHE Phân tích kỹ thuật cao cấp, Bài 02 (MACD, Stochastic, Donchian, Williams %R).

## Số đo làm căn cứ (28/12/2026, VN100 từ 2016, trừ VN-Index, điểm % so với ngày thường; "rõ" là kiểm định 5% trên các đợt tách nhau)

- Phân kỳ MACD tuần ở đáy, đóng cửa vượt Confirm: 152 lần, +4,6 sau 20 phiên (rõ, 3/5 cách chia đợt), +7,9 sau 60 (không rõ). Không phân kỳ mà vượt đỉnh giữa: 369 lần, +0,4. So thẳng hai nhóm: +3,4, không rõ.
  MACD chênh từ 10%: 111 lần, +7,0 (rõ 5/5). Trước / sau giữa 2021: +3,3 không rõ / +5,4 rõ. Chỉ mới phân kỳ, chưa vượt: 256 lần, không rõ.
- Phân kỳ MACD tuần ở đỉnh: 336 lần, −0,5 sau 20 phiên (không rõ), −3,4 sau 60 (rõ 5/5). Đóng cửa dưới Confirm: 164 lần, −0,5 và −4,9 (rõ 5/5 ở 60). Trước / sau giữa 2021 ở 60 phiên: −8,5 rõ / −3,4 không rõ.
- Khung ngày: phân kỳ MACD không rõ ở cả đỉnh lẫn đáy.
- Phá kênh Donchian 20 tuần: lần đầu trong 20 tuần, kênh hẹp (thuộc 20% hẹp nhất trong 104 tuần trước): 335 lần, +1,8 sau 20 phiên (rõ 5/5); tính lại cách nhau 4 tuần: 438 lần, +1,3 (rõ 2/5); đổi 10, 20, 30 tuần và
  10%, 20%, 30% thì từ +0,2 đến +1,9, phần lớn không rõ. Thủng kênh hẹp 20 tuần: không rõ. Khối lượng từ 1,5 lần: không khác khối lượng thường.
- Xu hướng tăng (MA50 trên MA200), nến tuần chạm đường giữa kênh: 2.862 lần, −0,9 sau 20 phiên và −1,4 sau 60 (rõ 5/5 cả hai); 53% lên lại cạnh trên trước khi chạm cạnh dưới.
- RSI ngày từ 70 lúc phá kênh tuần: 496 lần, +1,4 sau 20 phiên (rõ 4/5), ngược với bài.
- Hệ MACD, Stochastic chậm (21, 5, 5), Stochastic nhanh (5, 3, 3): ngày không rõ, tuần 206 lần −3,8 sau 60 phiên (rõ 4/5). Sling Shot không rõ; phân kỳ âm theo sau 24% (ngày), 13% (tuần).
- Khoảng 140 phép so, riêng may rủi cho khoảng 7 kết quả rõ. VN100 là danh sách hôm nay.

Không làm: Stochastic; Williams %R (trùng thông tin với Stochastic, "trên 50" chính là trên đường giữa Donchian); Sling Shot; tự đếm sóng Elliott; nhắc mua khi phá kênh.

## Bước 1: phân kỳ MACD tuần trên biểu đồ tuần

- Đỉnh, đáy của Đỉnh, đáy tự động (giá đóng cửa, đảo chiều 10%). Hai đỉnh gần nhất: đỉnh sau cao hơn hoặc bằng mà MACD tuần thấp hơn; hai đáy gần nhất thì ngược lại. MACD lấy mức cao nhất (thấp nhất) từ 3 tuần trước đến 1 tuần
  sau tuần của đỉnh (đáy), chỉ tuần đã xong. Confirm là đáy (đỉnh) nằm giữa.
- Hết theo dõi khi giá đóng cửa đi qua đỉnh (đáy) sau, có đỉnh (đáy) mới, hoặc quá 120 phiên.
- Vẽ: nối hai giá đóng cửa, nối hai mức MACD trên khung MACD, đường đứt ở Confirm. Chưa qua Confirm thì có nút đặt cảnh báo giá. Số đo nằm ngay cạnh; chỉ số chưa đo nên không ghi số đo.

`domain/macd_divergence.py`, `GET /internal/trend/macd-divergence/{mã}`, `components/macd-divergence.tsx`.

## Bước 2: Mã có phân kỳ MACD tuần (Xu hướng, tab Đã đo được)

- Mã theo dõi có phân kỳ như ở bước 1, tính từ kho giá dài hạn: "Đang chờ Confirm" (gần mốc nhất lên đầu) và "Vừa qua Confirm trong 20 phiên" (mới nhất lên đầu). Mã qua Confirm lâu hơn chỉ nêu tên; mã thiếu phiên mới nhất nêu là thiếu.
- Lọc theo mã đang nắm như các bảng khác. Số đo của cả hai loại nằm dưới bảng.

`market/macd_board.py`, `GET /internal/trend/macd-divergences`, `components/macd-board.tsx`.

## Bước 3: Kênh Donchian 20 tuần trên biểu đồ tuần

- Cạnh trên, cạnh dưới là giá cao nhất, thấp nhất (kể cả râu nến) của 20 tuần đã xong gần nhất; đường giữa là trung bình hai cạnh, vẽ nét đứt. Có nút Hiện, Ẩn được nhớ trên trình duyệt.
- Độ rộng (cạnh trên / cạnh dưới − 1) so với 103 tuần trước: hẹp khi không quá 20% số tuần đó hẹp hơn, rộng khi từ 50%. Chưa đủ 103 tuần thì ghi chưa đủ. Nêu khi tuần gần nhất đóng cửa ra ngoài kênh của 20 tuần trước đó.
- Đo lại bằng mã của ứng dụng, bắt buộc đủ 103 tuần: vượt kênh hẹp 279 lần, +2,0 sau 20 phiên (rõ 5/5; trước / sau giữa 2021: +0,5 không rõ / +2,5 rõ), 54% số lần hơn VN-Index. Chạm đường giữa: như bảng trên.
- Không nhắc mua khi phá kênh. Chỉ số chưa đo nên không ghi số đo.

`domain/donchian.py`, `GET /internal/trend/donchian/{mã}`, `components/donchian-channel.tsx`.

## Bước 4: tám quy tắc "Cao cấp, Bài 02" trong Kiểm chứng quy tắc kỹ thuật

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Kết luận |
|---|---|---|---|---|---|
| Phân kỳ MACD tuần ở đỉnh | kém | 338 | −0,5 | −3,3 rõ | Có |
| … rồi đóng cửa dưới Confirm | kém | 164 | −0,5 | −4,8 rõ | Có |
| Phân kỳ MACD tuần ở đáy | hơn | 257 | +0,6 | −1,1 | Không thấy |
| … rồi đóng cửa trên Confirm | hơn | 152 | +4,6 rõ | +7,9 | Có |
| Vượt kênh Donchian 20 tuần đang hẹp | hơn | 279 | +2,1 rõ | +5,1 rõ | Có |
| Vượt kênh với khối lượng từ 1,5 lần | hơn | 508 | 0,0 | +3,0 | Không thấy |
| Vượt kênh lúc RSI ngày từ 70 | kém | 536 | +1,3 rõ | +2,5 rõ | Ngược lại |
| Về đường giữa kênh khi MA50 trên MA200 | hơn | 2.862 | −0,9 rõ | −1,3 rõ | Ngược lại |

- Đo lại mỗi tháng như các quy tắc khác; nút lọc riêng "Cao cấp, Bài 02". Không quy tắc cũ nào đổi kết luận. Không quy tắc nào của khóa cao cấp tính vào mức 5 quy tắc xấu riêng.
- Bốn quy tắc kênh cần nến (giá cao, thấp, khối lượng); mã thiếu nến thì không nêu. Không đưa Stochastic.

`domain/lesson_macd.py`.

## Khung Ngày của kênh Donchian (chủ sở hữu chọn 29/12/2026, `feat/donchian-khung-ngay`)
- Kênh 20 phiên đã xong, kể cả râu nến; độ rộng so với 250 phiên trước. Nút Kênh Donchian ở khung Ngày nhớ riêng và mặc định tắt vì biểu đồ Ngày đã nhiều đường. Khung Tháng, 1 giờ và nến bản lề khung Ngày: không làm.
- Đã đo (VN100 từ 2016 đến 28/12/2026, lần đầu trong 20 phiên, điểm % so với ngày thường đã trừ VN-Index):

| Sự kiện | Lần | 20 phiên | 60 phiên |
|---|---|---|---|
| Đóng cửa trên cạnh trên | 2.536 | −0,4 | −0,5 |
| như trên, kênh hẹp (thuộc 20% hẹp nhất) | 1.149 | −1,1 rõ | −2,7 rõ |
| như trên, kênh rộng (từ 50%) | 650 | +0,6 | +2,2 |
| như trên, khối lượng từ 1,5 lần | 1.905 | −0,2 | −0,7 |
| Đóng cửa dưới cạnh dưới | 2.465 | −0,9 rõ | −0,9 |
| Chạm đường giữa khi MA50 trên MA200 (cách nhau từ 5 phiên) | 8.043 | −0,2 | −0,4 |

- Vượt kênh hẹp kém hơn thường, ngược với bài và với khung tuần: kênh 30 phiên cũng −1,1 và −2,7 (rõ), 10 phiên −0,5 và −1,5 (chỉ 60 phiên rõ), 55 phiên không rõ. Trước 7/2021 −1,4 và −3,4 (không rõ), từ đó −1,1 (không rõ) và −3,0 (rõ).
- `GET /internal/trend/donchian/{mã}?frame=1D`. Chỉ số không có số đo.

## Vào sớm (Elliott, Bài 17, chủ sở hữu chọn cả ba bước ngày 30/12/2026, `feat/phan-ky-vao-som`)
- Bài nói thấy phân kỳ phải chờ giá qua đỉnh (đáy) gần nhất rồi mới vào. Khi giá chưa qua Confirm, dòng Phân kỳ của biểu đồ và nhóm "Đang chờ Confirm" của Mã có phân kỳ nêu số lần có đáy (đỉnh) mới trước mốc đó; đã qua hoặc là chỉ số thì không.
- Đã đo (VN100 từ 2016 đến 29/12/2026, từ ngày biết phân kỳ, giá đóng cửa nào tới trước trong 120 phiên, chỉ tính lần đã ngã ngũ), đỉnh / đáy: MACD tuần 45% (318) / 43% (297), MACD ngày 43% (375) / 45% (380), RSI tuần 43% (266) / 38% (143), RSI ngày 51% (368) / 43% (254). Trước và từ 7/2021 lệch nhau 0 đến 12 điểm %.
