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

# Bài 02: sóng đẩy, sóng chéo (chủ sở hữu duyệt hai bước 28/12/2026, mỗi bước một nhánh)
Không làm: giá mục tiêu theo Fibonacci, tự nhận sóng chéo rồi nhắc, kiểm tra sóng con, trùng khung, nguyên lý hoán đổi (cần đếm nhiều cấp sóng, mà cách đếm đổi theo mức đảo chiều).

## Đã đo (VN100 hiện nay từ 2016, đảo chiều 10%; 8% và 12% cùng bức tranh)
- Sóng 2 gần 0,382; 0,5; 0,618 (±0,05): 49% (461 lần sau đó vượt đỉnh sóng 1), dời mốc đi chỗ khác 34% đến 47%. Sóng 3 gần 1,618; 2; 2,618; 3,618 (±0,1): 11% (462), dời đi 10% đến 14%; ngắn hơn sóng 1: 47%. Sóng 4 nông hơn sóng 2: 46% (306).
- Sóng 3 từ 1,618: sóng 5 bằng 0,8 đến 1,25 lần sóng 1 chỉ 14% (76), giữa là 2,02.
- Sau khi vượt đỉnh sóng 1, tới 1,618 trước khi thủng đáy sóng 2: 52% (448), ngày bất kỳ cùng mã với cùng khoảng cách %: 49%; từ 7/2021 43% so với 49%.
- Sau sóng chéo tăng, về đáy sóng 4 trước khi có đỉnh mới 51%, về đáy sóng 2 39% (98); ngày bất kỳ cùng khoảng cách 46%, 32%.
- Bài không khớp: Bài 01 ghi sóng 2 lùi 70% đến 90%, Bài 02 ghi 0,382 đến 0,618 (sóng đẩy), 0,786 đến 0,8 (sóng chéo thu hẹp); mục 3.3 cho Leading Diagonal 5-3-5-3-5 mà 3.4 bắt mọi sóng con là zigzag; ví dụ BID gộp 5-3-5-3-5 với W-X-Y.

## Bước 1: Kiểm tra cách đếm phân biệt sóng đẩy và sóng chéo (thay cách xét sóng 4 ở bước 3 của Bài 01)
- Sóng 4 chạm vùng giá sóng 1: có điểm 4 thì ghi "Chờ" (chỉ còn hợp lệ nếu là sóng chéo). Đủ điểm 5: sóng 1 > 3 > 5 là sóng chéo thu hẹp, 1 < 3 < 5 là mở rộng, còn lại là phạm.
- Đủ 6 điểm kết luận một trong bốn: khớp sóng đẩy, sóng chéo thu hẹp, sóng chéo mở rộng, không khớp dạng nào (phạm bất kỳ nguyên tắc nào). Khớp là khớp về giá; không xét sóng con.
- Thêm độ dài sóng 3, sóng 5 so với sóng 1, thời gian sóng 5; sóng 2 nêu mốc của cả hai bài. Sóng chéo thì vẽ nét đứt hai đường 1-3, 2-4 tới điểm 5, thẳng theo số nến, không kéo ra tương lai.
- Chờ vượt đỉnh sóng 1: phần số đo ghi rõ 1,618 không đáng dùng làm giá mục tiêu.

## Bước 2: năm quy tắc "Elliott, Bài 02" trong Kiểm chứng quy tắc kỹ thuật (`diagonal_moments`)
Sóng chéo: sáu đỉnh, đáy đã biết (đảo chiều 10%) nối tiếp cùng hướng, sóng 4 chạm vùng giá sóng 1, sóng 1, 3, 5 ngắn dần hoặc dài dần. Không cần bắt đầu từ đáy mới vì bài cho sóng chéo đứng ở cuối xu hướng. Điểm % so với ngày thường, đã trừ VN-Index:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Kết luận |
|---|---|---|---|---|---|
| Sóng chéo tăng xong, giá rời đỉnh 10% | kém | 69 | +1,0 | +0,7 | Không thấy |
| Dạng thu hẹp | kém | 33 | +1,8 | −0,1 | Không thấy |
| Dạng mở rộng | kém | 36 | +0,9 | +0,2 | Không thấy |
| Sau đó đóng cửa dưới đường nối đáy 2 và 4 | kém | 44 | −0,0 | −2,2 | Không thấy |
| Sóng chéo giảm xong, giá rời đáy 10% | hơn | 66 | +1,2 | +0,6 | Không thấy |

- Đảo chiều 8%, 12%, 15% và chia trước, từ 7/2021 cũng không quy tắc nào rõ. Đường 2-4 chỉ xét khi chưa có đỉnh mới. Không tính vào mức 5 quy tắc xấu riêng.

# Bài 03: nhịp chỉnh (chủ sở hữu duyệt hai bước 28/12/2026, mỗi bước một nhánh)
Không làm: giá mục tiêu tam giác và mốc Fibonacci của sóng B, C; danh sách mã đang có flat, tam giác; quy tắc 45°; sóng con ở khung 4 giờ, 1 giờ.

## Đã đo (VN100 hiện nay từ 2016, nhịp chỉnh trong nhịp tăng, đảo chiều 5%; thử thêm tới 10%)
- Sau 20 phiên, điểm % so với ngày thường đã trừ VN-Index: xem bảng ở Bước 2. Flat tiêu chuẩn dương ở cả sáu mức đảo chiều 4% đến 10%, rõ ở ba mức; nới định nghĩa thì phần lớn không rõ; sau 60 phiên không rõ.
- Về đỉnh cũ trước khi thủng đáy C sau zigzag: 46%, ngày bất kỳ cùng khoảng cách 45%. Giá mục tiêu "lọt lòng" của tam giác: 44% so với 39% (45 lần); ở 10% là 35% so với 39%.
- Sóng B 1,236 đến 1,382 lần A: 8%, dời mốc 6% đến 8%. Sóng C 1; 1,618; 2,618 lần A: 24%, dời mốc 22% đến 24%.
- Độ dốc, so các nhịp tăng dài tương đương: nhịp dốc có đỉnh mới sau 23 phiên, thoải sau 50; nhịp sau của nhịp thoải cũng chậm hơn. Ngược với bài; chỉ tính các lần đã có đỉnh mới, và mã biến động mạnh vốn dốc hơn.
- Bài sai: 0,786 ghi là 7/8 (0,875); zigzag ba W-X-Y-X-Z ghi hai sóng nối là "X và Z", đúng ra đều là X.

## Bước 1: Đếm nhịp chỉnh (`lib/correction-count.ts`, `components/correction-count.tsx`)
- Nút cạnh Đếm sóng, dùng chung cách chọn điểm (`CountFrame`, `useWaveCount`), nhớ riêng trên trình duyệt (`trend-correction-count`). Điểm: 0, 1 (đầu, cuối sóng trước), A, B, C, rồi D, E nếu xét tam giác. Hai chiều tăng, giảm xét như nhau.
- Có C thì gọi tên theo giá, mức do app chọn vì bài chỉ nói bằng chữ: flat khi B ≥ 0,9A; tiêu chuẩn khi C lệch A tối đa 25%; B quá điểm đầu sóng A là chạy đà (C chưa qua A) hoặc mở rộng (C qua A); kéo dài khi C ≥ 2,618A; zigzag khi B < 0,8A và C qua A. Còn lại là không khớp loại nào.
- Có D: thu hẹp, loe rộng, kháng cự, hỗ trợ (cạnh ngang khi hai điểm lệch tối đa 10% sóng A), chạy đà; E phải nằm đúng phía. Lùi hết sóng trước thì không còn là nhịp chỉnh.
- Tam giác: nét đứt A-C và B-D tới nến mới nhất, hai điểm vào theo hướng sóng trước (đóng cửa qua đường B-D, qua D) kèm ngày đã qua hoặc nút Đặt cảnh báo ở D; nhắc không được ở sóng 2; nói rõ không nêu giá mục tiêu.
- Câu "Đã đo" theo đúng loại vừa gọi tên. Không xét sóng con, không tự tìm nhịp chỉnh.

## Bước 2: sáu quy tắc "Elliott, Bài 03" trong Kiểm chứng quy tắc kỹ thuật (`correction_moments`)
Cùng mức phân loại với Đếm nhịp chỉnh, trên giá đóng cửa, đảo chiều 5%, tính từ lúc biết đáy C. Điểm % so với ngày thường, đã trừ VN-Index; bài đều nói hơn:

| Quy tắc | Lần | 20 phiên | 60 phiên | Kết luận |
|---|---|---|---|---|
| Flat tiêu chuẩn trong nhịp tăng | 49 | +6,2 rõ | +2,5 | Có |
| Flat chạy đà | 1.581 | +0,3 | +0,2 | Không thấy |
| Flat mở rộng | 290 | −0,5 | −0,2 | Không thấy |
| Zigzag | 299 | −0,8 | −1,1 | Không thấy |
| Tam giác thu hẹp, đóng cửa trên đường B-D | 32 | −0,8 | +3,2 | Không thấy |
| Tam giác thu hẹp, đóng cửa trên D | 29 | −1,2 | +2,0 | Không thấy |

- **Flat tiêu chuẩn chưa đáng tin:** 12 lần trước 7/2021 +17,1 (rõ), 37 lần từ 7/2021 +1,5 (không rõ). Có trong bảng để tự đo lại mỗi tháng, không tính vào mức 5 quy tắc xấu riêng.
- Tam giác không đòi trước đó phải tăng (đòi thì còn 6 lần). Đảo chiều 10%: tam giác, điểm vào 1 có 16 lần +10,8 rõ, zigzag −2,8 rõ (117); không giữ ở 5% và 7%.

# Bài 04: nhịp chỉnh phức tạp (chủ sở hữu chọn bước 1 và 2 ngày 29/12/2026, mỗi bước một nhánh)
Mục đích: giúp loại sớm một cách đếm sai, và đo lại mỗi tháng các điều bài nói thay vì tin theo.
Không làm: góc 75° và kim đồng hồ (góc đổi theo cỡ biểu đồ), báo ngày đảo chiều theo công thức thời gian, tự tìm W-X-Y, nhắc mua.

## Các cách đã xét
- **Đã chọn:** thêm hai dòng vào công cụ đếm đang có, cộng năm quy tắc trong Kiểm chứng. Dùng được ngay, không thêm công cụ mới.
- Thêm cả công cụ Đếm nhịp chỉnh kép W-X-Y: việc lớn nhất mà số đo cho thấy ít lợi nhất; để lại.
- Chỉ thêm hai dòng: nhanh nhất, nhưng tam giác cạn khối lượng và 5 sóng giảm bị phủ hết sẽ không được đo lại khi có thêm lần mới.

## Đã đo (VN100 hiện nay từ 2016 đến 28/12/2026, đảo chiều 5%; thử thêm 4%, 7%, 10%)
- Độ dốc (mức tăng mỗi phiên so với biến động 60 phiên trước), cùng mức tăng 20% đến 40%: nhịp dốc có đỉnh mới sau 18 phiên, thoải sau khoảng 32; từ 4 đỉnh, đáy trở lên trước khi có đỉnh mới: 32% và 30%. Ngược với bài.
- Sóng Y dài k×W − X (±2 nến): k 1,618 trúng 11%, 1,5 trúng 13%, 1,35 trúng 12%, 1,75 trúng 11%.
- 670 lần đủ 5 sóng tăng: 100 lần (15%) đóng cửa dưới điểm 0 trước khi có đỉnh mới.
- Tam giác ở đuôi W-X-Y rồi phá lên: 12 lần, quá ít nên không thành quy tắc.
- Khoảng 200 phép so, riêng may rủi đã cho vài kết quả rõ. VN100 là danh sách hôm nay.
- Bài không khớp: 12:00 đến 1:30 là 45° đến 90°, bài ghi 75° đến 90°; 3:00 đến 4:30 là hướng xuống; 2.1 chỉ cho tam giác ở cuối mà 2.2 cho sóng X là tam giác; "thời gian bằng nhau" W − X = Y nghĩa là W bằng X + Y.

## Bước 1: hai dòng trong công cụ đếm (`feat/elliott-bai-04-cong-cu-dem`, chỉ web)
- **Đếm sóng**, khi đủ 6 điểm và khớp sóng đẩy (sóng chéo không xét, vì Bài 02 cho sóng chéo ở cuối xu hướng bị phủ hết):
  - Chưa có giá đóng cửa qua điểm 0 sau điểm 5: "Đóng cửa dưới 21,50 (điểm 0) thì theo bài, 5 sóng này không phải sóng 1." kèm nút Đặt cảnh báo.
  - Đã có: nêu ngày đầu tiên và "theo bài, 5 sóng này không phải sóng 1 mà là sóng C của nhịp chỉnh". Không còn nút.
  - Đếm sóng giảm thì xét ngược chiều ("trên"). Đóng cửa đúng bằng điểm 0 thì chưa tính là qua. Phần chú thích thêm con số 100 trong 670 lần.
- **Đếm nhịp chỉnh**, khi là một dạng tam giác: "Khối lượng 5 phiên gần nhất bằng 62% trung bình 50 phiên; bài: cạn dần ở cuối tam giác."
  - Đã đóng cửa qua đường B-D thì tính 5 và 50 phiên ngay trước ngày đó, và nêu ngày. 50 phiên gồm cả 5 phiên kia, đúng như lúc đo.
  - Chưa đủ 50 phiên, hoặc có phiên thiếu khối lượng, thì ghi không đủ; không ước lượng.
  - Chỉ nêu số, không ghi Đúng hay Phạm. Với tam giác thu hẹp sau sóng tăng, chú thích thêm số đo: dưới 80% rồi phá lên, 15 lần, chưa khác ngày thường rõ.

## Bước 2: năm quy tắc "Elliott, Bài 04" trong Kiểm chứng (`feat/elliott-bai-04-kiem-chung`, `complex_moments` trong `domain/elliott.py`)
Đỉnh, đáy trên giá đóng cửa, đảo chiều 5%; chỉ dùng những gì đã biết vào ngày đó. Không tính vào mức 5 quy tắc xấu riêng. Điểm % so với ngày thường, đã trừ VN-Index, theo bộ kiểm chứng (giá đến 28/12/2026):

| Quy tắc | Bài nói | Ngày tính | Lần | 20 phiên | 60 phiên |
|---|---|---|---|---|---|
| Nhịp chỉnh kép W-X-Y trong nhịp tăng: W và Y đều là flat hoặc zigzag theo mức của Bài 03, chưa lùi hết nhịp tăng | hơn | biết đáy Y | 1.255 | −0,6 | −0,2 |
| Sóng Y chạm mốc 1,618×W − X (từ 3 nến), giá vẫn chưa có đáy đã biết | hơn | đúng phiên đó | 774 | +0,1 | −0,2 |
| Tam giác thu hẹp, khối lượng 5 phiên trước dưới 80% trung bình 50 phiên, đóng cửa trên đường B-D | hơn | phiên phá lên | 15 | −0,5 | +6,0 |
| 5 sóng tăng đúng ba nguyên tắc rồi đóng cửa dưới điểm 0, trước khi có đỉnh mới | kém | phiên đó | 80 | −1,4 | −1,5 |
| 5 sóng giảm (xét ngược chiều) rồi đóng cửa trên điểm 0, trước khi có đáy mới | hơn | phiên đó | 94 | +1,9 | +5,3 |

- Không quy tắc nào rõ ở mức 5%. Quy tắc cuối dương ở cả bốn mức, rõ ở 4%; bài chỉ nói chiều tăng, chiều giảm là app xét ngược lại.
- Bộ kiểm chứng chỉ tính lúc mã giao dịch từ 10 tỷ đồng mỗi phiên, bản đo thử thì không (1.427, 957, 21, 97, 108 lần). Bỏ bộ lọc đó thì hai bên ra cùng số ở cả năm quy tắc. Kết luận không đổi: không quy tắc nào rõ.
- Quy tắc khối lượng cần đủ nến ngày; thiếu thì không nêu. Sau khi merge, xóa `data/rule-checks.json` để lượt 08:30 tính lại (cách đã có trong spec Kiểm chứng).

## Kiểm tra
- Bước 1: test cho cả hai chiều, chưa qua, đã qua, bằng đúng điểm 0, sóng chéo, thiếu khối lượng; một test trình duyệt cho dòng mới và nút Đặt cảnh báo.
- Bước 2: mỗi quy tắc một chuỗi giá dựng tay có và không có sự kiện; thêm phiên về sau không làm đổi ngày của sự kiện cũ.

# Bài 05: hoán đổi sóng (chủ sở hữu chọn bước 1 và 2 ngày 29/12/2026, mỗi bước một nhánh)
Mục đích: biết nên kiên nhẫn bao lâu với một nhịp lùi, và đối chiếu cách đếm với bài mà không loại nhầm vì hoán đổi.
Không làm: tự hạ cấp độ sóng, sóng 1 và 5 cùng là sóng chéo (cần sóng con), giá chốt lời theo 1,618, góc 75° và trục 45°, năm quy tắc Bài 05 trong Kiểm chứng (để lại).

## Đã đo (VN100 hiện nay từ 2016 đến 28/12/2026; so với giá đó xáo trộn theo khối 5 phiên)
- Hoán đổi độ sâu (một sóng từ 50%, một sóng dưới): 55% đến 58% ở đảo chiều 5% đến 12%, xáo trộn 60% đến 64%. Hoán đổi thời gian (gấp đôi trở lên): 52% đến 62%, xáo trộn 57% đến 61%.
- Giống cả độ sâu (lệch dưới 10 điểm %) và thời gian (dưới 1,5 lần): 30 trong 670 (4,5%, xáo trộn 5,1%) ở 5%; 30 trong 406 (7,4%, 5,1%) ở 7%; 20 trong 238 (8,4%, 6,3%) ở 10%. Sau đó có đỉnh mới trước khi thủng đáy sóng 4: 19/30, 15/30, 7/20; các lần khác 50%, 51%, 55%.
- Bộ sóng chuẩn (mở rộng, có hoán đổi) kém ngày thường rõ chỉ ở 7%; phân kỳ RSI, MACD ở sóng 5 không rõ. Đỉnh sóng 3 không dồn trước mốc 1,618.
- Lùi nông (tới 38% nhịp tăng) có đỉnh mới nhanh hơn lùi sâu (từ 57%), so các lần cùng quãng đường về đỉnh, gộp các lần cùng đợt 20 phiên: còn cách 3% đến 10% lúc biết đáy, rõ ở 5% (68% và 47%), 7% (67% và 44%), 10% (62% và 40%), không rõ ở 12% (55% và 40%). Khoảng 3% đến 6% thì không rõ.
  Lợi nhuận sau 20 và 60 phiên của cả hai nhóm không hơn ngày thường rõ.
- Bài không khớp: 2.1 bắt buộc khác kết cấu, 2.4 chỉ cấm giống cả ba; Bài 01 chờ sóng 2 lùi 70% đến 90% rồi vào sóng 3 mạnh, 8.3 nói lùi sâu thì tăng chậm.

## Bước 1: Nhịp lùi nông hay sâu (`feat/elliott-bai-05-nhip-lui`, `dip_now` trong `domain/swings.py`, trường `dip` của `GET /internal/trend/swings/{mã}`, `components/dip-depth.tsx`)
- Trong dòng Đỉnh, đáy dưới biểu đồ Ngày, chỉ cổ phiếu. Đỉnh, đáy đảo chiều 10% theo giá đóng cửa. Có khi đáy đã biết, cao hơn đáy trước, và từ đó chưa đóng cửa trên đỉnh cũ.
- Nêu đỉnh, đáy, phần nhịp tăng đã lùi (nông, vừa, sâu) và quãng đường còn lại. Số đo chọn theo quãng đường **lúc biết đáy**, vì đo như vậy:

| Cách đỉnh cũ lúc biết đáy | Lùi nông | Lùi vừa | Lùi sâu |
|---|---|---|---|
| dưới 3% | 82% (173) | 80% (134) | 80% (186) |
| 3% đến 10% | 62% (110) | 56% (144) | 40% (252) |
| từ 10% | 17 lần, không kết luận | 31% (87) | 11% (282) |

- Tỷ lệ là có đỉnh mới trong 20 phiên từ khi biết đáy. Quá 20 phiên thì nói số đo không còn áp dụng. Không nhắc, không vào Telegram.

## Bước 2: hoán đổi trong Đếm sóng (`feat/elliott-bai-05-hoan-doi`, chỉ web)
- Từ điểm 4, khi còn có thể là sóng đẩy (sóng 4 chưa chạm vùng giá sóng 1, sóng 2 chưa qua điểm 0): nêu độ sâu và số phiên của sóng 2, sóng 4 cạnh nhau. Hai chiều tăng, giảm như nhau.
- Gần nhau là độ sâu lệch dưới 10 điểm % và thời gian chưa gấp 1,5 lần (app chọn). Gần nhau cả hai thì ghi "Khác bài", không ghi "Phạm" và không tính vào số nguyên tắc bị phạm; còn lại ghi "Đúng". Chú thích kèm số đo và nói rõ không xét được kết cấu.

# Bài 06: thực hành (chủ sở hữu chọn cả ba bước ngày 29/12/2026, làm theo thứ tự 1, 3, 2, mỗi bước một nhánh)
Không làm: nhắc mua sau sóng chéo khởi đầu, giá mục tiêu ở chân sóng 4, tự đếm từ khung Tháng xuống Ngày, kiểm tra sóng con, đổi mức gọi tên flat (B từ 0,9).

## Đã đo (VN100 hiện nay từ 2016 đến 28/12/2026, đảo chiều 5%, 7%, 10%, 12%; điểm % so với ngày thường, đã trừ VN-Index)
- Nhịp lùi vừa xong, kéo dài bằng hoặc hơn nhịp tăng: sau 60 phiên −1,9; −3,3; −4,8 (rõ) và −1,9 (không rõ). Ngắn hơn một phần tư nhịp tăng: +1,6; +1,6; +0,5; +0,5 (không rõ). Bài nói ngược lại: chỉnh quá nhanh là chưa xong.
- Đang lùi lâu bằng hoặc hơn nhịp tăng, đảo chiều 10%: sau 60 phiên −2,7 (rõ, trước 7/2021 −3,1, từ đó −2,3, đều rõ); 12% −2,7 (rõ); 7% −2,1 (không rõ). So trong nhóm đã dưới MA200 thì −0,4 (không rõ), trên MA200 −4,2 (rõ, 235 lần).
- Khối lượng sóng chéo thu hẹp giảm dần 29% đến 36%, mở rộng tăng dần 21% đến 30% số lần. Sóng 2 sau sóng chéo về chân sóng 4 (±3%): 12% đến 24%, mức giữa sóng 4 và 5: 17% đến 39%. Vượt đỉnh sóng chéo khởi đầu: 17 đến 42 lần, không rõ.
- Flat với B từ 2/3 thay vì 0,9 lần A: phần hơn ngày thường mất đi. Zigzag cụt, bằng, kéo dài: không khác nhau ổn định.
- Bài không khớp: PVH không phải Bảo Việt (BVH); sóng B của VCB năm 2021 theo giá đóng cửa đã điều chỉnh dài khoảng 1,56 lần A, bài ghi 1,272 đến 1,382.

## Bước 1: sửa Đếm sóng (`feat/elliott-bai-06-dem-song`, chỉ web)
- Sóng 4 chạm vùng giá sóng 1 thì không so bảng khối lượng của sóng đẩy nữa: chờ điểm 5; thu hẹp so giảm dần, mở rộng so tăng dần qua sóng 1, 3, 5; không phải sóng chéo thì không so.
- Nến trong sóng 4 vượt quá điểm 4: nêu ngoại lệ tam giác của bài trước khi bảo xem lại điểm. Nến sau điểm 4 vẫn là xem lại điểm.

## Bước 3 (làm thứ hai): hai quy tắc "Elliott, Bài 06" trong Kiểm chứng (`feat/elliott-bai-06-kiem-chung`, `dip_moments` trong `domain/elliott.py`, `falling` trong `domain/swings.py`)
- `ell_dip_long` là trạng thái (đọc mỗi 20 phiên): đang lùi từ một đỉnh đã biết, số phiên từ đỉnh bằng hoặc hơn số phiên của nhịp tăng trước, chưa lùi hết. `ell_dip_done`: đáy vừa được biết, nhịp lùi dài bằng hoặc hơn nhịp tăng.
- Cột Bài nói ghi "tốt hơn thường" vì bài coi đủ thời gian là nhịp chỉnh hoàn chỉnh; kết quả đo ngược lại. Không tính vào mức 5 quy tắc xấu riêng, chỉ dùng giá đóng cửa.

## Bước 2 (làm sau cùng): Nhịp đang lùi (`feat/elliott-bai-06-dang-lui`, trường `falling` của `GET /internal/trend/swings/{mã}`, `components/falling-now.tsx`)
- Trong dòng Đỉnh, đáy dưới biểu đồ Ngày, chỉ cổ phiếu, khi đỉnh đã biết mà đáy chưa: đã lùi bao nhiêu phần nhịp tăng (nông, vừa, sâu theo Bài 05), số phiên lùi so với số phiên tăng, giá đóng cửa làm đáy được xác nhận (đáy đang có cộng 10%) kèm nút Đặt cảnh báo. Dòng rút gọn nêu phần đã lùi.
- Đã xuống tới hoặc dưới điểm đầu nhịp tăng: nói không còn là nhịp chỉnh của nhịp tăng đó, không kèm số đo.
- Lùi lâu bằng hoặc hơn nhịp tăng: kèm số đo 60 phiên của quy tắc `ell_dip_long` (tính lại mỗi tháng). Giá dưới MA200 thì nói thêm rằng riêng nhóm đó không khác thường rõ; chưa đủ 200 phiên thì nói chưa biết. Không nhắc, không vào Telegram.

# Bài 07: sóng mở rộng (chủ sở hữu chọn cả ba bước ngày 29/12/2026, mỗi bước một nhánh)
Không làm: giá mục tiêu và vùng giao thoa Fibonacci, góc 30° đến 45°, tự nhận mở rộng kép hay 9 sóng (cần sóng con), kiểm tra "trùng khung".

## Đã đo (VN100 hiện nay từ 2016 đến 28/12/2026; so với giá đó xáo trộn theo khối 5 phiên)
- Sóng mở rộng (dài nhất từ 1,618 lần sóng dài nhì, theo giá), đảo chiều 5%, 319 lần đủ 5 sóng: không có 58%, sóng 3 30%, sóng 5 8%, sóng 1 3%; xáo trộn 61%, 28%, 9%, 2%. Trong các lần có mở rộng, sóng 3 chiếm 72%, xáo trộn cũng 72%.
- Mốc của bài khi sóng 3 mở rộng (97 lần): sóng 5 so với sóng 1 trúng 23% (dời mốc 18% đến 29%), so với quãng 0 đến 3 trúng 32% (18% đến 40%). Sóng 5 mở rộng (26 lần) 19% (19% đến 46%). Mốc từ sóng 2, sóng 4 (thước Reverse) cũng ngang nhau.
- Hai sóng 1 và 5 gần bằng nhau về giá thì khác thời gian: 78%, không bằng nhau thì 76%.
- Khối lượng phiên vượt đỉnh sóng 3 lớn hơn mọi phiên của sóng 3: 107 lần ở 5%, 26 lần ở 10%, không khác rõ so với lúc khối lượng thường; sóng 5 dài từ 1,618 lần sóng 3 11% và 7% (5%), 15% và 13% (10%).
- Bài không cho số cho "dài hơn bình thường"; "Maider" không phải thuật ngữ tiếng Anh tìm được, chỉ hiểu theo nghĩa bài giải thích là mỏng hơn.

## Bước 1: đỉnh cũ vừa vượt trong Điểm dừng lỗ (`feat/elliott-bai-07-dung-lo`)
- Xem [2026-12-27-diem-dung-lo-design.md](2026-12-27-diem-dung-lo-design.md).

## Bước 2: sóng mở rộng trong Đếm sóng (`feat/elliott-bai-07-dem-song`, chỉ web)
- Đủ điểm 5, khớp sóng đẩy: gọi tên sóng mở rộng và chỉ nêu các tỷ lệ của bài cho trường hợp đó, kèm tỷ lệ của cách đếm này; không có thì nói không có. Dòng Sóng 5 không còn nhắc chuyện sóng 3 mở rộng. Sóng chéo không xét.
- Có điểm 4, chưa có điểm 5, sóng 4 chưa chạm vùng giá sóng 1, chưa phạm nguyên tắc nào: "Đóng cửa dưới … (điểm 4) thì theo bài, cách đếm này không còn đúng" kèm nút Đặt cảnh báo; đã đóng cửa qua thì nêu ngày. Hai chiều tăng, giảm như nhau. Có điểm 5 thì xét điểm 0 như Bài 04.

## Bước 3: bốn quy tắc "Elliott, Bài 07" trong Kiểm chứng (`feat/elliott-bai-07-kiem-chung`, `extension_moments` trong `domain/elliott.py`)
Đỉnh, đáy đảo chiều 10%. Không tính vào mức 5 quy tắc xấu riêng. Điểm % so với ngày thường, đã trừ VN-Index, giá đến 28/12/2026:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên |
|---|---|---|---|---|
| `ell_few_down`: tăng từ 10% trong 20 phiên, tối đa 6 phiên giảm, mỗi phiên giảm trung bình tối đa 60% phiên tăng (trạng thái) | hơn | 217 | +2,3 | +5,7 rõ |
| `ell_few_up`: ngược chiều (trạng thái) | kém | 70 | +2,0 | +4,1 |
| `ell_channel_loud`: đóng cửa vượt kênh 0-2, khối lượng từ 1,5 lần trung bình 20 phiên trước | hơn | 144 | +3,8 rõ | +5,3 rõ |
| `ell_wave5_loud`: vượt đỉnh sóng 3, khối lượng lớn hơn mọi phiên của sóng 3 | hơn | 26 | −0,5 | −4,3 |

- **`ell_few_down` chưa đáng tin:** dời ngày lấy mẫu 5, 10, 15 phiên thì 60 phiên còn +3,0; +3,5; +1,5, đều không rõ. Đổi các mức (tăng 5% đến 15%, 5 đến 7 phiên, 50% đến 70%) thì luôn dương, phần lớn rõ.
- **Kênh 0-2:** 5% và 7% không rõ (−0,8 và +0,8 sau 60 phiên); so với vượt kênh mà khối lượng nhỏ cũng không khác rõ. Trước 7/2021 +9,8 (rõ), từ đó +1,7 (không rõ).
- Hai quy tắc khối lượng cần đủ nến ngày; thiếu thì không nêu (`BY_CANDLE`). Sau khi merge, tính lại `data/rule-checks.json`.

# Bài 08: thước Fibonacci và kênh sóng (chủ sở hữu chọn cả ba bước ngày 29/12/2026, theo thứ tự 1, 2, 3, mỗi bước một nhánh)
Không làm: giá mục tiêu sóng 5, sóng C, lịch ngày đảo chiều, kiểm định bộ 5 sóng theo chân sóng 4, nhắc mua khi phá kênh hay kiểm tra lại, giới hạn hai lần chuyển kênh, góc 75°. Hai điểm vào của tam giác đã có từ Bài 03.

## Đã đo (VN100 hiện nay từ 2016 đến 28/12/2026, đảo chiều 5%, 7%, 10%; so với giá đó xáo trộn theo khối 5 phiên)
- Nhịp tăng sau một nhịp lùi dừng gần 1,382; 1,618; 2; 2,618 lần nhịp lùi (±0,05): 16% đến 18%, xáo trộn 16%, dời mốc 18% đến 19%. Đi quá 2,0: 46%.
- Chân sóng 4 ở 0,382; 0,5; 0,618 của cả bộ 5 sóng (±0,03): 32% đến 34%, xáo trộn 32% đến 40%, dời mốc 32% đến 36%. Sóng 5 chiếm 0,236 đến 0,382 thời gian: 21% đến 26%, xáo trộn 24% đến 25%.
- Đỉnh tuần ở nến tăng thứ 5, 8, 13, 21, 34, 55: 24% (xáo trộn 26%); đếm mọi nến 19% (21%); 12 đến 14 tuần 9% (11%).
- Nhịp lùi dài hơn nhịp tăng trước: 27% đến 29% sau 25% nhịp tăng nhanh nhất, 14% sau các nhịp khác (xáo trộn 45% đến 48% và 12% đến 14%). Gần các mốc thời gian của bài không hơn mốc bất kỳ.
- Kênh tạm: sau khi đóng cửa dưới đường giữa, 62% đến 64% số lần có đỉnh mới trước khi thủng đáy sóng 2; dưới biên dưới 52% đến 54%.
- Bài không khớp: 0,382 đo từ gốc sóng 1 là sóng 4 sâu, bài ghi là nông; 0,236 gần 1/4, bài ghi 1/8; bảo bỏ mốc 1,382 rồi coi đó là mốc chính. Vàng "luôn dừng ở 0,5": chưa đo.

## Bước 1: Kênh tạm trong Đếm sóng (`feat/elliott-bai-08-kenh-tam`, chỉ web)
- Khi điểm 3 là điểm cuối đã chọn, qua điểm 1, và sóng 2 chưa qua điểm đầu: vẽ nét đứt đường 1-3, đường song song qua điểm 2 và đường giữa, tới nến mới nhất. Hai chiều tăng, giảm như nhau.
- Dưới biểu đồ: giá của đường giữa và biên dưới ở nến mới nhất, ngày đầu tiên đóng cửa qua từng đường kể từ điểm 3, kèm số đo (chỉ sóng tăng đã đo). Không có nút Đặt cảnh báo vì mức đổi theo từng phiên.
- Có nến vượt điểm 3: chỉ nói dời kênh, không nêu mức. Chọn điểm 4 thì kênh hết.

## Bước 2: bảy quy tắc "Elliott, Bài 08" trong Kiểm chứng (`feat/elliott-bai-08-kiem-chung`, `mark_moments` trong `domain/elliott_marks.py`)
Đều là sự kiện. Đỉnh, đáy đảo chiều 10%; kênh nhịp chỉnh 5% như Bài 03. Không tính vào mức 5 quy tắc xấu riêng. Điểm % so với ngày thường, đã trừ VN-Index, giá đến 28/12/2026:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên |
|---|---|---|---|---|
| `ell_mark_138`: đóng cửa từ 1,382 lần nhịp lùi trên đáy | kém | 797 | +0,7 | +0,4 |
| `ell_mark_2`: như trên, 2 lần | kém | 630 | +1,1 | +0,4 |
| `ell_temp_mid`: đóng cửa dưới đường giữa kênh tạm | kém | 1.028 | +0,1 | −0,7 |
| `ell_temp_edge`: đóng cửa dưới biên dưới kênh tạm | kém | 950 | +0,3 | −0,4 |
| `ell_corr_out`: đóng cửa trên kênh nhịp chỉnh | hơn | 637 | −0,7 | −1,7 rõ |
| `ell_corr_back`: vượt kênh, trong 20 phiên giá thấp nhất về cách biên tối đa 1% rồi đóng cửa cao hơn phiên trước | hơn | 144 | −1,8 rõ | −4,1 rõ |
| `ell_fib_week`: tuần giảm ngay sau tuần tăng thứ 5, 8, 13, 21, 34, 55 | kém | 1.233 | −0,1 | −0,7 |

- **Hai quy tắc kênh nhịp chỉnh ngược với bài nhưng chưa chắc:** ở mức 7% (391 và 88 lần) và 10% (272 và 68 lần) đều không rõ, có lúc đổi dấu. `ell_corr_back` từ 7/2021 −5,4 (rõ), trước đó −2,7 (không rõ).
- Các quy tắc khác không rõ ở cả ba mức đảo chiều khi tính cả giai đoạn.
- `ell_corr_back` cần nến ngày; thiếu thì không nêu (`BY_CANDLE`). Sau khi merge, tính lại `data/rule-checks.json`.

## Bước 3: nhịp tăng nhanh trong Nhịp đang lùi (`feat/elliott-bai-08-tang-nhanh`, chỉ web)
- Bài: sóng tăng dốc trên 75° thì nhịp chỉnh chắc chắn dài hơn sóng tăng. Góc đổi theo cỡ biểu đồ, nên app tính mức tăng trung bình một phiên của nhịp tăng trước (theo giá đóng cửa), từ 2% là nhanh; một phần tư số nhịp tăng trên VN100 từ 1,89%.
- Đã đo (đảo chiều 10%): nhịp tăng nhanh 726 lần, 55% mất hết nhịp tăng; trong các lần còn lại 34% lùi lâu bằng hoặc hơn nhịp tăng (327 lần; trước 7/2021 36%, từ đó 32%). Nhịp chậm hơn 2.436 lần: 43% và 16% (1.377 lần). Nhịp tăng nhanh thường ngắn (giữa 7 phiên, so với 37), nên một phần khác biệt chỉ là do vậy; giá xáo trộn cũng cho như thế.
- Hiện trong dòng Đỉnh, đáy khi giá đang lùi sau nhịp tăng nhanh và chưa mất hết nhịp tăng. Số đo cố định, không nhắc, không vào Telegram.

# Bài 09: sóng điều chỉnh phức tạp (chủ sở hữu chọn cả ba bước ngày 29/12/2026, mỗi bước một nhánh)
Không làm: tự tìm W-X-Y, công thức thời gian của sóng B, nhắc mua theo tam giác, góc 80° đến 90°, giá mục tiêu tam giác.

## Đã đo (VN100 hiện nay từ 2016 đến 28/12/2026, đảo chiều 4%, 5%, 7%, 10%; so với giá đó xáo trộn theo khối 5 phiên)
- Nhịp chỉnh lùi dưới 1/3 và ngắn (bài: chưa xong, còn mở rộng): thủng đáy C trước khi có đỉnh mới 19% đến 21% ở 4%, 5%, 7% (31% ở 10%); lùi từ 1/3 là 30% đến 43%. Xáo trộn gần như vậy. Không thấy điều bài nói.
- Tam giác có khối lượng trung bình một phiên thấp nhất ở sóng E: 31% đến 35% (xáo trộn 24% đến 28%); giảm dần đủ A đến E 4% đến 7% (1% đến 2%). E thấp nhất hay không, tỷ lệ có đỉnh mới trước và giá sau đó không khác rõ.
- Tam giác ở nhịp chỉnh mở đầu từ một đáy mới (vị trí sóng 2) và ở nhịp khác, theo bốn mức: 1,9%; 2,1%; 2,5%; 3,3% và 2,3%; 2,5%; 1,9%; 2,3%. Luật "không ở sóng 2" là quy ước gọi tên.
- Thời gian B bằng 0,618; 1; 1,618 lần A cộng C (±10%): 6% đến 9%; mốc 0,8; 1,3; 2: 5% đến 8%.
- Bài tự mâu thuẫn: cấm tam giác ở sóng 2 nhưng có W-X-Y ở sóng 2 mà Y là tam giác.

## Bước 1: nối Đếm sóng với Đếm nhịp chỉnh (`feat/elliott-bai-09-noi-dem-song`, chỉ web)
- Trong Đếm sóng, có điểm 1 thì có nút "Xét sóng 2 trong Đếm nhịp chỉnh", có điểm 3 thì thêm nút cho sóng 4: chép hai đầu sóng trước (0-1 hoặc 2-3) làm điểm 0, 1 của Đếm nhịp chỉnh và chuyển sang bấm điểm A. Đang có nhịp chỉnh khác thì nút nói rõ là thay.
- Đếm nhịp chỉnh biết đang xét sóng nào khi hai điểm đầu trùng với Đếm sóng; không lưu thêm gì. Tam giác: sóng 2 thì báo phạm, sóng 4 thì báo bài cho phép, không biết thì nhắc như cũ.

## Bước 2: ba điều kiện và khối lượng từng sóng trong Đếm nhịp chỉnh (`feat/elliott-bai-09-hai-dong`, chỉ web)
- Có C, chưa lùi hết sóng trước: một dòng kết cấu, độ sâu (mốc 1/3 của bài), thời gian so với sóng trước (app chọn, bài không cho số). Nông và ngắn thì nêu bài coi là còn mở rộng, kèm số đo: thủng đáy trước khi có đỉnh mới 54/290 (19%), nhịp lùi từ 1/3 là 966/2.953 (33%), xáo trộn 20% và 31%. Sau sóng giảm chưa đo thì nói chưa đo.
- Tam giác đủ E: khối lượng trung bình một phiên của B đến E so với A, E có thấp nhất không. Thiếu khối lượng thì nói thiếu.

## Bước 3: hai quy tắc "Elliott, Bài 09" trong Kiểm chứng (`feat/elliott-bai-09-kiem-chung`, `balance_moments` trong `domain/elliott_balance.py`)
Đều là sự kiện, đỉnh, đáy đảo chiều 5% như Bài 03. Không tính vào mức 5 quy tắc xấu riêng. Điểm % so với ngày thường, đã trừ VN-Index, giá đến 28/12/2026:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên |
|---|---|---|---|---|
| `ell_shallow`: flat hoặc zigzag trong nhịp tăng, lùi dưới 1/3 và ngắn hơn nhịp tăng, vừa biết đáy C | kém | 218 | +0,4 | −0,5 |
| `ell_tri_least`: tam giác thu hẹp A đến E trong nhịp tăng, khối lượng trung bình thấp nhất ở E, vừa biết đáy E | hơn | 60 | −1,0 | −1,8 |

- Không quy tắc nào rõ ở 4%, 5%, 7%, 10%, tính cả giai đoạn hay tách trước, từ 7/2021 (`ell_tri_least` trước 7/2021 ở 7%, 10% có dưới 10 lần, quá ít để kết luận).
- `ell_tri_least` cần khối lượng; thiếu thì không nêu (`BY_CANDLE`). Sau khi merge, tính lại `data/rule-checks.json`.

# Bài 10: RSI và phân tích đa khung (chủ sở hữu chọn cả ba bước ngày 29/12/2026, mỗi bước một nhánh)
Không làm: tự gán nhãn sóng theo RSI, nhắc mua bán ở mốc 80, 20, dự báo RSI đáy theo từng mã, thêm công cụ phân kỳ (đã có ở RSI theo bài).

## Đã đo (VN100 hiện nay từ 2016 đến 28/12/2026, đảo chiều 7% / 10%; so với giá đó xáo trộn theo khối 5 phiên)
- Đủ 5 sóng đúng ba nguyên tắc: 168 / 89 lần. RSI cao nhất ở sóng 3: 62% / 65% (xáo trộn 66% / 62%). RSI sóng 3 tới 80: 42% / 66% (xáo trộn 47% / 58%).
- RSI quanh đáy sóng 2 và 4 lệch trung vị 10,4 / 7,8 điểm (xáo trộn 7,5 / 6,4); lệch trong 5 điểm 24% / 25%.
- Đỉnh sau khi vượt đỉnh sóng 1, có đỉnh mới trước khi thủng đáy sóng 2: RSI từ 80 là 76% / 81%, dưới 70 là 39% / 40%; tính riêng theo khoảng cách tới hai mức đã được 70% / 67% và 36% / 33%. Ngược ý "chưa tới 80 thì giá còn lên".
- Lấy RSI đáy trước đoán RSI đáy sau trong xu hướng tăng: sai 7,7 / 7,4 điểm; luôn đoán bằng trung vị chỉ sai 5,8 / 5,9.
- Bài gắn mốc 80/20 với Wilder; mốc gốc của Wilder là 70/30.

## Bước 1: RSI trong Đếm sóng (`feat/elliott-bai-10-rsi-dem-song`, chỉ web)
- Từ điểm 1: một dòng RSI ngày cao nhất trong sóng 1, 3, 5 (từ nến sau điểm đầu đến điểm cuối sóng) và thấp nhất trong 3 phiên quanh điểm 2, 4, theo chuỗi RSI của biểu đồ. Có điểm 3 thì so với mốc 80; có điểm 4 thì độ lệch giữa điểm 2 và 4; đủ 6 điểm thì RSI cao nhất ở sóng nào. Mỗi dòng kèm số đo.
- Chỉ là thông tin (`kind: "rsi"`, `state: "info"`), không tính là phạm nguyên tắc. Thiếu RSI ở một nến của sóng thì ghi thiếu. Đếm sóng giảm chỉ nêu số và nói chưa đo.

## Bước 2: ba quy tắc "Elliott, Bài 10" trong Kiểm chứng (`feat/elliott-bai-10-kiem-chung`, `momentum_moments` trong `domain/elliott_rsi.py`)
Đều là sự kiện, đỉnh, đáy đảo chiều 10%, chỉ cần giá đóng cửa. Không tính vào mức 5 quy tắc xấu riêng. Điểm % so với ngày thường, đã trừ VN-Index, giá đến 28/12/2026:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên |
|---|---|---|---|---|
| `ell_rsi_both`: lần đầu đóng cửa vượt đỉnh gần nhất đã biết, RSI cũng vượt RSI cao nhất trong 5 phiên quanh đỉnh đó | hơn | 691 | +1,9 (rõ) | +3,2 |
| `ell_rsi_alone`: như trên, RSI chưa vượt | kém | 609 | +1,2 (rõ, ngược bài) | +0,5 |
| `ell_rsi_fifth`: vừa biết đỉnh sóng 5 của 5 sóng tăng đúng ba nguyên tắc, RSI cao nhất sóng 5 thấp hơn sóng 3 | kém | 70 | −2,5 | −4,3 |

- RSI của đỉnh cũ chỉ đọc tới phiên biết đỉnh. Đảo chiều 5% và 7%: không quy tắc nào rõ. Từ 7/2021 ở 10%: `ell_rsi_both` +1,6 (rõ) và +1,0; `ell_rsi_alone` +0,5 và −1,0; `ell_rsi_fifth` −0,8 và −0,2.
- Sau khi merge, tính lại `data/rule-checks.json`.

## Bước 3: kho nến giờ và RSI 4 giờ (`feat/elliott-bai-10-nen-gio`, `market/hour_store.py`, `four_hours` trong `domain/rsi_zones.py`)
- Sau giờ đóng cửa, `trend-run` lưu nến 1 giờ của cổ phiếu trong danh sách, VN-Index, VN30 vào `data/hours/` (chi tiết ở spec 2026-10-25-xu-huong-design.md, mục Kho nến giờ), nên cột H4, H1 của bảng MACD, RSI theo khung (tab Tham khảo) có số trở lại.
- RSI theo bài: khi RSI ngày ở 40 đến dưới 60, thêm một dòng RSI 4 giờ đã lưu, dưới 40 hay chưa, bài nói gì, tính đến phiên nào. Vùng khác thì không hiện. Chưa đủ nến giờ thì nói thiếu.
- Chưa đo ý này của bài: ngày 29/12/2026 kho mới có 128 phiên. Dòng luôn ghi "Chưa đo" kèm số phiên đã lưu; không vào Kiểm chứng, không nhắc Telegram.

# Bài 11: mô hình 5-3 và kênh giá (chủ sở hữu chọn cả ba bước ngày 29/12/2026, theo thứ tự 1, 2, 3, mỗi bước một nhánh)
Không làm: giá mục tiêu sóng 5, tự đếm số sóng để gọi tên xu hướng (bài tự lệch: ví dụ "7 sóng" là 3+3+5 = 11, zigzag 5-3-5 có 13 sóng con), tỷ trọng 10–20% rồi mua tối đa, góc dốc 45–60°, thước thời gian Fibonacci, kênh nhân đôi (bài không nói rõ khi nào dùng mức nào).

## Đã đo (VN100 hiện nay từ 2016, đảo chiều 5% / 7% / 10%; so với giá đó xáo trộn theo khối 5 phiên)
- Đỉnh sóng 5 trên kênh 2-4 (0 là đường 2-4, 1 là đường song song qua đỉnh 3). "2 nông, 4 sâu": trung vị 0,84 / 0,85 / 0,80, ở quanh đường giữa (0,35 đến 0,65) 17% / 12% / 24% (xáo trộn 20% / 22% / 23%). "2 sâu, 4 nông": trung vị 0,71 / 0,77 / 1,01, ở quanh biên trên (0,85 đến 1,15) 14% / 16% / 22% (xáo trộn 13% / 17% / 18%). Kênh không đoán được nơi sóng 5 dừng.
- Đóng cửa dưới kênh 2-4 rồi vẫn có đỉnh mới trước khi thủng đáy 4: 39% / 42% / 43% (236 / 142 / 72 lần); tính theo khoảng cách tới hai mức đã được 37% / 39% / 36%; xáo trộn 43% / 46% / 44%.
- Khi đóng cửa qua đường giữa, biên kênh, đỉnh B, giá đã cao hơn đáy C trung vị 7,7% / 12,4% / 10,6% (đảo chiều 5%) và 10,3% / 16,4% / 14,2% (7%).
- Flat chạy đà, flat mở rộng (5%): cả 1.546 lần vượt B đều vượt trước (1.239) hoặc cùng ngày (307) với biên kênh, vì kênh dốc lên từ B. Thứ tự của bài (qua biên mua nhỏ, vượt B mua thêm) chỉ có ở zigzag.

## Bước 1: ba mốc trong Đếm nhịp chỉnh (`feat/elliott-bai-11-ba-moc`, chỉ web, `correctionLevels`, `correctionLines`)
- Đủ điểm C và khớp flat hoặc zigzag: kênh qua điểm 1 và B, song song qua A, kéo tới nến mới nhất; vẽ ba đường. Nêu đường giữa, biên kênh, đỉnh B: giá ở nến mới nhất khi còn chờ, ngày đóng cửa đầu tiên qua mốc khi đã có. Flat tiêu chuẩn chỉ có đỉnh B.
- Nút cảnh báo chỉ ở đỉnh B, vì hai đường kia đổi theo từng phiên. Đóng cửa qua điểm C thì nói nhịp chỉnh chưa xong ở C và bỏ nút.
- B đã qua điểm 1 thì nói rõ giá gặp B trước hoặc cùng lúc với biên. Luôn kèm số đo; chiều sau sóng giảm ghi chưa đo.

## Bước 2: kênh cuối 2-4 trong Đếm sóng (`feat/elliott-bai-11-kenh-cuoi`, chỉ web, `finalChannel`, `channelLines`)
- Từ điểm 4, khi cách đếm còn hợp với sóng đẩy (không cho sóng chéo hay cách đếm phạm nguyên tắc): đường qua điểm 2 và 4, đường song song qua điểm 3, đường giữa, kẻ tới nến mới nhất. Kênh tạm của Bài 08 chỉ có khi điểm 3 là điểm cuối, nên hai kênh không hiện cùng lúc.
- Nêu ngày đóng cửa đầu tiên dưới đường 2-4 kể từ điểm cuối đã chọn, kèm số đo: là lúc xem lại vị thế, không phải lý do để bán. Đường giữa và biên trên chỉ nêu giá, nói rõ không phải giá mục tiêu sóng 5.
- Có nến vượt điểm 5 thì sóng 5 còn chạy: nhắc chọn lại điểm 5, không đọc phiên nào từ nến đó. Không có nút cảnh báo vì đường đổi theo từng phiên. Đếm sóng giảm ghi chưa đo.

## Bước 3: bốn quy tắc "Elliott, Bài 11" trong Kiểm chứng (`feat/elliott-bai-11-kiem-chung`, `final_moments` trong `domain/elliott_channels.py`)
Đều là sự kiện, chỉ cần giá đóng cửa, chờ tối đa 120 phiên từ điểm cuối. Không tính vào mức 5 quy tắc xấu riêng. Điểm % so với ngày thường, đã trừ VN-Index, giá đến 28/12/2026; không quy tắc nào rõ:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên |
|---|---|---|---|---|
| `ell_base_lost`: sau 5 sóng tăng đúng ba nguyên tắc (đảo chiều 10%), đóng cửa dưới đường 2-4 trước khi có đỉnh mới | kém | 72 | −1,9 | −2,8 |
| `ell_corr_mid`: nhịp chỉnh (5%) đủ A-B-C, đóng cửa trên đường giữa kênh trước khi thủng C; bỏ flat tiêu chuẩn | hơn | 1.438 | +0,2 | +0,6 |
| `ell_corr_b`: như trên, đóng cửa trên đỉnh B; cả flat tiêu chuẩn | hơn | 1.519 | +0,2 | −0,2 |
| `ell_fall_count`: vừa biết đáy một nhịp giảm 10% có 5, 9, 13… sóng đảo chiều 4% | kém | 437 | −0,4 | +0,9 |

- Đảo chiều 7%: `ell_base_lost` 143 lần −1,0 và −5,7 (rõ ở 60 phiên), nhưng từ 7/2021 là −4,3, không rõ; ở 5% và 12% không rõ. Ba quy tắc kia không rõ ở mức nào.
- Mức 4% để đếm sóng của nhịp giảm do app chọn. Bài gọi 7, 11, 15 sóng là điều chỉnh, 5, 9, 13 là đẩy, mà zigzag 5-3-5 của chính bài có 13 sóng con.
- Sau khi merge, tính lại `data/rule-checks.json`.

# Bài 12: MACD và Stochastic (chủ sở hữu chọn cả ba bước ngày 29/12/2026, theo thứ tự 1, 2, 3, mỗi bước một nhánh)
Đã có từ trước: bốn trạng thái MACD, cắt lên lại ở vùng dương (`macd_ambush`), phân kỳ MACD, RSI kèm mốc Confirm. Không làm: vẽ Stochastic hay nhắc mua ở mức 20, cảnh báo slingshot, dùng slingshot để loại một cách đếm sóng, chấm góc phân kỳ (bài không cho số).

## Đã đo (VN100 hiện nay từ 2016 đến 28/12/2026)
- "MACD tuần vừa cắt lên thì khung ngày bắt buộc phải chỉnh": sau 1.740 lần cắt lên, 43,6% lùi từ 3% trong 10 phiên; các tuần khác 44,3%. RSI ngày từ 70 ở 21% số lần đó (tuần khác 7,4%), và khi đã từ 70 thì lùi từ 3% cũng chỉ 42,7% (tuần khác 44,3%).
- Slingshot giữa đáy 2 và 4 làm tiền đề cho phân kỳ đỉnh 3 và 5 (đảo chiều 5%, 319 lần đủ 5 sóng): có slingshot 64%, không có 46%; giá xáo trộn ngẫu nhiên 72% và 42%, nên là hệ quả của cách tính. Ở 10%: 58% và 69%, ngược bài.
- Đã thử khoảng 45 biến thể, nên vài kết quả rõ có thể do may rủi.

## Bước 1: bảy quy tắc "Elliott, Bài 12" trong Kiểm chứng (`feat/elliott-bai-12-kiem-chung`, `oscillator_moments` trong `domain/elliott_macd.py`)
Đều là sự kiện, đỉnh, đáy và đi ngang theo mức đảo chiều 5%. Không tính vào mức 5 quy tắc xấu riêng. Điểm % so với ngày thường, đã trừ VN-Index:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên |
|---|---|---|---|---|
| `ell_macd_lost`: MACD cắt xuống Signal khi đang âm | kém | 1.998 | −0,9 (rõ) | −1,3 |
| `ell_macd_tired`: đỉnh, đáy còn tăng mà MACD dưới Signal, đi xuống hai phiên liền | kém | 4.899 | −0,5 (rõ) | −1,2 (rõ) |
| `ell_sling_up`: đáy cao hơn, Histogram sâu hơn | hơn | 924 | +0,7 | −0,1 |
| `ell_sling_down`: đỉnh thấp hơn, Histogram cao hơn | kém | 756 | −0,4 | −0,9 |
| `ell_hist_low`: đáy thấp hơn hoặc bằng, Histogram cạn hơn | hơn | 940 | −0,1 | +0,7 |
| `ell_sto_low`: đi ngang, Stochastic xuống tới 20 | hơn | 2.171 | −0,5 | −1,2 (rõ, ngược bài) |
| `ell_sto_high`: đi ngang, Stochastic lên tới 80 | kém | 2.236 | +0,2 | −0,2 |

- Từ 7/2021: `ell_macd_lost` −0,6 và −0,4, không rõ; `ell_macd_tired` −0,8 và −2,2, đều rõ.
- `ell_macd_tired` ở đảo chiều 7%: −0,6 và −1,0, đều rõ; ở 10%: −0,5 và −0,9, không rõ. Sau khi merge, tính lại `data/rule-checks.json`.

## Bước 2: xu hướng tăng suy yếu trong MACD theo bài (`feat/elliott-bai-12-suy-yeu`, `tired_since` trong `domain/elliott_macd.py`, `tired` của `GET /internal/trend/macd/{mã}`)
- Dòng riêng dưới MACD theo bài, thấy ngay không cần mở, chỉ khi ở phiên đã xong gần nhất đỉnh, đáy còn tăng (đảo chiều 5%) mà MACD ngày dưới Signal và đi xuống hai phiên liền. Nêu ngày bắt đầu, bài nói gì, kết quả đo mới nhất của `ell_macd_tired` ở 20 và 60 phiên, và "lúc xem lại, không phải lệnh bán".
- Chỉ số cũng có dòng này nhưng không có số đo, vì quy tắc chỉ đo trên cổ phiếu. Không nhắc Telegram.

## Bước 3: số đo cạnh hai lời khuyên (`feat/elliott-bai-12-loi-khuyen`, trong phần mở ra của MACD theo bài)
- Khung ngày đang "tăng rất mạnh": bài coi cắt lên ở vùng dương là điểm mua tốt nhất; kèm kết quả đo mới nhất của `macd_ambush` (`ambush` của route, chỉ cổ phiếu). Phần Số đo thêm mọi lần cắt lên trên đường 0: 3.068 lần, −0,2 và −0,7; trước 7/2021 +1,0 (rõ) và +0,4, từ đó −1,5 và −2,1 (rõ ở 60 phiên).
- MACD tuần đang trên Signal: bài nói vừa cắt lên thì khung ngày phải chỉnh; số đo cố định ở mục Đã đo của Bài 12.

# Bài 13: nhịp chỉnh phức tạp và thước Fibonacci (chủ sở hữu chọn cả bốn bước ngày 30/12/2026, mỗi bước một nhánh)
Mục đích: bắt sớm cách đếm sai và không chờ một mức giá hay một sóng C không chắc đến. Không phải tín hiệu mua bán.
Không làm: vùng chồng Fibonacci làm giá mục tiêu, tự hạ cấp độ sóng, tự đếm sóng con, nhắc mua ở "sóng 3 của sóng 3", ngoại lệ hoán đổi khi sóng 1 = 3 = 5 (43 lần sóng 2 và 4 gần nhau cả hai mặt, không lần nào có ba sóng dài gần bằng nhau).

## Các cách đã xét
- **Đã chọn (B):** cả bốn bước. A là bỏ bước 3, C là chỉ bước 1 và 2; hai cách đó gọn hơn, số đo cũng cho thấy bước 3 ít lợi ích, nhưng chủ sở hữu muốn đủ phần của bài.

## Đã đo (VN100 hiện nay từ 2016 đến 29/12/2026, đảo chiều 5% / 7% / 10%; so với giá đó xáo trộn theo khối 5 phiên)
- Sóng 2 nông (tới 0,5) thì sóng 4 sâu (từ 0,618): 7% / 12% / 10% (234, 139, 63 lần), xáo trộn 8% / 11% / 8%. Sóng 2 sâu (từ 0,618) thì sóng 4 nông (tới 0,382): 43% / 46% / 46%; sau sóng 2 nông cũng 54% / 40% / 49%. Chỉ tính các lần sóng 4 không vào vùng giá sóng 1.
- Sóng 2 nông: cả vùng 0,618 đến 0,786 của sóng 3 nằm trong vùng giá sóng 1 ở 62% / 61% / 68% số lần. Bài tự mâu thuẫn với nguyên tắc sóng 4.
- Sóng 2 ngắn hơn sóng 1 thì sóng 4 lâu hơn sóng 2: 52% / 48% / 49% (xáo trộn 58% / 62% / 62%). Sóng 2 không ngắn hơn thì sóng 4 nhanh hơn: 59% / 55% / 46%.
- Nhịp rơi đầu có 5 sóng con (7% và 10%, sóng con bằng 0,3; 0,4; 0,5 mức đó): 53% đến 68% có đỉnh mới mà không đóng cửa dưới đáy A, tính theo khoảng cách tới hai mức đã được 50% đến 61%, xáo trộn 57% đến 66%. Bài nói bắt buộc còn sóng B và C.
- Nhịp cuối 3 hay 5 sóng con: tỷ lệ có đỉnh mới và giá sau đó không khác rõ. Đổi mức sóng con giữa ba mức trên thì 64% / 71% / 76% số nhãn 3 hoặc 5 bị đổi.
- Đáy C cách vùng có từ hai loại thước trùng nhau tối đa 1%: 30% / 21% / 13%, dời mốc 30% đến 32% / 20% đến 23% / 13% đến 14%. Chạm vùng đó rồi bật lên trước: 54% / 57% / 58%, dời mốc 51% đến 55% / 56% đến 61% / 53% đến 58%.
- Ví dụ của bài (giá đóng cửa): DXG từ 03/2020 khớp, sóng 2 lùi 79%, sóng 4 lùi 28%. VN-Index đếm từ đáy 02/2009: sóng 2 lùi 74%, không nông; từ đỉnh 04/2018 tới đáy 01/2019 lùi 38% sóng 3, tới 03/2020 là 63%.
- Bài không khớp: 5.1 nói sóng A có 3 sóng con chỉ còn Flat hoặc W-X-Y, nhưng 2.3 cho cả tam giác; thước Reverse chỉ bật 1,272; 1,382; 2; 3 mà ví dụ DXG đọc mốc 2,618.

## Bước 1: sóng 4 suy từ sóng 2 trong Đếm sóng (`feat/elliott-bai-13-song-4`, chỉ web, `fourthGuess`)
- Khi điểm 3 là điểm cuối đã chọn, qua điểm 1, chưa có nến vượt điểm 3 và sóng 2 chưa qua điểm đầu (như Kênh tạm): nêu sóng 2 nông hay sâu, vùng giá sóng 4 theo bảng của bài, và nhanh hay lâu. Sóng 2 lùi giữa 0,5 và 0,618 thì nói không suy ra được.
- Vùng đó nằm một phần hay cả trong vùng giá sóng 1 thì nói rõ là phạm nguyên tắc sóng 4. Luôn kèm số đo; sóng giảm ghi chưa đo. Không có nút cảnh báo ở vùng này vì số đo không ủng hộ.

## Bước 2: số sóng con trong Đếm nhịp chỉnh (`feat/elliott-bai-13-song-con`, chỉ web, `innerChecks`, `useInnerCount`)
- Có điểm A thì hỏi sóng A có 3 hay 5 sóng con; có đúng tới điểm C thì hỏi thêm nhịp cuối. Chủ sở hữu tự đếm và bấm, bấm lần nữa là bỏ. App không đếm hộ, vì nhãn đổi theo cỡ sóng con.
- A có 3 sóng con: loại zigzag, còn flat, W-X-Y hoặc tam giác. A có 5: chỉ còn zigzag. Nhịp cuối 5: A-B-C; 3 cùng với A 3: W-X-Y. A 5 mà nhịp cuối 3: không khớp loại nào, có thể nhịp cuối chưa xong. Trái với tên theo giá thì ghi "Phạm".
- A có 5 sóng con và chưa có điểm C thì nêu câu "bắt buộc còn sóng B và C" của bài kèm số đo; sau sóng giảm ghi chưa đo.
- Nhớ trên trình duyệt (`trend-correction-inner`) theo ngày hai đầu của sóng, nên dời điểm thì phải chọn lại.

## Bước 3: hoán đổi về kết cấu trong Đếm sóng (`feat/elliott-bai-13-ket-cau`, chỉ web, `structuresOf`, `swapWave`, `structureCheck`)
- Tên kết cấu của sóng 2 và 4 lấy từ Đếm nhịp chỉnh (hai điểm đầu trùng với Đếm sóng): zigzag, flat (gộp các kiểu flat), tam giác, hoặc W-X-Y khi chủ sở hữu chọn 3 sóng con cho cả sóng A và nhịp cuối. Số sóng con trái với tên theo giá thì không có tên.
- Bấm sang sóng kia thì nhịp chỉnh đang đếm được giữ lại (`trend-correction-aside` trên trình duyệt) và hiện lại khi bấm nút của nó. Điểm của Đếm sóng đã dời thì bản giữ lại không dùng nữa.
- Có điểm 4, còn có thể là sóng đẩy: trùng kiểu ghi "Khác bài" (không ghi "Phạm", như Bài 05), khác kiểu ghi "Đúng", mới biết một sóng thì ghi "Chờ". Khi mới có điểm 3, dòng Sóng 4 theo bài nêu các kiểu còn lại: sau zigzag là flat, tam giác, W-X-Y; sau flat là zigzag hoặc tam giác (ví dụ MBB).
- Số đo nêu trong chú thích lấy theo `ell_same_shape` ở Bước 4.

## Bước 4: ba quy tắc "Elliott, Bài 13" trong Kiểm chứng (`feat/elliott-bai-13-kiem-chung`, `shape_moments` trong `domain/elliott_shapes.py`)
Đều là sự kiện, chỉ cần giá đóng cửa. Không tính vào mức 5 quy tắc xấu riêng. Điểm % so với ngày thường, đã trừ VN-Index, giá đến 29/12/2026; không quy tắc nào rõ:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên |
|---|---|---|---|---|
| `ell_cut5`: đủ 5 sóng, đỉnh 5 không vượt đỉnh 3 (đảo chiều 5%) | kém | 109 | −0,6 | −3,3 |
| `ell_first_five`: nhịp giảm đầu có 5 sóng con (10%, sóng con 4%) | kém | 148 | −0,4 | +0,1 |
| `ell_same_shape`: hai nhịp chỉnh nối nhau cùng kiểu (5%) | hơn | 481 | −0,6 | +0,1 |

- `ell_cut5` ở 7% −2,2 và −3,9, ở 10% +3,5 và +2,5 (36 lần), đều không rõ. `ell_first_five` ở năm cỡ sóng khác nhau đều không rõ.
- `ell_same_shape` ở 7% −1,0 và −1,2; ở 10% −0,7 và −3,6 (rõ, ngược bài); từ 7/2021 rõ duy nhất là −1,7 sau 20 phiên ở 7%, cũng ngược bài. Chỗ rõ đổi khi dời mốc chia khoảng 60 phiên và cả bước này đã thử 44 phép so, nên chỉ kết luận là không thấy hơn ngày thường như bài nói.
- Cặp nhịp chỉnh nối nhau cùng kiểu: 78% / 81% / 80% ở 5% / 7% / 10% (694, 434, 260 cặp), hầu hết là flat; hai zigzag liền nhau chỉ 15, 10 và 6 cặp.
- `ell_first_five` gần trùng `ell_fall_count` của Bài 11; giữ riêng vì bài này nói về nhịp giảm đầu, đúng 5 sóng và chưa lùi hết nhịp tăng.
- Sau khi merge, tính lại `data/rule-checks.json`.

# Bài 14: kênh Donchian và Williams %R (chủ sở hữu chọn cả ba bước ngày 30/12/2026, mỗi bước một nhánh)
Mục đích: biết một lần vượt cạnh kênh có đứng được không, và không mua mạnh tay hơn chỉ vì nhiều chỉ báo cùng thuận. Không phải tín hiệu mua bán.
Không làm: vẽ Williams %R hay Stochastic (trùng với kênh đang có), nhắc mua khi phá kênh hay khi đủ bốn bước, thêm phần dừng lỗ (Điểm dừng lỗ đã dùng đáy thật như bài dạy).

## Các cách đã xét
- **Đã chọn:** cả ba bước. Hai cách kia là chỉ bước 1 và 2 (phần nhìn thấy khi xem mã) hoặc chỉ bước 3 (phần đo).

## Đã đo (VN100 hiện nay từ 2016 đến 29/12/2026, đã trừ VN-Index, điểm % so với ngày thường)
- Williams %R và Stochastic %K cùng số phiên, chưa làm mượt, chỉ lệch nhau đúng 100: "lấy đỉnh làm gốc" không cho tín hiệu khác. %R(20) trên −50 trùng với đóng cửa trên đường giữa Donchian 20 ở cả 231.278 phiên.
- Vượt đường giữa: 66% chạm cạnh trên trước cạnh dưới (12.101 lần); nến xáo trộn theo khối 5 phiên cũng 66%.
- Phân kỳ âm Stochastic (14, 3; đảo chiều 5%) đã đóng cửa dưới đáy giữa: 624 lần, 0,0 và +0,1; đóng cửa dưới đáy giữa mà không phân kỳ: −0,4 và −0,5; đều không rõ.
- RSI tuần từ 70 khi vượt cạnh trên: 58% quay lại dưới cạnh cũ trong 10 phiên, còn lại 60%. Bài nói khung lớn quá mua thì dễ phá vỡ hỏng.
- Đã so khoảng 100 phép, nên vài kết quả rõ có thể do may rủi.

## Bước 1: sau khi vượt cạnh kênh, khung Ngày của Kênh Donchian (`feat/elliott-bai-14-vuot-canh`, `break_now`, `levels` trong `domain/donchian.py`, `break`, `level` của `GET /internal/trend/donchian/{mã}?frame=1D`)
- Lần vượt là phiên đóng cửa qua cạnh của 20 phiên trước mà 20 phiên trước nó chưa có phiên nào qua cùng phía; chỉ nêu lần mới nhất trong 20 phiên gần nhất. Nêu ngày, mức, thân nến, cạnh đã nằm ngang bao lâu, ngày đầu tiên đóng cửa lại phía bên kia và nay ở phía nào.
- Bài không cho số: "nằm ngang" là từ 10 phiên, "thân lớn" là từ 1,5 lần thân trung bình 20 phiên trước và cùng chiều vượt. Cạnh đang nằm ngang từ 10 phiên thì nêu riêng một câu.
- Số đo chỉ cho cổ phiếu; khung Tuần có số đo riêng ở mục dưới. Đóng cửa trở lại phía bên kia mức cũ trong 10 phiên, và chênh lệch sau 20, 60 phiên:

| Lần vượt | Quay lại | 20 phiên | 60 phiên |
|---|---|---|---|
| Cạnh trên, mọi lần | 61% (2.632) | −0,4 | −0,6 |
| như trên, thân lớn | 57% (1.824) | −0,1 | −1,1 (rõ, ngược bài) |
| như trên, thân không lớn | 71% (808) | −0,1 | +0,7 |
| như trên, thân lớn và cạnh nằm ngang | 54% (318) | −1,3 | −1,8 |
| Cạnh dưới, mọi lần | 63% (2.582) | −1,0 (rõ) | −0,7 |
| như trên, thân lớn | 61% (1.812) | −0,6 | −0,1 |
| như trên, thân không lớn | 69% (770) | −1,4 (rõ) | −1,6 (rõ) |
| như trên, cạnh nằm ngang | 59% (364) | −1,0 | −1,3 |

- Từ 7/2021, thân lớn vượt cạnh trên nằm ngang: −2,1 và −3,6, đều rõ, ngược bài.
- Thân lớn ít quay lại hơn một phần vì đóng cửa xa cạnh hơn: khi cùng cách cạnh dưới 1% thì hai nhóm gần bằng nhau (75% và 77%; 68% và 72%), từ 1,8% trở lên vẫn kém nhau 13 đến 14 điểm (48% và 61%; 38% và 52%).

### Khung Tuần (chủ sở hữu chọn 30/12/2026, `feat/donchian-tuan-vuot-canh`)
- Như khung Ngày nhưng tính bằng tuần đã xong: lần đầu trong 20 tuần, giá mở của tuần là giá mở phiên đầu tuần, tuần gọi theo thứ Hai. "Nằm ngang" là từ 4 tuần (`FLAT` trên web), thân lớn vẫn từ 1,5 lần. Không thêm quy tắc, không nhắc.
- Quay lại trong 10 tuần; điểm % so với ngày thường, đã trừ VN-Index, VN100 từ 2016 đến 29/12/2026:

| Lần vượt | Quay lại | 20 phiên | 60 phiên |
|---|---|---|---|
| Cạnh trên, mọi lần (560) | 62% | +0,6 | +1,8 |
| như trên, thân lớn (398) | 57% | +1,0 | +3,3 |
| như trên, thân không lớn (162) | 72% | −1,2 | −0,7 |
| như trên, thân lớn và nằm ngang từ 4 tuần (177) | 55% | +2,5 (rõ) | +6,1 (rõ) |
| như trên, thân lớn và nằm ngang từ 10 tuần (59) | 47% | +2,8 | +5,8 |
| Cạnh dưới, mọi lần (484) | 70% | +0,7 | −1,3 |

- Dòng rõ không chắc: mức 4 tuần là một trong 12 mức đã thử; dời mốc chia đợt 10 cách thì rõ ở 4 cách (20 phiên) và 6 cách (60 phiên); từ 7/2021 hơn 3,2 và 3,6, không rõ; khi kênh không hẹp thì không rõ;
  so với cạnh đang dịch, cùng thân lớn, hơn 3,5 và 6,6, không rõ. Vì vậy không thành quy tắc.
- Cạnh dưới từ 7/2021: +2,3 sau 20 phiên, rõ, ngược bài. Nến tuần xáo trộn theo khối 5 tuần quay lại 60% ở cạnh trên, 69% ở cạnh dưới.

## Bước 2: "Nhiều xác nhận, một bằng chứng" (`feat/elliott-bai-14-mot-bang-chung`, chỉ web, `components/one-evidence.tsx`)
- Một ghi chú cố định, gập lại trong Dấu hiệu đã đo của Kiểm tra trước khi mua, và nằm trong chú thích Kênh Donchian khung Ngày của cổ phiếu. Không chấm điểm, không chặn lệnh.
- Tại 2.641 phiên vượt cạnh trên (định nghĩa ở Bước 1), so với ngày bất kỳ: %R(20) trên mức giữa 100% (ngày bất kỳ 53%), %R(5) 99,9% (51%), MACD trên Signal 97,8% (51%), Stochastic dài (13, 8) đi lên 94,3% (49%), cả bốn 92,2%. MACD trên 0: 74,4%.
- Kết quả của đủ bốn bước lấy theo `ell_four_steps` ở Bước 3.

## Bước 3: bốn quy tắc "Elliott, Bài 14" trong Kiểm chứng (`feat/elliott-bai-14-kiem-chung`, `break_moments` trong `domain/elliott_breaks.py`)
Đều là sự kiện, cần giá cao, thấp (đủ bốn bước cần cả giá mở); thiếu nến thì không nêu. Không tính vào mức 5 quy tắc xấu riêng. Điểm % so với ngày thường, đã trừ VN-Index, giá đến 29/12/2026:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên |
|---|---|---|---|---|
| `ell_four_steps`: thân lớn vượt cạnh trên nằm ngang, đủ Williams %R, MACD, Stochastic | hơn | 163 | −1,2 | −1,7 |
| `ell_wr_middle`: Williams %R(20) lên trên 50 lần đầu trong 20 phiên | hơn | 1.432 | −0,6 | −1,6 (rõ, ngược bài) |
| `ell_sto_phase`: Stochastic ngắn cắt lên, đồng pha với MACD và Stochastic dài | hơn | 5.119 | +0,2 | +0,2 |
| `ell_flat_lost`: đóng cửa dưới cạnh dưới nằm ngang | kém | 363 | −1,0 | −1,3 |

- Từ 7/2021: `ell_four_steps` −1,7 và −4,7 (104 lần, rõ ở 60 phiên, ngược bài); `ell_wr_middle` −0,2 và −0,1; `ell_sto_phase` −0,3 và −1,3; `ell_flat_lost` −1,5 và −2,4; ba quy tắc sau đều không rõ.
- Bài viết Stochastic dài "8, 13", ngắn "3, 7, 5" mà không nói số nào là số phiên: app dùng dài 13 phiên làm mượt 8, ngắn 7 phiên làm mượt 3, đường tín hiệu 5. Dài 21 làm mượt 13 và ngắn 5 làm mượt 3, đường tín hiệu vẫn 5: +0,1 và 0,0, cũng không rõ.
- Bản đề xuất ghi thủng cạnh dưới nằm ngang là rõ (530 lần): lúc đó lần vượt được đếm cách lần trước từ 20 phiên. Theo định nghĩa ở Bước 1, chỉ đếm khi 20 phiên trước chưa có phiên nào qua, thì không còn rõ.
- Sau khi merge, tính lại `data/rule-checks.json`.

# Bài 15: thực hành sóng mở rộng và kênh (chủ sở hữu chọn cả ba bước ngày 30/12/2026, mỗi bước một nhánh)
Mục đích: không mua mạnh tay vì "điểm mua vàng" khi số đo gần đây xấu, biết số mã làm rủi ro đổi bao nhiêu, và gán đúng cấp độ cho nhịp chỉnh đang đếm. Không phải tín hiệu mua bán.
Không làm: vẽ kênh cơ bản, kênh nhân 1,5 đến 1,618, kênh lùi đỉnh để đoán đáy; 1,618 làm giá mục tiêu; nhắc mua khi có điểm mua vàng.

## Các cách đã xét
- **Đã chọn:** cả ba bước. Tôi khuyên chỉ bước 1 và 2, vì bước 3 không dự báo được giá; chủ sở hữu muốn đủ phần của bài.

## Đã đo (VN100 hiện nay từ 2016 đến 29/12/2026, đảo chiều 5% / 7% / 10%; so với giá đó xáo trộn theo khối 5 phiên)
- Đóng cửa vượt kênh cơ bản (đáy 0, đáy 2, song song qua đỉnh 1) rồi sóng 3 từ 1,618 lần sóng 1: 48% / 45% / 50% (742, 491, 266 lần), xáo trộn 44% / 44% / 45%. Bài ghi 100%.
- Đáy sóng 4 ở đường giữa kênh cơ bản (±0,15): 12% / 12% / 10%, mốc dời 0,25: 14% / 11% / 12% và 9% / 13% / 7%.
- Sóng C qua biên kênh hiệu chỉnh (từ 1,15; 174, 101, 61 lần) dừng ở 1,5 (±0,1): 24% / 25% / 26%, xáo trộn 18% / 18% / 22%; ở 1,618: 14% / 18% / 18%, xáo trộn 17% / 14% / 19%.
- Kênh lùi đỉnh: 43, 25, 13 lần, đáy C ở biên 28% / 36% / 15%, xáo trộn 24% / 35% / 34%.
- Sóng 5 qua 1,272 lần quãng 0 đến 3 rồi tới 1,618 trước khi thủng đỉnh 3: 84% / 82% / 87%; theo khoảng cách đã được 81% / 79% / 78%, xáo trộn 83% / 84% / 81%.

## Bước 1: điểm mua vàng (`feat/elliott-bai-15-diem-mua-vang`, `golden`, `gold_now` trong `domain/elliott_frames.py`, `gold` của `GET /internal/trend/macd/{mã}`)
- Khung tháng tăng: MACD của tháng đã xong dương hoặc trên Signal; khung tuần tăng: MACD của tuần đã xong trên Signal; ngày: phiên MACD cắt lên Signal.
- Dòng riêng dưới MACD theo bài, thấy ngay không cần mở, từ phiên cắt lên tới khi MACD ngày hết ở trên Signal. Kèm số đo hai giai đoạn và "Không phải lý do để mua". Chỉ số không có số đo. Không nhắc Telegram.
- Quy tắc `ell_gold` trong Kiểm chứng, là sự kiện, chỉ cần giá đóng cửa. Không tính vào mức 5 quy tắc xấu riêng. Điểm % so với ngày thường, đã trừ VN-Index:

| Giai đoạn | Lần | 20 phiên | 60 phiên |
|---|---|---|---|
| Từ 2016 | 1.918 | −0,5 | −0,4 |
| Trước 7/2021 | 540 | +2,5 (rõ) | +2,4 (rõ) |
| Từ 7/2021 | 1.378 | −2,0 (rõ, ngược bài) | −2,2 (rõ, ngược bài) |

- Sau 20 phiên theo năm: 2019 +1,5; 2020 +2,2; 2021 +1,0; 2022 −5,4; 2023 −2,0 (rõ); 2024 −0,7; 2025 −1,0; 2026 −1,6.
- Năm cách hiểu khác (tháng phải dương, dương và trên Signal, cả ba khung dương, sau nhịp lùi từ 5%, lần đầu trong 20 phiên): từ 7/2021 đều âm và rõ ở ít nhất một mốc.
- Sau khi merge, tính lại `data/rule-checks.json`.

## Bước 2: số mã và rủi ro trong Cấu trúc danh mục (`feat/elliott-bai-15-so-ma`, chỉ web)
- Xem [2026-12-26-cau-truc-danh-muc-design.md](2026-12-26-cau-truc-danh-muc-design.md).

## Bước 3: cấp độ của nhịp chỉnh trong Đếm nhịp chỉnh (`feat/elliott-bai-15-cap-do`, chỉ web, `degreeCheck`)
- Từ điểm C: số phiên, số tuần (chia 5) từ điểm 1 tới điểm cuối và số lần MACD ngày cắt Signal trong đó. Từ 25 phiên và từ 2 lần cắt là cấp tuần; dưới cả hai là cấp ngày; còn lại nói hai dấu hiệu không cùng chiều. Thiếu MACD thì nói thiếu.
- Cấp ngày mà nhịp đang là sóng 2 hoặc 4 trong Đếm sóng: nhắc rằng theo bài đây có thể là nhịp chỉnh con bên trong sóng đẩy. Không ghi "Phạm", không đổi nhãn hộ.
- Đã đo (nhịp chỉnh trong nhịp tăng, MACD tính tới đáy C, đảo chiều 5% / 7% / 10%): từ 25 phiên có từ 2 lần cắt 49% / 56% / 66%; dưới 15 phiên 2%; hai dấu hiệu không cùng chiều 5% / 9% / 13%. Bản đề xuất ghi 94% và 41% vì đếm tới lúc đáy được xác nhận, muộn hơn điểm C.
- Nhịp cấp tuần rồi tới nhịp nhỏ hơn (dưới 15 phiên, tối đa 2 lần cắt tới lúc xác nhận): 18 / 27 / 33 lần, −1,4 / −1,7 / −0,8 sau 20 phiên và −1,0 / −1,5 / −3,6 sau 60 phiên, không rõ.

# Bài 16: Cường độ Xu hướng và Hỗ trợ Kháng cự Trung bình (chủ sở hữu chọn cả ba bước ngày 30/12/2026, mỗi bước một nhánh)
Mục đích: biết lời khuyên nào của bài đứng được trên số đo, không nhầm nhịp hồi ngắn với đảo chiều, và không bỏ một lần vượt kênh chỉ vì RSI hay Stochastic cao. Không phải tín hiệu mua bán.
Không làm: nhắc mua khi "phá vỡ hoàn hảo" (số đo ngược); chấm điểm cường độ ba khung; ghi xác suất 90%; Williams %R 20 cắt 50 (trùng đường giữa Donchian).

## Các cách đã xét
- **Đã chọn:** cả ba bước. Tôi khuyên bước 1 và 2; bước 3 có ích khi đang theo quy tắc "quá mua thì bỏ qua" của bài.

## Đã đo (VN100 hiện nay từ 2016 đến 29/12/2026, điểm % so với ngày thường, đã trừ VN-Index)
- Mua đuổi 3.471 lần: 92% có EMA6, MA10 cùng lên trên MA30 trong 40 phiên; trong số đó 71% phải trả giá cao hơn, mức giữa cao hơn 1,6%. So thẳng với mua đuổi: +0,4 và −0,1, không rõ. Chờ thêm nhịp thử lại: −0,3 và −0,1, không rõ.
- Đóng cửa lại dưới cạnh trong 10 phiên sau khi vượt cạnh trên: Stochastic tuần trên 80 là 53% (317), còn lại 63% (2.315); Stochastic ngày trên 80 là 62%, còn lại 61%; 10 phiên trước giằng co 64%, đi thẳng 60%.
- Vượt kênh tuần rồi lùi từ 3% trong 10 phiên: RSI ngày từ 70 là 54% (352), dưới 70 là 61% (209); Stochastic ngày trên 80 là 57%, còn lại 56%; phiên bất kỳ 58%.
- RSI trên 80 rồi sóng sau nhỏ hơn sóng trước: 85% đến 89%, nhưng so với sóng trước cùng cỡ thì sóng sau không nhỏ hơn, và vượt đỉnh cũ 62% đến 63%.
- Nhịp chỉnh trong nhịp tăng rồi xếp đủ lớp: về đỉnh cũ trước khi thủng đáy 65% / 66% / 65% (đảo chiều 5% / 7% / 10%), theo khoảng cách đã được 62% đến 63%. Bài ghi 90%.
- Nhịp hồi trong lớp giảm: 42% chạm MA30, 55% chỉ chạm EMA6, MA10, 3% chưa chạm đường nào.
- Đã so hàng chục cặp, nên vài kết quả rõ có thể do may rủi.

## Bước 1: bảy quy tắc "Elliott, Bài 16" (`feat/elliott-bai-16-quy-tac`, `domain/elliott_strength.py`, `bounces` trong `domain/pullback.py`)
- Đều là sự kiện, không tính vào mức 5 quy tắc xấu riêng. Chỉ `ell_chase` không cần nến.

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Từ 7/2021 |
|---|---|---|---|---|---|
| `ell_chase` mua đuổi | kém | 3.496 | 0,0 | +0,2 | −0,3 / −0,5 |
| `ell_chase_cross` chờ cắt | hơn | 2.621 | +0,3 | −0,1 | +0,5 / +0,4 |
| `ell_three_steps` đủ ba bước | hơn | 966 | −1,1 rõ, ngược | −1,8 rõ, ngược | −1,2 rõ, ngược / −2,1 |
| `ell_hot_week` vượt kênh ngày, tuần quá mua | kém | 316 | +0,3 | +0,4 | −0,7 / −2,0 |
| `ell_hot_day` vượt kênh tuần, ngày quá mua | kém | 270 | +1,1 | +3,2 rõ, ngược | +1,2 / +2,9 |
| `ell_bounce_near` hồi chạm EMA6, MA10 rồi đỏ | kém | 4.721 | −1,1 rõ | −1,1 rõ | −0,6 / 0,0 |
| `ell_bounce_base` hồi chạm MA30 rồi đỏ | kém | 3.672 | −0,4 rõ | −0,3 | −0,3 / −0,2 |

- Nhịp hồi ngắn so với nến đỏ bất kỳ khi đang xếp lớp giảm chỉ kém thêm 0,2 đến 0,7 sau 20 phiên, rõ ở 3/10 cách chia đợt: phần lớn là do xu hướng giảm sẵn có.
- Sau khi merge, tính lại `data/rule-checks.json`.

## Bước 2: dòng Nhịp hồi trên biểu đồ ngày (`feat/elliott-bai-16-nhip-hoi`, `bounce` của `GET /internal/trend/pullback/{mã}`, `components/bounce-line.tsx`)
- Là Nhịp chỉnh lật ngược: từ nến Heiken Ashi xanh đầu tiên sau một nến đỏ có EMA6 < MA10 < MA30, hết ở nến đỏ kế tiếp; độ cao theo giá cao nhất trong nhịp, kể cả râu.
- Nằm dưới dòng Nhịp chỉnh, chỉ hiện khi đang xếp lớp giảm, hoặc ba đường lẫn lộn mà nhịp hồi còn trong 20 phiên. Đã xếp lớp tăng thì ẩn. Chờ và lỗi do dòng Nhịp chỉnh nói, vì cùng một lần đọc.
- Nêu số đo ở Bước 1 kèm "không còn rõ từ 7/2021" và phần do xu hướng giảm sẵn có. Chỉ số không có số đo. Không vẽ gì, không có nút cảnh báo, không nhắc Telegram.

## Bước 3: khung kia đang quá mua lúc vượt kênh (`feat/elliott-bai-16-qua-mua`, `hot_at` trong `domain/elliott_strength.py`, `break.hot` của `GET /internal/trend/donchian/{mã}`)
- Khung Ngày xem Stochastic (13, 8) của tuần đã xong gần nhất lúc vượt; khung Tuần xem Stochastic ngày ở phiên cuối của tuần vượt. Trên 80 là quá mua, cùng phép tính với `ell_hot_week` và `ell_hot_day`.
- Chỉ khi vượt cạnh trên và lúc đó quá mua: thêm một câu nêu lời bài, tỷ lệ đo được ở hai trường hợp, và "không phải lý do để mua". Không quá mua, thiếu số, vượt cạnh dưới hoặc là chỉ số thì không nói gì.

## Tuổi của lớp giảm (chủ sở hữu chọn 30/12/2026, `feat/tuoi-lop-giam`, `fall` của `GET /internal/trend/pullback/{mã}`)
- Mục đích: không mua chỉ vì "giảm lâu rồi". Đợt giảm tính từ phiên đầu EMA6 < MA10 < MA30 kể từ lớp tăng gần nhất, hết ở phiên đầu xếp đủ lớp tăng; một nhịp hồi không làm hết đợt. Chưa thấy lớp tăng nào trước đó trong giá đọc được thì ghi "ít nhất".
- Dòng Nhịp hồi nay hiện suốt đợt giảm, kể cả khi ba đường lẫn lộn; nhịp hồi của đợt trước không được nhắc lại. Chỉ số có tuổi, không có số đo.
- Đã đo (VN100, 3.654 đợt đã xong, 84 đợt đang chạy được tính là chưa xong): dài 13 / 23 / 38 / 59 phiên ở mức 25% / 50% / 75% / 90%; xáo trộn 13 / 22 / 37 / 55; trước và từ 7/2021 như nhau. Còn lại giữa khi đã 10, 20, 30, 40 phiên: 17, 16, 16, 17.
- Giảm từ đỉnh lúc báo: giữa 9,8%; thêm tới đáy: giữa 5,0%, từ 10% ở 32%, từ 20% ở 14% số đợt.
- Lên lớp tăng trước đáy mới, thật / xáo trộn: vượt kênh 20 phiên 98 / 96, đóng trên MA30 82 / 80, RSI lên trên 50 75 / 73, MACD cắt lên 69 / 66, EMA6 cắt lên MA10 56 / 54, RSI phân kỳ rồi bật 3% 55 / 55, RSI ra khỏi 30 42 / 38. Sau 20 và 60 phiên không dấu hiệu nào hơn ngày thường rõ.
- Không làm: nhắc "lớp giảm sắp hết", chấm điểm dấu hiệu đảo chiều.

# Bài 17: MACD và Stochastic đồng pha, phân kỳ ba lần (chủ sở hữu chọn 30/12/2026)

## Mục đích
- Bài dạy vào lệnh khi MACD và Stochastic dài cùng chiều, Stochastic ngắn chỉnh ngược rồi quay lại; bỏ các phá vỡ và lệnh gia tăng khi Stochastic dài đã quá mua; chờ "tam đoạn" phân kỳ. Đo từng điều rồi mới ghi cạnh biểu đồ, để biết điều nào có số đỡ.
- Không làm: nhắc mua bán, Telegram, nút cảnh báo, tính vào mức 5 quy tắc xấu riêng.

## Các cách đã xét
- **Đã chọn:** ba bước, mỗi bước một nhánh: rủi ro vào sớm ở Phân kỳ, bảy quy tắc ở Kiểm chứng, dòng "Ba đường đồng pha".
- **Không chọn:** cảnh báo "bẫy vượt kênh" khi Stochastic trên 80 (số đo không thấy bẫy), đánh dấu phân kỳ ba lần trên biểu đồ (quá ít lần), khung 1 giờ và 4 giờ (chưa đủ giá để đo).

## Bước 1: rủi ro vào sớm (`feat/phan-ky-vao-som`)
- Số đo và cách hiện ở spec 2026-12-28-phan-ky-macd-tuan-design.md, mục "Vào sớm".

## Bước 2: bảy quy tắc "Elliott, Bài 17" (`feat/elliott-bai-17-quy-tac`, `domain/elliott_phase.py`, `thirds` trong `domain/macd_divergence.py`)
- Stochastic dài (13, 8) so với trung bình 3 phiên của nó (bài không cho số, phần mềm chọn 3); Stochastic ngắn (7, 3, 5); MACD so với Signal.
- Bước 1 là MACD và Stochastic dài cùng chiều; bước 2 là Stochastic ngắn cắt ngược; bước 3 là nó cắt trở lại theo chiều. Sau bước 3, một lần cắt ngược nữa lại là bước 2. Hai đường hết cùng chiều thì không ở bước nào.
- Đều là sự kiện. Đo trên VN100 hiện nay từ 2016 đến 29/12/2026, điểm % so với ngày thường, đã trừ VN-Index:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Từ 7/2021 |
|---|---|---|---|---|---|
| `ell_buy_third` lúc mua | hơn | 2.477 | +0,6 | +0,8 rõ | +0,2 / −0,7 |
| `ell_sell_third` lúc bán | kém | 2.512 | −0,7 rõ | −0,5 | −0,1 / 0,0 |
| `ell_sto_against` ngắn cắt lên, MACD dốc xuống | kém | 3.205 | −0,6 | −0,3 | −1,2 rõ / −1,6 |
| `ell_break_calm` vượt kênh, Stochastic dài 40 đến 60 | hơn | 632 | −0,6 | −0,9 | −0,7 / −0,3 |
| `ell_add_hot` gia tăng khi Stochastic dài trên 80 | kém | 2.187 | +0,4 | +1,3 | +0,2 / +0,1 |
| `ell_low_third` phân kỳ ba lần ở đáy | hơn | 29 | +4,4 | +17,5 | +1,6 / +1,4 |
| `ell_high_third` phân kỳ ba lần ở đỉnh | kém | 20 | −3,5 | −5,6 rõ | −3,9 / −4,4 |

- Đổi số của hai Stochastic sang ba bộ khác thì lúc mua phần lớn không còn rõ. Riêng bước 1 (chỉ mới đồng pha): 0,0 và +0,1.
- Vượt kênh rồi đóng cửa lại dưới cạnh: 61% khi Stochastic dài 40 đến 60, 62% khi trên 80. Gia tăng ở 40 đến 60 kém gia tăng ở trên 80 (−0,7 và −1,8, rõ ở 60 phiên): ngược lời bài.
- Phân kỳ ba lần chỉ 29 và 20 lần trong gần 11 năm ở cả VN100, nên một vài mã đủ làm đổi kết quả.
- Sau khi merge, tính lại `data/rule-checks.json`.

### Đo riêng `ell_sto_against` (chủ sở hữu chọn 30/12/2026, `docs/ghi-chu-bai-17`)
- Câu hỏi: lần cắt lên kém thật, hay mọi phiên MACD dương, dưới Signal và đang đi xuống đều kém như vậy. Trạng thái đó có 34.380 phiên, trong đó 3.205 lần Stochastic ngắn cắt lên, 3.193 lần cắt xuống. Điểm %, đã trừ VN-Index, 20 / 60 phiên:

| | Từ 2016 | Từ 7/2021 |
|---|---|---|
| Mọi phiên cùng trạng thái, so ngày thường | −0,3 / −0,5 | −0,6 / −1,5 |
| Cắt lên, so ngày thường | −0,6 / −0,3 | −1,2 rõ / −1,6 |
| Cắt xuống, so ngày thường | −0,3 / −1,0 rõ | −0,8 / −1,8 rõ |
| Cắt lên so thẳng cùng trạng thái | −0,4 rõ / +0,3 | −0,7 rõ / −0,1 |
| Cắt lên so thẳng cắt xuống | 0,0 / +0,8 rõ | −0,1 / +0,2 |

- Stochastic (5,3,3), (8,3,3), (14,3,3): kém cùng trạng thái 0,2 đến 0,3 sau 20 phiên, không rõ. Mức giữa từng năm: kém ở 6 năm, hơn ở 5 năm.
- Kết luận: chiều cắt không mang thông tin; quy tắc không dùng riêng. Giữ quy tắc trong bảng, thêm ghi chú. `ell_macd_tired` (Bài 12) nói gần cùng điều đó và có số đo rõ hơn.

## Bước 3: dòng Ba đường đồng pha trên biểu đồ ngày (`feat/elliott-bai-17-ba-duong`, `phase` của `GET /internal/trend/pullback/{mã}`, `components/phase-line.tsx`)
- Nằm dưới dòng Nhịp hồi: bước 1, 2 hay 3, từ ngày nào, theo chiều tăng hay giảm; chưa đồng pha thì nói MACD và Stochastic dài đang ngược nhau thế nào. Cùng phép tính với `ell_buy_third`, `ell_sell_third` ở Bước 2, chỉ trên phiên đã xong.
- Đi cùng một lần đọc với Nhịp chỉnh nên chờ và lỗi do dòng đó nói. Chưa đủ 34 phiên thì ghi rõ.
- Bước 3 luôn kèm số đo và "không còn rõ từ 7/2021". Bước 2, và bước 1 chiều giảm, chưa đo riêng nên không có câu "Đã đo". Chỉ số không có số đo. Không vẽ gì, không có nút cảnh báo, không nhắc Telegram.

# Bài 18: các bổ trợ kỹ thuật (chủ sở hữu chọn cả ba bước ngày 30/12/2026, mỗi bước một nhánh)

## Mục đích
- Bài gom các mẫu hình "bổ trợ": Double Fail Swing, nến bản lề, vai đầu vai, hai và ba đỉnh, đáy; và nguyên tắc không nới dừng lỗ. Phần lớn đã có ở các bài trước; chỉ đo và thêm phần mới.
- Không làm: nhắc mua bán, Telegram, tính vào mức 5 quy tắc xấu riêng.

## Các cách đã xét
- **Đã chọn:** ba bước: số đo nới dừng lỗ ở nơi có kế hoạch, tám quy tắc ở Kiểm chứng, dòng Đường cổ trên biểu đồ ngày.
- **Không chọn:** nhắc theo Double Fail Swing (số đo không thấy), vẽ mốc chốt lời theo biên độ H (mẫu ngược không hơn giá xáo trộn), đánh dấu ba đỉnh, ba đáy trên biểu đồ (quá hiếm).

## Đã đo (VN100 hiện nay từ 2016 đến 29/12/2026)
- Nến bản lề tuần, tới mốc 1H trước khi qua đầu kia của ba tuần ngay trước: vượt lên 55% (231), theo khoảng cách 54%; xuống dưới 48% (202), theo khoảng cách 53%. Khung ngày cũng như vậy.
- Vai đầu vai tới 1H trước vai phải, đảo chiều 5% / 7% / 10%: 44% / 43% / 43%, giá xáo trộn 32% / 29% / 26%. Mẫu ngược 54% / 54% / 56%, xáo trộn 48% / 51% / 54%.
- Thử lại đường cổ: 31% đến 40% số mẫu không thử lại trong 20 phiên, và sau đó đi mạnh nhất (biết sau nên không dùng để vào lệnh). Giá vào lần 2 khác lần 1 ở mức giữa 0,2% đến 0,8%.
- Khối lượng ở đầu và vai phải thấp hơn vai trái: vai đầu vai không giảm mạnh hơn.
- Chưa đo: tỷ lệ 3 đến 4 tháng nắm giữ mỗi năm. Đã so vài chục cặp, nên vài kết quả rõ có thể do may rủi.

## Bước 1: nới dừng lỗ (`feat/khong-noi-dung-lo`)
- Cách đo và chỗ hiện ở spec 2026-12-27-diem-dung-lo-design.md, mục "Nới dừng lỗ".

## Bước 2: tám quy tắc "Elliott, Bài 18" (`feat/elliott-bai-18-quy-tac`, `domain/elliott_patterns.py`)
- Đều là sự kiện, đảo chiều 10%. Điểm % so với ngày thường, đã trừ VN-Index:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Từ 7/2021 |
|---|---|---|---|---|---|
| `ell_fail_up` Double Fail Swing ngày, tăng | hơn | 4.445 | −0,3 rõ, ngược | −0,3 | −0,5 rõ, ngược / −1,0 |
| `ell_fail_down` ngày, giảm | kém | 2.872 | −0,2 | −0,5 | −0,3 / −0,9 |
| `ell_fail_week_up` tuần, tăng | hơn | 986 | +0,4 | +0,4 | +1,2 rõ / +0,8 |
| `ell_fail_week_down` tuần, giảm | kém | 981 | −0,5 | −0,4 | −0,5 / −1,8 |
| `ell_three_highs` ba đỉnh, thủng đáy giữa | kém | 16 | −2,4 | −2,5 | −3,0 rõ / −2,0 |
| `ell_three_lows` ba đáy, vượt đỉnh giữa | hơn | 27 | +3,3 | +0,2 | +5,8 rõ / +5,7 |
| `ell_neck_down` vai đầu vai, vào lần 2 | kém | 79 | −2,9 rõ | −5,4 rõ | −2,2 / −4,2 rõ |
| `ell_neck_up` vai đầu vai ngược, vào lần 2 | hơn | 57 | +2,4 | +1,6 | +3,1 / +2,3 |

- `ell_neck_down` ở đảo chiều 5% và 7% không rõ (−1,3 / −1,4 và −0,4 / +1,6), nên chưa vững.
- Nến bản lề tuần có thêm câu về mốc 1H trong Số đo và cách tính.
- Sau khi merge, tính lại `data/rule-checks.json`.

## Bước 3: dòng Đường cổ trên biểu đồ ngày (`feat/elliott-bai-18-duong-co`, `neck_now` trong `domain/elliott_patterns.py`, `neck` của `GET /internal/trend/pullback/{mã}`, `components/neck-line.tsx`)
- Chỉ hiện khi có mẫu vai đầu vai, xuôi hoặc ngược, đã đủ vai phải và còn chờ (tối đa 120 phiên), hoặc vừa ngã ngũ trong 20 phiên. Cùng phép tính với `shoulders_lost`, `shoulders_passed`. Ở VN100 khoảng 9% số phiên có dòng này.
- Nêu ngày hai vai và đầu, đường cổ ở phiên gần nhất, mức làm hỏng mẫu, nút đặt cảnh báo ở đường cổ khi còn chờ. Không vẽ gì, không mốc chốt lời, không nhắc Telegram.
- Số đo cố định: thủng đường cổ 153 lần, −2,3 rõ và −3,5; từ 7/2021 −0,4 và −0,3, không rõ. Vượt đường cổ (mẫu ngược) 108 lần, +1,2 và +0,2, không rõ. Chỉ số không có số đo.
- Mẫu còn chờ lúc vai phải hiện ra: xuôi 135 lần, 49% thủng đường cổ, 35% vượt vai phải, 16% hết 120 phiên; ngược 164 lần, 55% / 34% / 12%. Đi cùng một lần đọc với Nhịp chỉnh nên chờ và lỗi do dòng đó nói.

# Bài 19: khoảng trống giá và chu kỳ thời gian (chủ sở hữu chọn cả ba bước ngày 30/12/2026, mỗi bước một nhánh)

## Mục đích
- Bài coi gap là mốc đếm sóng, là hỗ trợ, kháng cự và dấu hiệu đảo chiều (ốc đảo), rồi dùng khoảng đáy–đáy, đỉnh–đỉnh để đoán ngày đảo chiều. Phần mềm chưa có gap; chu kỳ mới có khối Chu kỳ VN-Index.
- Không làm: gán nhãn sóng theo gap, vẽ ngày dự kiến tạo đỉnh hoặc đáy, nhắc mua khi có gap, tìm gap ở khung 2 giờ, Telegram, tính vào mức 5 quy tắc xấu riêng.

## Các cách đã xét
- **Đã chọn:** ba bước: sáu quy tắc ở Kiểm chứng, dòng Khoảng trống giá dưới biểu đồ ngày, câu về đoán đáy theo thời gian ở Chu kỳ VN-Index.
- **Không chọn:** chỉ làm quy tắc (người dùng không thấy gap ở mã đang xem); vẽ mọi vùng gap lên biểu đồ (vùng gap đỡ giá không hơn mức bất kỳ).

## Đã đo (VN100 hiện nay từ 2016 đến 29/12/2026)
- So với ngày thường, phiên cùng xu hướng (giá so MA50, MA50 so MA200, dấu MACD), cùng đà giá (20 và 60 phiên so VN-Index) và cùng mức tăng giảm trong ngày; đã trừ VN-Index, dời khoảng 5 lần.
- Ốc đảo đỉnh kém 3,5 đến 3,7 điểm % sau 20 phiên ở cả bốn phép so, rõ cả 5 lần dời; đổi cỡ gap 0,05% đến 0,3% và độ dài đảo 10 đến 40 phiên vẫn vậy. Từ 7/2021 kém 2 đến 3, không rõ. Cùng chiều khung tuần (MA30 tuần, 64 lần) kém 2,1, không rõ.
- Gap cứng lên từ 1% hơn 1,8 sau 20 phiên, nhưng từ 1,5% và 2% thì không rõ: không dùng.
- Vùng gap lên làm hỗ trợ: chạm rồi đi 5% trước khi bị đóng cửa xuyên 46%; cùng vùng dời lên, xuống 2% là 50% và 36%. Gap xuống làm kháng cự 36%; dời 28% và 42%. 59% số gap lên bị đóng cửa xuyên trong 20 phiên.
- Gap lớn nhất nằm ở sóng 3 trong 37% đến 53% số bộ 5 sóng (đảo chiều 5%, 7%, 10%); sóng 3 chiếm 42% đến 45% số phiên. 9% đến 59% số bộ có hơn 5 gap.
- Khoảng đáy–đáy lần sau lệch lần trước không quá 20% (đảo chiều 10%): 17%, ghép ngẫu nhiên 15%, giá xáo trộn 18%. Đỉnh–đỉnh 17%, 14%, 18%. Tỷ lệ 1/2, 2/3, 3/4 không hơn giá xáo trộn.
- Đã so vài chục cặp, nên vài kết quả rõ có thể do may rủi.

## Bước 1: sáu quy tắc "Elliott, Bài 19" (`feat/elliott-bai-19-kiem-chung`, `domain/elliott_gaps.py`)
- Đều là sự kiện và cần nến. App chọn: gap từ 0,1%, đảo tối đa 20 phiên, vùng hẹp dưới 10% trong 20 phiên, đợt tăng từ 30% trong 60 phiên, theo gap tối đa 60 phiên. Điểm % so với ngày thường, đã trừ VN-Index:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Từ 7/2021 |
|---|---|---|---|---|---|
| `ell_island_top` ốc đảo đỉnh | kém | 149 | −3,4 rõ | −4,3 | −2,4 / −2,2 |
| `ell_island_low` ốc đảo đáy | hơn | 267 | −0,2 | −2,7 | +0,4 / −3,7 |
| `ell_gap_out` gap bứt phá | hơn | 375 | −0,1 | −0,3 | +0,2 / +1,2 |
| `ell_gap_tired` gap cạn kiệt | kém | 14.550 | +0,5 | −0,5 | −0,5 / −1,4 |
| `ell_gap_fall` gap cứng xuống | kém | 3.684 | −0,7 | −1,8 rõ | −0,4 / −1,7 |
| `ell_gap_lost` đóng cửa xuyên gap lên | kém | 3.835 | −0,1 | −0,5 | +0,1 / −0,8 |

- `ell_gap_fall` không còn rõ khi so với phiên cùng xu hướng.
- Bảng trên là một điểm bắt đầu chia khoảng; số ở Kiểm chứng có thể lệch vì chia từ điểm khác. Thử 12 điểm bắt đầu (cách nhau 5 phiên), sau 20 và 60 phiên: ốc đảo đỉnh −4,1 đến −3,4 (rõ 12/12) và −5,5 đến −3,6 (rõ 6/12); từ 7/2021 −3,7 đến −2,4 (rõ 3/12) và −5,1 đến −2,2 (0/12). Ốc đảo đáy −0,2 đến +0,7 và −2,8 đến −0,4, không lần nào rõ.
- Sau khi merge, tính lại `data/rule-checks.json`.

## Bước 2: dòng Khoảng trống giá trên biểu đồ ngày (`feat/elliott-bai-19-khoang-trong-gia`, `gap_now` trong `domain/elliott_gaps.py`, `gaps` của `GET /internal/trend/pullback/{mã}`, `components/gap-line.tsx`)
- Chỉ hiện khi có gap cứng trong 60 phiên chưa bị đóng cửa xuyên, hoặc ốc đảo vừa rời trong 20 phiên. Nêu gap gần nhất: ngày, vùng, giá có đang nằm trong vùng không, nút đặt cảnh báo ở mép mà đóng cửa qua thì gap bị phá. Ở VN100 khoảng 60% số phiên có gap như vậy.
- Có ốc đảo thì nêu trước, chữ đậm; giá đóng cửa trở lại vùng đảo thì ghi ngày. Ở VN100 ốc đảo đỉnh có ở 1,7% số phiên, đáy 2,6%.
- Chỉ tính phiên đã xong. Không vẽ gì, không nhắc Telegram. Chỉ số có dòng này nhưng không có số đo.
- Câu kết luận: vùng gap không đỡ hay cản giá hơn mức giá khác; ốc đảo đỉnh kém hơn thường sau 20 phiên nhưng không còn rõ từ 7/2021; ốc đảo đáy không khác thường rõ. Số đo ốc đảo ghi thành khoảng của 12 điểm bắt đầu (chủ sở hữu chọn 30/12/2026). Đi cùng một lần đọc với Nhịp chỉnh nên chờ và lỗi do dòng đó nói.

## Bước 3: đoán đáy theo thời gian, ở Chu kỳ VN-Index bằng ngày thật (`feat/elliott-bai-19-chu-ky`, `TIMING_RECORD` trong `components/index-cycles.tsx`)
- Một câu cố định dưới khoảng cách các đợt: đáy–đáy trước đoán đáy sau, lệch không quá 20%, đảo chiều 10%: VN100 17% trong 3.062 lần, VN-Index 17% trong 30 lần; giá xáo trộn 18% và 20%.
- Đỉnh–đỉnh: VN100 17% trong 3.098 lần (xáo trộn 18%), VN-Index 23% trong 31 lần (xáo trộn 19%), số lần quá ít để khác nhau. Không có thước thời gian, không ngày dự kiến.

# Bài 20: công thức vào lệnh, dừng lỗ, chốt lời (chủ sở hữu chọn 30/12/2026)
Mốc chốt lời tự nhập và chia lệnh hai phần: spec 2026-12-27-ty-le-loi-lo-design.md và 2026-12-27-khoi-luong-chiu-lo-design.md.

## Đã đo (VN100 hiện nay từ 2016, giá đóng cửa, tối đa 120 phiên)
Mỗi lần so với tối đa 60 phiên bất kỳ của cùng mã, cùng xu hướng (giá so với MA50, MA50 so với MA200, dấu của MACD), cùng khoảng cách tới hai mốc.

| Công thức | Đảo chiều | Lần | Tới chốt lời trước | Phiên bất kỳ |
|---|---|---|---|---|
| Hết 5 sóng, xác nhận yếu (đáy cuối trong sóng 5) | 5%; 10% | 63; 28 | 56%; 57% | 55%; 58% |
| Hết 5 sóng, thủng đường 2-4 | 5%; 10% | 229; 70 | 42%; 47% | 39%; 38% |
| Hết 5 sóng, xác nhận mạnh (điểm 4) | 5%; 10% | 122; 31 | 47%; 61% | 51%; 51% |
| Sóng chéo giảm, qua đường 2-4, chốt ở gốc | 5%; 10% | 102; 48 | 29%; 40% | 35%; 26% |
| Sóng chéo khởi đầu, mua khi vượt điểm 5 | 5%; 10% | 110; 39 | 27%; 18% | 33%; 18% |
| Flat, trên B | 5% | 916 | 59% | 61% |
| Zigzag, trên B | 5% | 180 | 56% | 53% |
| Tam giác thu hẹp, trên đường B-D | 5% | 30 | 33% | 29% |

- Mốc chốt lời của ba điểm sau 5 sóng là 38,2%, 50% và 61,8% cả nhịp tăng. Giá 20 và 60 phiên sau không công thức nào khác ngày thường rõ. Chênh lệch tỷ lệ ở bảng chưa kiểm định riêng.
- Sóng chéo tăng về gốc trong 120 phiên: 36% (239 lần), nhịp tăng cùng độ cao không phải sóng chéo 33%; đảo chiều 10% là 13% và 14%.
- Vượt B mà MACD không trên Signal và RSI không trên 60: chỉ 28 lần, kém 4 điểm % sau 20 phiên, nhưng so với phiên cùng đà giá thì chỉ rõ ở 2/5 cách chia; không dùng.

## Ghi số đo vào Đếm sóng và Đếm nhịp chỉnh (`components/entry-record.tsx`)
- Khi các điểm đã chọn khớp một mẫu, một câu nêu công thức của bài cho đúng mẫu đó và số đo cạnh phiên bất kỳ. Mẫu hoặc chiều chưa đo thì nói chưa đo; chưa khớp mẫu nào thì không hiện.
- Không làm: chấm điểm 55/35 (bài không cho bảng điểm), nhắc mua theo công thức, bộ lọc MACD và RSI khi vượt B.

# Bài 21: quy trình phân tích và giao dịch (chủ sở hữu chọn cả ba bước 30/12/2026, mỗi bước một nhánh)
Bước 2 (mã đang nắm chưa có cách xử lý khi sai) và bước 3 (mùa vụ của một mã): xem hai mục dưới. Không làm: nhắc thoát lệnh theo ba khung, giá mục tiêu theo biên độ của mã, gom chùm nến để đếm sóng.

## Đã đo (VN100 hiện nay từ 2016, điểm % so với ngày thường, đã trừ VN-Index)
- Cân bằng sóng, theo cách tính sóng 1 của Kiểm chứng, phiên có đủ thanh khoản và từ phiên 200:

| Vượt đỉnh sóng 1 | Đảo chiều | Lần | 20 phiên | 60 phiên | Từ 7/2021 |
|---|---|---|---|---|---|
| đã cân bằng | 10% | 211 | +5,1 rõ | +7,3 rõ | +3,4 rõ 4/5; +3,9 |
| chưa cân bằng | 10% | 156 | +1,3 | +2,0 | +0,7; −0,4 |
| đã; chưa | 12% | 157; 115 | +4,6 rõ; +2,8 | +5,8 rõ 3/5; +3,8 | |
| đã; chưa | 7% | 348; 357 | +2,1; −0,4 | +2,9; −1,3 | |
| đã; chưa | 5% | 517; 596 | −0,4; −0,1 | −0,5; +0,4 | |

- Hiệu hai nhóm (10%, so trong cùng xu hướng, lấy mẫu lại theo đợt): +2,2 (khoảng 95% −0,6 đến +5,4) sau 20 phiên, +3,5 (−0,8 đến +8,6) sau 60. Chưa phân biệt được.
- Nhịp hồi chưa cân bằng thủng đáy trước khi vượt đỉnh hồi: 73% (874 lần), cùng khoảng cách ngày bất kỳ 67%; đảo chiều 7%: 66% và 65%.
- Nhịp giảm 10% chỉ có một nhịp (đảo chiều 5%): 57% của 3.214, xáo trộn 57%. "Không bao giờ một nhịp" là sai.
- Biên độ nhịp kế đoán bằng trung vị của chính mã, cùng vị thế (so với MA200): sai số 19,7 điểm %; gộp mọi vị thế 19,0; trung vị chung VN100 18,1 (nhịp tăng, đảo chiều 10%).
- Phân kỳ âm ngày (MACD, RSI; 5%, 10%) khi RSI tuần từ 70: không phép so nào rõ. Chưa đo ở 4 giờ, 1 giờ.

## Bước 1: cân bằng sóng (`feat/elliott-bai-21-can-bang-song`, `before`, `regained` của `first_waves`)
- Lấy lại = (đỉnh sóng 1 − đáy) ÷ (đỉnh trước nhịp giảm − đáy), theo giá đóng cửa; từ 100% là đã cân bằng. Phần trăm làm tròn xuống.
- Hiện ở khối Chờ vượt đỉnh sóng 1 và dòng Đỉnh, đáy dưới biểu đồ Ngày, kèm số đo của đúng nhóm và câu nói hiệu hai nhóm chưa rõ. Không lọc bỏ mã nào.
- Hai quy tắc `ell_even`, `ell_uneven` "Elliott, Bài 21" trong Kiểm chứng: sự kiện, không cần nến. Sau khi merge, tính lại `data/rule-checks.json`.

## Bước 2: Cách xử lý khi sai, trong Nhật ký (`feat/elliott-bai-21-cach-xu-ly-khi-sai`, `domain/exit_plans.py`, `GET /internal/journal/exits`, `components/exit-plans.tsx`)
- Ý chính của bài: mỗi lệnh phải có sẵn cách xử lý khi giá đi ngược ý. Khối liệt kê mọi mã đang nắm, mã chưa có cách nào đứng trước, kèm chỗ để đặt.
- Có một trong ba là đủ: mức dừng lỗ lưu cùng lệnh mua (Kế hoạch lúc mua) từ lần nắm hiện tại, điều kiện của luận điểm đang mở, cảnh báo giá phía dưới chưa báo. Kế hoạch của lần nắm trước không tính. Nêu luôn khi giá đã đóng cửa dưới mức dừng lỗ.
- Không thêm loại dữ liệu mới, không đề xuất mức, không nhắc Telegram, không gửi AI. Không nắm mã nào thì không hiện.

## Bước 3: Mùa vụ của một mã, ở Xu hướng, tab Tham khảo (`feat/elliott-bai-21-mua-vu`, `domain/seasons.py`, `GET /internal/trend/seasons/{mã}`, `components/seasons.tsx`)
- Mục đích: kiểm tra lời khuyên theo mùa, không phải để chọn lúc mua. Câu "gần như chỉ là may rủi" đứng trước bảng.
- Mỗi tháng: số năm tăng, số năm hơn VN-Index (cùng ngày đầu, cuối), mức giữa, và số năm tăng của ba tháng tính từ tháng đó. Từ giá đóng cửa cuối tháng trước; tháng thiếu giá cuối tháng trước và tháng đang chạy không tính.
- Đã đo (87 mã VN100 hiện nay có từ 8 năm mỗi tháng, từ 2013): tháng tăng nhiều nhất của mã tăng 76% số năm, xáo trộn tháng trong từng năm 74%; so với VN-Index 73% và 71%. Tháng tệ nhất 27% và 28%.
- Tháng hơn VN-Index nhiều nhất trước 2018, 2019, 2020, 2021, 2022 về sau hơn tháng thường 0,3 đến 1,1 điểm %, hơn VN-Index 51% đến 56% số năm; chưa kiểm định riêng.
- DRC từ 2013: ba tháng từ tháng 3 tăng 5/14 năm, từ tháng 9 tăng 4/14 năm, ngược với bài.
- Không nhắc, không xếp hạng mã theo tháng.

# Bài 22: biểu đồ Cường độ Xu hướng với MA9, EMA45 của RSI (chủ sở hữu chọn cả ba bước 30/12/2026, mỗi bước một nhánh)
Mới so với các bài trước: hai đường trung bình của chính RSI (14). Không làm: nhắc mua khi đồng thuận tăng, nhắc đứng ngoài khi đi ngang, cảnh báo "RSI giữ trên 40"; số đo không ủng hộ.

## Đã đo (VN100 hiện nay từ 2016, điểm % so với ngày thường, đã trừ VN-Index)
Sáu quy tắc, theo máy của Kiểm chứng (tháng 12/2026):

| Quy tắc | Lần | 20 phiên | 60 phiên | Từ 7/2021, 20 phiên |
|---|---|---|---|---|
| Đồng thuận tăng, ngày | 3.903 | +0,3 | +0,3 | +0,1 |
| Đồng thuận giảm, ngày | 3.344 | −0,8 rõ | −0,6 | −0,7 |
| Đồng thuận tăng, tuần | 1.103 | +0,6 | +1,5 | +0,2 |
| Đồng thuận giảm, tuần | 847 | −1,3 rõ | −0,7 | −0,5 |
| RSI về EMA45 rồi cắt lên MA9 | 2.899 | +0,1 | −0,2 | −0,5 |
| RSI vượt EMA45, giá dưới MA30, tuần giảm | 3.175 | −0,8 rõ | −0,4 | −0,3 |

- Riêng xếp lớp giảm theo giá ở khung tuần (`ti_week_down`) đã −1,4 rõ: RSI không thêm gì. So với phiên cùng xu hướng thì đồng thuận giảm ngày và quy tắc cuối không còn kém rõ.
- Đổi số của hai đường (7 và 34, 14 và 60) và bề rộng của lần lùi (3, 5, 8 điểm): không cách nào làm lần lùi về đường nền khác thường rõ.
- RSI cắt qua lại EMA45 từ 4 lần trong 20 phiên: không khác thường. Biên độ 20 phiên sau, mức giữa: 11,3% so với 12,2% khi cắt không quá một lần.
- RSI ngày giữ trên 40 suốt 60 phiên: −0,4 và −0,9, không rõ (35 và 45 cũng không theo ý bài).
- RSI khi nến xanh lại sau nhịp chỉnh: 40 đến 60 thì −0,3 và −0,8 (rõ sau 60 phiên, không rõ khi so cùng đà giá); trên 70 thì +0,1 và +1,6, không rõ.
- Đáy RSI của 12.680 nhịp chỉnh: mức giữa 54, một nửa từ 47 đến 60, 15% ở 35 đến 45. Hai nhịp liền nhau lệch không quá 5 điểm ở 37% số cặp, ghép ngẫu nhiên cùng mã 29%.

## Bước 1: sáu quy tắc trong Kiểm chứng (`feat/elliott-bai-22-quy-tac-rsi`, `domain/rsi_lines.py`)
- `ell_agree_up`, `ell_agree_down`, `ell_agree_week_up`, `ell_agree_week_down`, `ell_rsi_base`, `ell_rsi_under`, đều là sự kiện; chỉ `ell_rsi_base` không cần nến. Như mọi quy tắc "Elliott", không tính vào tin "5 quy tắc xấu riêng".
- `layers` (`domain/pullback.py`) là một chỗ duy nhất cho thứ tự nến Heiken Ashi, EMA6, MA10, MA30. Sau khi merge, tính lại `data/rule-checks.json`.

## Bước 2: đường nền của RSI ở Xu hướng (`feat/elliott-bai-22-duong-nen-rsi`, `rsi_points`, `strength_now` của `domain/rsi_lines.py`)
- Khung RSI của mọi biểu đồ có thêm MA9 (mảnh) và EMA45 (đậm) của chính RSI, theo cách tính của TradingView; EMA45 chỉ có từ nến thứ 59.
- Dòng RSI theo bài thêm "Cường độ khung ngày" và "Cường độ khung tuần": ba con số, giá và RSI có cùng xếp lớp không; chỉ tính ngày, tuần đã xong. Khi đồng thuận thì kèm số đo của đúng khung và chiều; chỉ số thì không, vì chưa đo.

## Bước 3: đáy RSI của các nhịp chỉnh trước (`feat/elliott-bai-22-day-rsi-nhip-chinh`, `rsi_lows` của `domain/pullback.py`)
- Dòng Nhịp chỉnh thêm một câu: RSI ngày thấp nhất của nhịp đang chạy, khoảng nửa giữa (từ phần tư thứ nhất đến phần tư thứ ba) của mọi nhịp đã xong của chính mã trong kho giá biểu đồ, và năm nhịp gần nhất. Dưới 8 nhịp thì nói chưa đủ, không nêu khoảng.
- Thay cho mốc 40 chung của bài. Chỉ để so nhịp này với các nhịp trước; không nhắc, không nói giá sẽ lên hay xuống.

# Bài 23: vào lệnh ngay hay chờ hồi, và vai đầu vai

Chủ sở hữu chọn hai bước ngày 30/12/2026. Không làm: nhắc chờ khi khung giờ quá mua hoặc quá bán, phân biệt sóng chéo ở sóng 5 với sóng C (quá ít lần để đo), vạch mốc chốt lời theo H.

## Đã đo (VN100 hiện nay từ 2016)
So mua ở giá đóng cửa với chờ giá chạm mức lùi trong 20 phiên, không lùi đủ thì mua ở giá đóng cửa phiên thứ 20; chênh lệch đã trừ VN-Index, khoảng 95% trong ngoặc, chưa trừ phí. Số âm là chờ kém hơn.

| Lúc bắt đầu | Chờ | Lần | Lùi đủ | Chờ so với mua ngay | Từ 7/2021 |
|---|---|---|---|---|---|
| Phiên đóng cửa vượt đỉnh cũ | 3% | 1.669 | 70% | −1,8 (−2,4 đến −1,2) | −1,6 (−2,5 đến −0,9) |
| Cùng phiên đó | 5% | 1.669 | 53% | −2,3 (−3,1 đến −1,5) | chưa tính theo cách này |
| Cùng phiên đó | về đỉnh cũ | 1.669 | 78% | −1,7 (−2,2 đến −1,2) | −1,5 (−2,2 đến −0,9) |
| 1 phiên sau, còn trên đỉnh cũ | 3% | 1.318 | 73% | −1,1 (−1,8 đến −0,5) | −1,0 (−1,7 đến −0,3) |
| 3 phiên sau | 3% | 1.185 | 75% | −0,8 (−1,4 đến −0,3) | −0,8 (−1,5 đến −0,1) |
| 5 phiên sau | 3% | 1.140 | 75% | −0,8 (−1,4 đến −0,1) | −0,5 (−1,5 đến +0,3) |
| Phiên bất kỳ | 3% | 8.937 | 69% | −0,4 (−0,7 đến −0,1) | |

- So thẳng phiên vượt đỉnh với phiên bất kỳ, chờ lùi 3%: −1,4 (−1,9 đến −0,8), rõ.

## Bước 1: mua ngay hay chờ lùi (`feat/elliott-bai-23-mua-ngay-hay-cho`)
- Phá đỉnh, thủng đáy: nhóm "Đóng cửa vượt đỉnh cũ" thêm một kết luận ngắn và số đo trong ghi chú.
- Sáu bước trước khi mua: `over` của `six_steps` là lần đóng cửa vượt đỉnh cũ trong 3 phiên gần nhất (`FRESH`) mà giá đóng cửa mới nhất vẫn trên đỉnh đó. Chọn "Chờ mua" khi có `over` thì hiện một câu nêu số đo; không chặn lựa chọn, không khuyên mua. Quá 3 phiên thì im, vì số đo không còn rõ.

## Bước 2: vai đầu vai (`feat/elliott-bai-23-vai-dau-vai`)
Đi xa bao nhiêu lần H (đầu tới đường cổ), tính từ giá đóng cửa qua đường cổ, trong 250 phiên và trước khi đóng cửa ngược qua vai phải; bên cạnh là phiên bất kỳ của cùng mã, cùng xu hướng, cùng hai khoảng cách:

| Mẫu | Lần | 1H | 2H | 3H | 4H |
|---|---|---|---|---|---|
| Vai đầu vai | 136 đến 145 | 35% (25%) | 8% (5%) | 1% (0%) | 0% (0%) |
| Vai đầu vai ngược | 106 | 43% (40%) | 28% (25%) | 20% (18%) | 15% (13%) |

- Không mức nào khác phiên bất kỳ rõ. Với vai đầu vai, 4H đứng giữa ở 116% giá, tức là không thể tới.
- Ghi chú của dòng Đường cổ nêu đúng số của loại mẫu đang có; chỉ số thì không. Không vạch mốc nào lên biểu đồ.

Hai quy tắc trong Kiểm chứng, `beyond` của `domain/elliott_patterns.py`: phiên đóng cửa đầu tiên qua điểm đảo chiều cạnh vai phải, trong 120 phiên từ khi qua đường cổ, bỏ khi đã đóng cửa ngược qua vai phải. Chỉ cần giá đóng cửa. Khác `ell_neck_down`, `ell_neck_up` của Bài 18 (thử lại đường cổ rồi quay đi).

| Quy tắc | Lần | 20 phiên | 60 phiên | Từ 7/2021, 20 phiên |
|---|---|---|---|---|
| `ell_shoulder_down` | 144 | −2,7 rõ | −3,5 rõ | −0,9 |
| `ell_shoulder_up` | 103 | +2,9 rõ | +4,5 | +1,6 |

- 116 trong 170 mẫu xuôi và 77 trong 130 mẫu ngược có hai điểm vào cùng một phiên. Đổi mức đảo chiều sang 7% và 5% thì cùng chiều. Như mọi quy tắc "Elliott", không tính vào tin "5 quy tắc xấu riêng".

# Bài 24: ma trận Fibonacci và thời gian (chủ sở hữu chọn cả ba bước 30/12/2026, mỗi bước một nhánh)
Không làm: vẽ mốc Fibonacci theo giá hay thời gian, báo ngày đảo chiều, bảng quy chiếu cộng 110 điểm, đường 45° (góc đổi theo cỡ biểu đồ).

## Đã đo
- Đỉnh VN-Index từ 2000 trong ±5% quanh một số Fibonacci: đảo chiều 20% là 20% của 15 đỉnh, 10% là 23% của 53; phiên bất kỳ 23%. Cộng 110 điểm: 27% và 21%; phiên bất kỳ 28%.
- Vượt 987 ngày 19/01/2007, chỉ số xuống 236 rồi tới 04/01/2022 mới gần 1.597 (95%). Vượt 1.597 ngày 12/08/2025, chưa tới 2.584.
- Đáy nhịp lùi của VN100 rơi vào giao điểm giá 0,382; 0,618 (±0,05) và thời gian 0,618; 0,786 (±0,1): 4,7%, 4,1%, 4,5% ở đảo chiều 5%, 7%, 10%; giá xáo trộn 5,2%, 4,9%, 5,1%.
- Giá đang ở giao điểm đó, 760 lần: 20 phiên −0,4, 60 phiên −1,9 điểm % (rõ ở 3 trong 5 điểm bắt đầu).
- Sóng 3 ngắn hơn 0,618 chu kỳ 1: sóng 4 dài từ 1,272 chu kỳ trở lên 3% đến 4%, mức giữa 0,20 đến 0,24. Sóng 3 từ 1,618 trở lên: sóng 4 ở 2,618 đến 3,0 (±0,1) 2% đến 3%, xáo trộn 2% đến 3%.
- Bảng Dow Jones của bài tự lệch: 11.769 cách 10.946 là 7,5%, không phải 3% đến 5%.

## Bước 1: bao lâu về lại đỉnh cũ (`feat/elliott-bai-24-ve-lai-dinh`, `domain/way_back.py`, trường `back` của `GET /internal/trend/swings/{mã}`, `components/way-back.tsx`)
- Trong dòng Đỉnh, đáy dưới biểu đồ Ngày, chỉ cổ phiếu, khi giá đóng cửa thấp hơn giá đóng cửa cao nhất đọc được từ 10%. Nêu mức giảm, số phiên đã qua, số đo của đúng mức giảm và thời gian đó, các lần giảm sâu bằng của chính mã.
- Mỗi đợt giảm vào một ô (mức giảm, thời gian) tính một lần, từ phiên đầu tiên vào ô; đợt chưa về vẫn tính theo Kaplan–Meier. Khoảng 95% lấy mẫu lại theo khối 60 phiên:

| Thấp hơn đỉnh | Từ đỉnh | Lần | Về trong 60 phiên | Về trong 250 phiên | 250 phiên, từ 7/2021 |
|---|---|---|---|---|---|
| 10% đến 20% | dưới 60 phiên | 871 | 48% (41 đến 55) | 70% (62 đến 77) | 64% |
| | từ 60 phiên | 433 | 28% (20 đến 36) | 58% (50 đến 67) | 50% |
| 20% đến 30% | dưới 60 phiên | 339 | 22% (13 đến 32) | 43% (32 đến 58) | 39% |
| | từ 60 phiên | 330 | 10% (7 đến 16) | 35% (26 đến 46) | 23% |
| 30% đến 40% | dưới 60 phiên | 130 | 8% (4 đến 16) | 20% (14 đến 36) | 14% |
| | từ 60 phiên | 261 | 2% (1 đến 4) | 22% (13 đến 37) | 15% |
| từ 40% | dưới 60 phiên | 42 | 5% (0 đến 14) | 12% (5 đến 25) | 8% |
| | từ 60 phiên | 206 | 1% (0 đến 2) | 16% (6 đến 28) | 10% |

- Số đo đẹp hơn thực tế vì chỉ gồm mã hiện còn trong VN100. Các lần trước của chính mã đều đã về theo định nghĩa, nên câu trên trang nói rõ điều đó. Không báo ngày, không nhắc, không vào Telegram.

## Bước 2: đọc biểu đồ cuối tuần (`feat/elliott-bai-24-doc-cuoi-tuan`, `domain/week_changes.py`, `market/week_board.py`, `GET /internal/trend/week`, `components/week-read.tsx`)
- Ở Xu hướng, tab Tham khảo, đứng đầu. So tuần đã xong gần nhất với tuần trước, theo giá đóng cửa trong kho dài hạn; tuần đang chạy không tính. Chỉ liệt kê mã theo dõi có thay đổi; VN-Index luôn có một dòng.
- Sáu loại thay đổi: xếp lớp tuần (giá, MA6, MA10), bốn trạng thái MACD tuần, đóng cửa vượt đỉnh cũ, đóng cửa dưới đáy cũ, lần đầu thấp hơn đỉnh cao nhất 10%, 20%, 30%, 40%, về lại đỉnh cao nhất sau khi đã giảm từ 10%.
- Kèm kết luận của Kiểm chứng cho xếp lớp tuần và vượt đỉnh, thủng đáy; chuyển trạng thái MACD tuần thì nói chưa đo riêng. Không xếp hạng, không nhắc Telegram, không vào bản tin tuần.

## Bước 3: số Fibonacci và đỉnh VN-Index (`feat/elliott-bai-24-so-fibonacci`, chỉ web, `FIBONACCI_RECORD` trong `components/index-cycles.tsx`)
- Một câu cố định ở Chu kỳ VN-Index bằng ngày thật, dưới câu đoán đáy theo thời gian: đỉnh VN-Index không rơi vào số Fibonacci nhiều hơn phiên bất kỳ, vượt một số không đi thẳng tới số kế tiếp. Không vẽ mốc nào.

# Chuyên đề Donchian (chủ sở hữu chọn cả hai bước 30/12/2026, mỗi bước một nhánh)
Không làm: mua lệnh 1 ở đường giữa, hai dải nấc thang trên khung tuần (đo không khác ngày thường), kênh 13 và 26 cho Bitcoin và vàng.

## Đã đo (VN100 từ 2016, so với ngày thường, đã trừ VN-Index)
- Vượt cạnh trên nằm ngang bằng nến thân lớn: RSI từ 70, 81 lần, 20 phiên −3,3 rõ, 60 phiên không rõ; RSI dưới 70, 231 lần, −0,3 không rõ. Ngưỡng RSI 69 đến 73: −2,8 đến −6,1, càng cao càng kém, đều rõ; 66 đến 67: −1,3 không rõ. Bỏ điều kiện thân lớn thì RSI từ 69,5 là −1,6 không rõ, từ 70 là −3,7 rõ, nên giữ điều kiện đó.
- Đóng cửa lại dưới cạnh trong 10 phiên: 44% trong 80 lần khi RSI từ 70, 58% trong 230 lần khi dưới 70, ngược lời giải thích "bẫy" của bài.
- Trùng với vượt đỉnh cũ (đảo chiều 10%) cùng phiên: 21 trong 80 lần, −1,8 không rõ; 59 lần còn lại −3,8 rõ. Vượt đỉnh cũ lúc RSI từ 70 nói chung: 812 lần, +2,4 rõ.
- Qua đường giữa: đóng cửa xuống dưới thì chạm cạnh dưới trước 56% trong 7.317 lần (nến xáo trộn 59%); lên trên thì chạm cạnh trên trước 65% trong 7.433 lần (xáo trộn 65%). Bài nói 99%.

## Bước 1: vượt cạnh ngang lúc RSI quá mua (`feat/donchian-canh-ngang-qua-mua`)
- Quy tắc `ell_edge_hot` (`break_moments`, `domain/elliott_breaks.py`), lần đầu trong 20 phiên, cạnh từ 10 phiên, thân từ 1,5 lần, RSI làm tròn từ 70. Tên bài "Elliott, Donchian" nên không tính vào "5 quy tắc xấu riêng".
- Dòng Kênh Donchian khung Ngày: `break.rsi` nêu RSI của phiên vượt; đủ ba điều kiện thì nêu số đo, và khi đó bỏ câu Stochastic tuần của Bài 16 (câu đó nói không phải lý do để bỏ qua). Chỉ số chỉ được nêu RSI.
- Kiểm tra trước khi mua và Sáu bước: quy tắc hiện trong nhóm quy tắc xấu riêng 20 phiên từ khi vượt, chỉ khi phép đo hằng tháng còn rõ, kèm chữ "khác với vượt đỉnh cũ lúc RSI từ 70". Không chặn.

## Bước 2: đường giữa và nến nhấn chìm (`feat/donchian-duong-giua`)
- Dòng Kênh Donchian khung Ngày: `middle` (`middle_now`, `domain/donchian.py`) là lần đóng cửa qua đường giữa gần nhất trong 20 phiên, khi giá chưa chạm cạnh nào của kênh ngày đó. Nêu số đo thay cho 99% của bài, kèm số của nến xáo trộn. Chỉ số chỉ được nêu mức giá. Khung Tuần xem Bước 3.
- Hai quy tắc trong Kiểm chứng (`domain/donchian_candles.py`), chỉ khi MA50 trên MA200, thân đỏ ôm trọn thân xanh trước:

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Từ 7/2021, 20 phiên |
|---|---|---|---|---|---|
| `ell_engulf_top`: ở cạnh trên nằm ngang từ 10 phiên | kém | 46 | +0,2 | −0,5 | −0,3 |
| `ell_engulf_low`: gần đường giữa hoặc cạnh dưới (từ 60% kênh trở xuống) | hơn | 2.311 | −1,2 rõ | −1,1 | −1,2 rõ |

- Quy tắc thứ hai rõ và ngược bài. Tên bài "Elliott, Donchian" nên không tính vào "5 quy tắc xấu riêng".

## Bước 3: khung Tuần (`feat/donchian-khung-tuan`, chủ sở hữu chọn 30/12/2026)
Đo như trên, nến tuần đã xong; cạnh ngang từ 4 tuần, thân từ 1,5 lần trung bình 20 tuần, RSI 14 tuần làm tròn, vượt lần đầu trong 20 tuần:

| RSI tuần | Lần | 20 phiên | 60 phiên | Về dưới cạnh trong 10 tuần |
|---|---|---|---|---|
| dưới 70 | 147 | +1,3 | +5,9 | 58% |
| từ 65 | 88 | +4,4 rõ | +9,1 rõ | 43% |
| từ 70 | 25 | +11,6 rõ | +24,2 rõ | 32% |

- Ngược khung Ngày và ngược bài. RSI từ 70 chỉ có 25 lần ở 23 mã; bỏ 3 lần cao nhất còn +6,2 (rõ ở 3 trong 5 điểm bắt đầu); nhóm đo là mã hiện còn trong VN100. Vì vậy trang chỉ nói không phải lý do để tránh, và cũng không phải lý do để mua. Quy tắc trong Kiểm chứng: Bước 4.
- Qua đường giữa, theo dõi 40 tuần, mỗi chiều tính một lần trong 4 tuần: xuống thì chạm cạnh dưới trước 52% trong 1.968 lần (xáo trộn 52%), lên thì chạm cạnh trên trước 66% trong 1.939 lần (xáo trộn 69%).
- `break.rsi` và `middle` nay có ở cả hai khung.

## Bước 4: quy tắc khung Tuần trong Kiểm chứng (`feat/donchian-tuan-kiem-chung`, chủ sở hữu chọn 30/12/2026)
- `ell_week_edge` (`week_edge`, `domain/donchian_candles.py`): như bảng trên, RSI tuần làm tròn từ 65, vì mức 70 của bài mới có 25 lần. Tính ở phiên cuối của tuần đã xong; bài nói kém.
- Engine đo 92 lần (bản đo tay 88 lần): 20 phiên +4,2 và 60 phiên +9,0, đều rõ, ngược bài; từ 7/2021 +5,2 và +7,3, đều rõ; trước đó +3,0 và +10,6, không rõ.
- Khi còn rõ, quy tắc hiện ở nhóm tốt của bảng Quy tắc rõ và Kiểm tra trước khi mua, kèm chữ "mới có ít lần, không phải lý do để mua; khung Ngày thì ngược lại".
