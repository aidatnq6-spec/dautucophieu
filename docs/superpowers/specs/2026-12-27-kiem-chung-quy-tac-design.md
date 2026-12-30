# Kiểm chứng quy tắc kỹ thuật (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 1/3 từ DHE Phân tích kỹ thuật trung cấp, Bài 02 (gồm cả quy tắc của Bài 01). Các bài nêu nhiều quy tắc; khối này thử từng quy tắc trên giá thật để biết quy tắc nào đáng dựa
vào. Bài sau (MA, MACD, kênh giá) chỉ thêm dòng. Mô tả quá khứ, không phải tín hiệu mua bán; chỉ dùng dữ liệu công khai.

## Hành vi (trang Thống kê lịch sử)
- Mỗi quy tắc một dòng: bài nói tốt hay kém hơn thường, số lần gặp, mức đứng giữa sau 20 và 60 phiên cạnh mức thường, kết luận "Có", "Không thấy", "Ngược lại", "Lẫn lộn" (hai mốc trái
  nhau) hoặc "Chưa đủ lần" (dưới 8 đợt).
- Cổ phiếu: VN100 hiện hành từ 2016, phần hơn kém VN-Index, chỉ khi mã giao dịch từ 10 tỷ đồng mỗi phiên. VN-Index: từ 2009; hai quy tắc về độ rộng, ngân hàng chỉ từ khi kho đủ mã.
- Các mã đi cùng nhau: phiên được cắt thành đợt h phiên, mỗi đợt là một quan sát (trung bình của quy tắc trừ trung bình thường), kiểm định t hai phía 5%. Giao diện ghi số lần khác biệt do
  may rủi khi thử nhiều quy tắc cùng lúc.
- Bảng nhỏ: theo xu hướng Dow của VN-Index so với mua rồi giữ; quyết định ở giá đóng cửa, có hiệu lực từ phiên sau, mỗi lần đổi mất 0,2%.
- Đỉnh, đáy (`domain/swings.py`): giá đóng cửa đảo chiều từ 10%; chỉ dùng điều đã biết vào ngày đó (có test).

## Chạy
`rule-checks-sync` ở lượt 08:30, mỗi tháng tính một lần (khoảng 1,5 phút tải nến VNDirect); chỉ giữ kết quả trong `data/rule-checks.json`. Dưới 80% số mã đọc được thì giữ kết quả cũ, báo lỗi và
sáng sau thử lại.

## Thêm Bài 03 (chủ sở hữu duyệt 27/12/2026)
- 11 quy tắc cổ phiếu: giá trên, dưới MA20, MA50, MA200; tuần xác nhận tăng, giảm; giá vượt MA10 tuần từ 15%; MA50 cắt lên, cắt xuống MA200. Nút lọc theo bài.
- Bảng nhỏ thêm sáu cách vào ra VN-Index theo MA, mỗi cách tính từ 2009 và riêng từ 2016; câu đầu chỉ nêu cách hơn mua rồi giữ ở cả hai giai đoạn. Giá trước ngày bắt đầu chỉ dùng để có đủ MA.
- Đã đo 27/12/2026: năm quy tắc phía xấu (giá dưới MA20, MA50, MA200, tuần xác nhận giảm, MA50 cắt xuống MA200) cho kết quả "Có"; năm quy tắc phía tốt "Không thấy"; giá vượt MA10 tuần 15%
  "Ngược lại". Không cách vào ra nào hơn mua rồi giữ ở cả hai giai đoạn: MA20 thành 7,59 so với 4,98 từ 2009, nhưng 2,29 so với 2,72 từ 2016.

## Thêm Bài 04 (chủ sở hữu duyệt 27/12/2026)
- 12 quy tắc cổ phiếu: bốn trường hợp MACD (dương hay âm, trên hay dưới Signal), "thập diện mai phục" ngày và tuần, đóng cửa vượt đỉnh cũ, chỉ râu nến vượt, đóng cửa dưới đáy cũ, đỉnh cũ
  thành hỗ trợ, thủng MA20 khi MACD âm hoặc dương. Ba cách vào ra VN-Index theo MACD.
- Mỗi mốc thêm tỷ lệ "giá cao hơn" của chính mã, cạnh mức thường, để đối chiếu câu "tỷ lệ thắng trên 80%" của bài.
- Phá đỉnh (`domain/breakouts.py`): phiên đầu đóng cửa qua đỉnh, đáy trong 250 phiên từ khi biết; râu nến chỉ tính khi trước đó chưa đóng cửa qua. Một phiên vượt hai đỉnh tính một lần.
- Đã đo 27/12/2026: MACD dương trên Signal có giá cao hơn 53% số lần sau 20 phiên, bình thường 52%; đóng cửa vượt đỉnh cũ hơn thường 1,35 điểm phần trăm sau 20 phiên (rõ), 1,65 sau 60 phiên
  (không rõ); thủng MA20 khi MACD âm kém 0,72 điểm sau 20 phiên (rõ); mai phục, đỉnh cũ thành hỗ trợ và râu nến không thấy khác biệt.

## Thêm Bài 05 (chủ sở hữu duyệt 27/12/2026)
- 10 quy tắc cổ phiếu (`domain/lesson_five.py`): dư địa dưới 15%, sát đáy cũ, sát đỉnh cũ (3%), nến nhỏ hoặc lớn khi tới đỉnh cũ (biên độ 3 phiên so với 20 phiên trước: dưới 0,8 hoặc trên 1,25 lần),
  ra khỏi kênh tuần dưới hoặc trên Key Level, hụt kênh tăng, hụt kênh giảm (kênh ngày qua ba điểm xoay trước, đi chưa tới 67% bề rộng), đỉnh cao dần lần thứ ba. Kênh tuần dựng lại từng tuần, điểm 0 trong 5 năm.
- Đã đo 27/12/2026: dư địa hẹp và sát đáy cũ kém ngày thường (rõ ở 20 và 60 phiên, yếu đi từ giữa 2021); hụt kênh giảm "Ngược lại" ở 20 phiên nhưng chỉ 3 trong 10 cách cắt đợt thấy rõ; bảy quy tắc còn lại "Không thấy".
- Không đưa vào vì không phải mốc mua bán: Fibonacci (1.703 nhịp điều chỉnh: quanh 38,2%, 50%, 61,8% có 95, 96, 88 lần dừng; quanh 35%, 44%, 68% có 99, 110, 99) và bội số bề rộng kênh.

## Thêm Bài 06 (chủ sở hữu duyệt 27/12/2026)
- 6 quy tắc cổ phiếu (`domain/lesson_six.py`). Nhịp điều chỉnh: sau sóng tăng từ 20%, chưa thủng đáy đầu sóng (đỉnh, đáy đảo chiều 10%). Nhịp rơi đầu: khi đáy đầu tiên được biết. Điểm vào 1, 2:
  phiên đầu đóng cửa vượt đường qua hai đỉnh thấp dần, hoặc vượt đỉnh thấp hơn đó, trong 120 phiên. Kiếm Thrust: điểm vào 1 khi MACD tuần đã xong dương và MACD ngày trên Signal.
- Góc 45° phụ thuộc cách kéo biểu đồ nên không đo được; thay bằng nhóm 1/3 mã tăng nhanh nhất và chậm nhất 60 phiên trong cùng ngày, chỉ những ngày có từ 30 mã.
- Đã đo 27/12/2026: cả sáu "Không thấy" ở 20 và 60 phiên. Số lần (20 phiên): nhịp rơi đầu 1.226, điểm vào 1 là 286, điểm vào 2 là 195, Kiếm Thrust 145, nhanh nhất 3.131, chậm nhất 2.899. Dời mốc cắt đợt
  10 cách, bốn quy tắc đầu không cách nào thấy rõ. Ba nhóm ít lần nên phép đo chỉ bắt được khác biệt lớn.

## Thêm Bài 07 (chủ sở hữu duyệt 27/12/2026)
- 6 quy tắc cổ phiếu (`domain/lesson_seven.py`): đóng cửa tuần vượt lên hoặc xuống dưới nến bản lề (ít nhất 3 tuần nằm trọn trong), còn trong nến bản lề ở tuần thứ 5, giá trên MA10 và MA10 trên MA20, đóng cửa dưới đáy
  bắt đầu của chuỗi từ hai đáy cao dần, vượt cạnh trên kênh điều chỉnh khi MACD ngày âm.
- Đã đo 27/12/2026: vượt lên nến bản lề "Ngược lại" (245 lần, kém 1,9 điểm % sau 20 phiên; rõ 5/5 cách dời mốc cắt đợt); còn trong nến bản lề "Có" (187 lần, kém 3,3 điểm % sau 60 phiên; 5/5); giá trên MA10 trên MA20 "Có" (3.230 lần,
  hơn 0,6 điểm % sau 20 phiên) nhưng chỉ rõ ở 3/5 cách và gần như chỉ trước 7/2021. Ba quy tắc còn lại "Không thấy"; đáy bắt đầu chỉ có 51 lần nên phép đo chỉ bắt được khác biệt lớn.
- Đã thử khoảng 20 cách đo trước khi chọn sáu quy tắc này, nên một vài kết quả có thể do may rủi. Không đưa vào: đếm sóng WXY (chưa có luật đếm máy làm được chắc chắn), Ichimoku (chính bài nói gây nhiễu và chậm với cổ phiếu riêng lẻ).

## Thêm Bài 08 (chủ sở hữu duyệt 27/12/2026)
- 10 quy tắc cổ phiếu (`domain/lesson_eight.py`, `domain/retest.py`) và 2 quy tắc VN-Index: thử lại đáy khối lượng thấp rồi vượt đỉnh hồi, vượt đỉnh cũ với khối lượng từ 2 lần, nhóm giao dịch nhiều và nhóm vừa vượt đỉnh cũ, nhóm vừa về sát
  đáy cũ, bộ lọc trung hạn (MACD tháng, MA50, MA200), MACD tuần cắt lên, cắt lên từ nhịp thứ hai, phiên tăng từ 5% với khối lượng từ 1,5 lần, hai nến phân phối trong 5 phiên; số mã tăng gấp 4 lần ở vùng thấp, số mã giảm gấp 4 lần
  khi đi ngang gần đỉnh.
- "Đầu ngành" và "trung bình" của bài thay bằng nhóm 1/3 theo giá trị giao dịch 60 phiên trước trong cùng ngày, chỉ những ngày có từ 30 mã. Nến phân phối: biên độ từ 2%, có lúc cao hơn hôm trước 1%, đóng cửa ở 40% dưới của nến, khối
  lượng từ 1,5 lần; bài nói đến buổi chiều nhưng ứng dụng chỉ có nến ngày.
- Hai quy tắc VN-Index so với các phiên khác ở cùng vị trí (vùng thấp, hoặc đi ngang gần đỉnh), không so với mọi phiên.
- Đã đo 27/12/2026: "Có" ở 20 phiên: thử lại đáy (88 lần, hơn 5,1 điểm %), vượt đỉnh khối lượng lớn (819, hơn 1,4), tăng áp đảo ở vùng thấp (38 phiên, hơn 2,2; đổi ngưỡng thì hầu như không còn rõ). "Ngược lại": nhóm vừa vượt đỉnh cũ (679,
  hơn 1,9 trong khi bài nói dễ hỏng). Tám quy tắc còn lại "Không thấy". Không quy tắc nào rõ ở 60 phiên.
- Không đưa vào: lợi nhuận tăng từ 15% ba quý liền (kho chỉ có số quý của mã theo dõi; đo trên 54 mã hơn 0,5 điểm % sau 20 phiên nhưng từ giữa 2021 không còn).

## Thêm Bài 09 (chủ sở hữu duyệt 27/12/2026)
- 12 quy tắc cổ phiếu (`domain/lesson_nine.py`): bốn chiến lược của bài đọc từ khung tuần và MACD tuần, từ 3 trong 4 dấu hiệu xấu (`domain/bad_signs.py`, dùng chung với Sáu bước trước khi mua), đi ngang và tăng rõ trong 60 phiên (`domain/sideways.py`),
  đóng cửa tuần dưới MA10 hoặc chỉ râu tuần thủng MA10, tăng dốc và lần đầu đóng cửa dưới MA10 ngày sau đó, về ngưỡng cũ hơn một năm sau 3 đáy thấp dần.
- Góc 60° đến 80° của bài thay bằng tăng từ 30% trong 20 phiên, vì góc trên biểu đồ đổi theo cách kéo giãn hình. "Từ 3 dấu hiệu xấu" không phải của bài mà của ứng dụng, chọn sau khi đã đo từng dấu hiệu trên cùng dữ liệu.
- Đã đo 27/12/2026, "Có": từ 3 dấu hiệu xấu (1.290 lần, kém 1,3 điểm % sau 20 phiên và 1,8 sau 60), đi ngang (3.752 lần, kém 0,8 và 1,4), đóng cửa tuần dưới MA10 (3.111 lần, kém 0,8 và 1,0), đều rõ ở cả 5 cách chia khoảng; tăng rõ (1.220 lần, hơn 1,1, chỉ ở 20 phiên);
  tăng dốc (568 lần, hơn 2,7 ở 20 phiên, rõ 4/5, 60 phiên rõ 2/5).
- "Ngược lại": tuần giảm khi MACD tuần dương (918 lần, kém 2,4 sau 60 phiên trong khi bài coi là chỗ chờ mua). Sáu quy tắc còn lại "Không thấy", trong đó có mua ngay, bán ngay, và bán khi thủng MA10 sau đợt tăng dốc.
- Danh sách là VN100 hiện tại nên các mã tăng mạnh rồi rớt nhóm không có mặt: kết quả của "tăng dốc" và "tăng rõ" vì vậy có thể đẹp hơn thực tế.

## Thêm RSI ngày (chủ sở hữu duyệt 28/12/2026)
- Hai quy tắc "Ngoài khóa", theo cách hiểu thường gặp: RSI ngày từ 70 (quá mua) thì kém, từ 30 trở xuống (quá bán) thì tốt. RSI 14 phiên, làm tròn như bảng ở Xu hướng; trạng thái, đọc mỗi 20 phiên.
- Đo 28/12/2026, 16 cách đọc chốt trước khi xem số (ngày và tuần: từ 70, từ 30 trở xuống, từ 70 rơi xuống, từ 30 vượt lên, trên 50, dưới 50; tháng: bốn mức), tuần và tháng chỉ tính kỳ đã xong; chênh lệch điểm % so với ngày thường, đã trừ VN-Index, 5 cách chia đợt:

| | Số lần | 20 phiên | 60 phiên | Từ giữa 2021 (20 / 60) |
|---|---|---|---|---|
| Ngày, từ 70 | 883 | +1,4 đến +1,9, rõ 5/5 | +1,5 đến +2,2, rõ 3/5 | +1,5 không rõ / +1,8 rõ |
| Ngày, từ 30 trở xuống | 338 | +0,9 đến +1,3, rõ 0/5 | +0,3 đến +1,5, rõ 0/5 | +2,5 rõ / +2,0 không rõ |
| Tuần, từ 70 | 1.219 | +1,2 đến +1,8, rõ 3/5 | +1,4 đến +2,0, rõ 0/5 | không rõ |
| Tuần, từ 30 trở xuống | 239 | +1,2 đến +1,8, rõ 0/5 | +1,8 đến +2,5, rõ 0/5 | không rõ |
| Tuần, dưới 50 | 3.669 | −0,7 đến −0,8, rõ 5/5 | −1,2 đến −1,5, rõ 2/5 | không rõ |

- RSI ngày từ 70: lệch ngày lấy mẫu 4, 8, 12, 16 phiên thì +0,4 đến +1,8 sau 20 phiên, rõ 3/4; 99% số lần giá cũng trên MA10 và MA10 trên MA20, so riêng trong nhóm đó vẫn +1,3 (rõ ở 20 phiên). RSI ngày từ 30 trở xuống đổi dấu khi lệch ngày lấy mẫu.
- 4 trong 32 phép so là rõ, riêng may rủi cho khoảng 1,6. Các lần cắt qua 70, 30 và khung tháng hầu như không rõ. H4, H1 chưa đo: kho nến giờ chỉ có khoảng một năm.
- Không thêm RSI tuần dưới 50: yếu dần từ giữa 2021, và thêm một quy tắc xấu làm lệch mức 5 quy tắc xấu riêng đã đo. RSI từ 70 vào bảng quy tắc ở bên tốt nên không đụng mức đó.

## Thêm RSI của khóa cao cấp, Bài 01 (chủ sở hữu duyệt 28/12/2026)
- Chín quy tắc, xem bước 4 của [2026-12-28-rsi-theo-bai-design.md](2026-12-28-rsi-theo-bai-design.md).

## Thêm MACD tuần và kênh Donchian của khóa cao cấp, Bài 02 (chủ sở hữu duyệt 28/12/2026)
- Tám quy tắc, xem bước 4 của [2026-12-28-phan-ky-macd-tuan-design.md](2026-12-28-phan-ky-macd-tuan-design.md).

## Thêm cường độ xu hướng của khóa cao cấp, Bài 03 (chủ sở hữu duyệt 28/12/2026)
- Tám quy tắc, xem bước 2 của [2026-12-28-nhip-chinh-design.md](2026-12-28-nhip-chinh-design.md). Nến tải thêm giá mở cửa; mã có phiên thiếu giá mở cửa thì không nêu các quy tắc cần Heiken Ashi.

## Thêm RSI vùng tranh chấp và RSI lúc phá đỉnh của khóa cao cấp, Bài 04 (chủ sở hữu duyệt 28/12/2026)
- Tám quy tắc, xem bước 2 của [2026-12-28-rsi-pha-dinh-design.md](2026-12-28-rsi-pha-dinh-design.md).

## Đã kiểm khi làm (tháng 12/2026, 100 mã)
- 15 quy tắc: không quy tắc nào "Có"; 3 "Ngược lại" (mua đuổi phiên bùng nổ, về sát đáy cũ, lên sát đỉnh cũ); 12 "Không thấy". Riêng may rủi cho khoảng 1,5 trong 30 phép so.
- Từ 2009, 1 đồng thành 5,02 khi mua rồi giữ; 4,48 khi ra lúc xu hướng giảm (4,18 từ khi giá trước 2009 cũng được dùng để nhận xu hướng); 2,20 khi chỉ giữ lúc xu hướng tăng.
- Hạn chế: VN100 là danh sách hôm nay (mã còn trụ lại); VN-Index chưa có cổ tức; chưa trừ phí cổ phiếu.

`domain/rule_checks.py`, `domain/swings.py`, `market/rule_checks.py`, `/internal/history-stats/rules`, `rule-checks.tsx`.

## Bổ sung 28/12/2026: "Cao cấp, Bài 05"
Mười một quy tắc về mô hình (hai đỉnh, hai đáy, vai đầu vai, tam giác, phân kỳ RSI ba lần, xác nhận sớm, nhịp lùi 0,5 đến 0,618), định nghĩa và số đo ở [2026-12-28-nhip-giam-tu-dinh-design.md](2026-12-28-nhip-giam-tu-dinh-design.md).

## Bổ sung 28/12/2026: "Cao cấp, Bài 06"
Mười hai quy tắc về đảo chiều (RSI lúc thủng, phân kỳ đi kèm mô hình, nến đảo chiều tuần và ngày, Stochastic tuần), định nghĩa và số đo ở [2026-12-28-cho-hoi-roi-ban-design.md](2026-12-28-cho-hoi-roi-ban-design.md).

## Bảng rút gọn (chủ sở hữu yêu cầu 28/12/2026)
Mặc định bảng chỉ hiện quy tắc có kết quả rõ ("Có", "Ngược lại", "Lẫn lộn"); nút "Tất cả" hiện đủ, dùng cùng bộ lọc theo bài. Khi đang ẩn thì ghi số quy tắc bị ẩn. Câu tổng kết và câu về may rủi phía trên vẫn tính trên mọi quy tắc,
để phần còn lại không bị đọc như kết quả thường gặp.

## Hai giai đoạn (chủ sở hữu yêu cầu 30/12/2026)
- Mỗi quy tắc, ở mỗi mốc 20 và 60 phiên, đo thêm trên hai phần: trước 01/07/2021 và từ ngày đó (`SPLIT`), xếp theo ngày gặp quy tắc, cùng phép kiểm định và cùng mức tối thiểu 8 đợt. Lưu ở `periods.before`,
  `periods.since` (số lần, số đợt, trung bình hơn kém, kết luận). Tệp cũ chưa có `periods` vẫn đọc được, trang ẩn phần này.
- Kết luận chung, "Quy tắc rõ", nhắc Telegram và các khối khác không đổi: vẫn tính trên cả giai đoạn.
- Trang: mỗi ô có "trước 7/2021" và "từ 7/2021"; một câu tổng kết; nút "Hai giai đoạn trái nhau" lọc quy tắc mà ở cùng một mốc cả hai phần đều rõ và trái nhau.
- Chọn 7/2021 vì các phép đo trước đã dùng mốc này; không dò mốc nào cho kết quả đẹp nhất.
- Đã đo 30/12/2026 (204 quy tắc, 390 phép so đủ lần ở cả hai phần; riêng may rủi cho khoảng 0,5 lần trái nhau): ba quy tắc trái nhau, cả ba đang đọc là "Không thấy".
  Thập diện mai phục ngày (20 phiên: +0,95 rồi −1,67 điểm %), xác nhận sớm thủng đáy nhỏ (20 phiên: −2,03 rồi +2,85), điểm mua vàng (20 phiên: +2,47 rồi −1,96; 60 phiên: +2,46 rồi −2,24).
- Nhãn "hai giai đoạn trái nhau" (chủ sở hữu chọn 30/12/2026) đi cùng quy tắc ở nơi nó được nêu: cột Kết luận của trang này cho mọi quy tắc như vậy, và Trạng thái MACD cho thập diện mai phục (số lấy từ
  tệp kết quả, tháng nào hết trái nhau thì nhãn tự mất) và điểm mua vàng (số đo cố định ngày 30/12/2026). Xác nhận sớm chỉ được nêu ở trang này.
- Trong 67 quy tắc rõ, 18 không còn rõ khi chỉ tính trước 7/2021 và 46 khi chỉ tính từ 7/2021, dù phần sau có nhiều đợt hơn. Phần sau vẫn cùng chiều với cả giai đoạn ở 87 trong 90 phép so, nhưng mức hơn kém
  đứng giữa chỉ bằng 0,7 lần cả giai đoạn (phần trước 1,4 lần). Sáu quy tắc rõ và cùng chiều ở cả hai phần.

## Nhiều điểm bắt đầu (chủ sở hữu yêu cầu 30/12/2026, `feat/nhieu-diem-bat-dau`)
- Trước đây thời gian chỉ được chia thành đợt từ một điểm bắt đầu; dời điểm đó thì 102 trong 452 phép so đổi giữa rõ và không rõ. Nay mỗi quy tắc cổ phiếu, ở mỗi mốc và mỗi giai đoạn, được chia từ 20 điểm bắt đầu cách đều (`CUTS`): mỗi 1 phiên ở mốc 20, mỗi 3 phiên ở mốc 60.
- "Rõ" khi hơn một nửa số cách chia (từ 11/20) cho khác biệt rõ ở mức 5% và cùng chiều với mức trung bình. Mức hơn kém là trung bình các cách chia; số đợt là của cách chia ở giữa. Hơn một nửa số cách chia có dưới 8 đợt thì "Chưa đủ lần".
- Các cách đã xét: 5 điểm (36 phép so còn đổi khi dời gốc), 10 điểm (16), 20 điểm (6, đã chọn); đòi từ 14/20 thì ổn định hơn chút nhưng bỏ thêm các quy tắc rõ ở đa số cách chia.
- Quy tắc VN-Index không đổi: phép đo đó đếm từng lần gặp tách nhau, không chia đợt. Ngày lấy mẫu của trạng thái kéo dài (mỗi 20 phiên) cũng chưa đổi.
- Lưu thêm `cuts`, `clear` ở cả giai đoạn; bảng ghi "rõ ở 14/20 cách chia". Tệp cũ chưa có vẫn đọc được.
- Tác động đã đo 30/12/2026 (VN100 từ 2016): quy tắc cổ phiếu có kết quả rõ từ 75 còn 68. Quy tắc trái nhau ở hai giai đoạn từ ba còn một (thập diện mai phục ngày). Điểm mua vàng trước 7/2021 hơn 3,0 và 2,6 nhưng không rõ, từ đó kém 1,6 và 1,9, rõ: nhãn ở Trạng thái MACD đổi theo.
- Các số đo cố định ở những dòng dưới biểu đồ vẫn theo cách chia cũ, trừ Khoảng trống giá và điểm mua vàng.

## Quy tắc sát ngưỡng (chủ sở hữu chọn 30/12/2026, `feat/quy-tac-sat-nguong`)
- Một quy tắc cổ phiếu là sát ngưỡng khi mốc rõ nhất của nó rõ ở 9 đến 12 trong 20 cách chia (cần từ 11). Mốc kia rõ từ 13 thì kết luận không treo vào ngưỡng nữa. Chưa đủ lần, quy tắc VN-Index và tệp cũ chưa có `clear` thì không xét. Tính ở giao diện (`isNear` trong `rule-checks.tsx`), tệp kết quả không đổi.
- Hiện "sát ngưỡng, dễ đổi" dưới kết luận, một câu đếm và bộ lọc "Sát ngưỡng (n)", gồm cả quy tắc đang ghi là không thấy. Kết luận, bảng Quy tắc rõ, mức 5 và tin Telegram không đổi.
- Đã đo: tính lại 226 quy tắc cổ phiếu ở sáu thời điểm (cuối tháng 7 đến 11 và 29/12/2026), so từng cặp liền nhau. 32 lần đổi giữa rõ và không rõ trong 1.130 lượt.

| Khoảng xét | Quy tắc mỗi lần | Đổi ở lần sau | Bắt được |
|---|---|---|---|
| 10 đến 11 | 7 | 31% | 11/32 |
| 9 đến 12 (đã chọn) | 16 | 22% | 18/32 |
| 8 đến 13 | 20 | 22% | 22/32 |
| 5 đến 16 | 36 | 15% | 28/32 |

- Ngoài khoảng 9 đến 12 còn 14 lần đổi trong 1.050 lượt, khoảng 1%. Ngày 30/12/2026 có 17 quy tắc sát ngưỡng, 6 đang ghi là rõ.
