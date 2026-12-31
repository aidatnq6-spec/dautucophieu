# Mã theo dõi theo các quy tắc có kết quả rõ (27/12/2026)

Chủ sở hữu chọn ngày 27/12/2026: một bảng cho biết mỗi mã theo dõi đang khớp quy tắc nào trong số quy tắc đã đo có kết quả rõ, thay vì mở từng khối.

## Cách tính (`market/clear_rules.py`, `/internal/trend/clear-rules`, trang Xu hướng)
- Quy tắc lấy từ `data/rule-checks.json` lúc xem: quy tắc cổ phiếu có kết luận "Có" hoặc "Ngược lại" ở 20 hoặc 60 phiên. Tốt hay xấu theo dấu của chênh lệch đo được, không theo lời bài. Quy tắc rõ hai chiều ngược nhau ở hai mốc thì bỏ.
- Mã đang khớp hay không do chính đoạn code đo hằng tháng trả lời (`domain/rule_checks.matches_now` gọi `_moments` tại phiên cuối), nên hai nơi không thể hiểu quy tắc khác nhau. Có test cắt dữ liệu ở nhiều phiên và so với phép đo.
- Trạng thái (giá dưới MA50, tuần giảm…) phải đang có ở phiên cuối; sự kiện (cắt, vượt, thủng) tính trong số phiên mà kết quả còn rõ, kèm ngày.
- Nhóm quy tắc phải so với cả nhóm VN100 (`COMPARED`) không xét được cho từng mã; bảng nêu tên chúng.
- Giá đóng cửa từ kho dài hạn; cao, thấp, khối lượng từ nến ngày của biểu đồ, phiên mới từ kho giá, quy theo tỷ lệ với giá đóng cửa cùng ngày. Thiếu nến trong 300 phiên gần nhất thì chỉ xét quy tắc theo giá đóng cửa và nêu tên mã.
- Quy tắc mà từ nửa số mã trở lên cùng khớp (khi có từ 10 mã) là quy tắc chung: liệt kê một lần ở đầu, trong bảng chỉ đếm.
- Lần tính đầu của cả danh sách mất hơn 10 giây, sát mức 15 giây mà web ngắt. Vì vậy kết quả của từng mã được giữ trong bộ nhớ đến khi giá của mã đó hoặc việc tuần đã xong thay đổi (trước 31/12/2026: giữ 10 phút); hai lượt gọi cùng lúc chỉ tính một lần. Ứng dụng tự tính sẵn sau khi khởi động, ngay khi lượt 20:00 lưu bảng mới (nhìn thư mục `data/clear-rules/` mỗi 15 giây) và mỗi 20 phút. Trang gặp lúc bảng đang được tính thì tự hỏi lại, tối đa ba lần, rồi mới báo lỗi; khối Phá đỉnh, thủng đáy cũng vậy (chủ sở hữu duyệt 31/12/2026).

## Thay đổi so với phiên trước (chủ sở hữu chọn ngày 27/12/2026)
- Lượt 20:00, sau kho giá dài hạn (`clear-rules-save`), lưu quy tắc từng mã theo dõi đang khớp vào `data/clear-rules/<phiên>.json`, giữ 250 phiên; nhật ký chỉ ghi số đếm.
- Khối so với bảng gần nhất trước phiên đang xem: trạng thái mới có hoặc đã hết, sự kiện xảy ra sau phiên đó. Sự kiện chỉ cũ dần đi thì không gọi là hết.
- Không so mã hoặc quy tắc chỉ có ở một bên (mã mới theo dõi, quy tắc đổi khi sang tháng), và quy tắc cần nến khi một bên thiếu nến.

## Đã đo: quy tắc chung và quy tắc riêng (chủ sở hữu chọn ngày 27/12/2026)
- 100 mã VN100 hiện tại từ 2016. Mỗi phiên, tính phần mã đang khớp từng quy tắc (sự kiện tính trong số phiên mà kết quả còn rõ); từ một nửa trở lên là lúc quy tắc chung. Ở mỗi lúc, so mã khớp với mã không khớp trong cùng khoảng thời gian, phần hơn kém VN-Index.
- 21 phép so (quy tắc và mốc 20 hoặc 60 phiên) có đủ 8 khoảng ở cả hai lúc: còn rõ 12 khi riêng, 3 khi chung (đóng cửa tuần dưới MA10 ở 20 phiên; giá trên MA10 trên MA20 ở cả hai mốc). Tính mọi phép so đủ khoảng khi riêng thì rõ 29 trong 38.
- Lúc chung có ít khoảng hơn (9 đến 114, so với 17 đến 131), và vài quy tắc có chênh lệch cỡ như lúc riêng mà vẫn chưa rõ (MACD âm dưới Signal: −1,8 và −2,0 điểm %), nên kết luận là chưa thấy, không phải không có.
- Ngưỡng một nửa chọn trước khi đo và không thử ngưỡng khác. Vì vậy bảng giữ cách tách quy tắc chung ra và chỉ thêm lời nói rõ điều này.

## Trên thẻ Sáu bước trước khi mua (chủ sở hữu chọn ngày 27/12/2026)
- `/internal/trend/clear-rules/<MÃ>`: quy tắc riêng của mã đang xem, tốt và xấu; quy tắc chung chỉ đếm. Chung hay riêng luôn lấy theo danh sách theo dõi, kể cả khi mã nằm ngoài danh sách.
- Tải riêng, sau khi các bước đã hiện, vì lần tính đầu mất vài giây.

## Đã đo: số quy tắc xấu riêng (chủ sở hữu chọn ngày 27/12/2026)
- 100 mã VN100 từ 2016, 9.249 mẫu cách nhau 20 phiên; so các nhóm trong cùng khoảng thời gian, phần hơn kém VN-Index.
- Từ 5 quy tắc xấu riêng so với còn lại: −1,3 điểm % sau 20 phiên, −3,0 sau 60, rõ cả hai. Quy tắc được chọn trên chính dữ liệu này nên có phần tự khen mình.
- Chọn quy tắc bằng dữ liệu trước 7/2021 rồi thử trên giai đoạn sau (6.039 mẫu): từ 5 còn −0,9 sau 20 phiên (rõ), −2,4 sau 60 (không rõ). Từ 3 so với dưới 3: −0,5 và +0,5, không rõ. Chọn bằng nửa sau thử nửa trước thì chỉ có 6 mẫu từ 5 quy tắc, không nói được.
- Vì vậy bảng chỉ đưa mã có từ 5 quy tắc xấu riêng lên đầu, còn lại xếp theo tên.
- Chỉ quy tắc của khóa trung cấp ("Bài …") được đếm vào mức 5; quy tắc thêm sau (RSI) được nêu nhưng không đếm (chủ sở hữu duyệt 28/12/2026).

## Nhắc qua Telegram (chủ sở hữu chọn ngày 27/12/2026)
- `own-rule-alerts` (`services/own_rule_alerts.py`), lượt 20:00 ngay sau khi lưu bảng: một tin gộp khi mã đang nắm có từ 5 quy tắc xấu riêng, sau 20 tối đã lưu đều dưới 5. Tin nêu tên các quy tắc và nói rõ giới hạn của số đo.
- Chỉ nhắc khi đã lưu đủ 20 bảng trước đó. Mã chưa có trên bảng nào trước đó, hoặc các bảng trước thiếu nến của mã, thì không coi là vừa chạm mức. Tin Telegram không nhận thì tối sau gửi lại nếu mã vẫn ở mức đó. Tin vượt giới hạn 4.096 ký tự của Telegram thì chỉ nêu mã và số quy tắc.
- Diễn tập tối 27/12/2026 trên giá thật, coi cả 59 mã theo dõi là đang nắm: với một bảng trước đó thì ngày 21/12 báo 11 mã cùng lúc; với đủ 20 bảng thì 25 phiên có 18 lượt nhắc, nhiều nhất 4 mã một tối. Các bảng trước 25/12 được dựng lại một lần từ giá đã lưu, cắt theo từng phiên.
- Đã đo các kiểu nhắc (VN100 từ 2016, số lần một năm mỗi mã, chênh lệch sau 20 và 60 phiên): mỗi khi thêm một quy tắc xấu riêng 64 lần, −0,4 và −0,6 (rõ trên toàn bộ, không rõ ở giai đoạn thử); chạm 3 sau 20 phiên yên 1,8 lần, không rõ; chạm 5 sau 20 phiên yên 2,2 lần, −0,4 và −0,5, không rõ; chạm 6 thì 2,0 lần, −0,8 (rõ) và −1,0 (không rõ), không rõ ở giai đoạn thử.
- Vì vậy không kiểu nhắc nào báo trước được giá; mức 5 được chọn vì là trạng thái duy nhất còn rõ khi thử ngoài mẫu và số tin ít. Tin là lời nhắc xem lại.

## Rút gọn khối ở tab Đã đo được (chủ sở hữu duyệt ngày 28/12/2026)
- Đo ở phiên 25/12/2026, 59 mã: bảng in 203 quy tắc riêng, mỗi quy tắc từ 2 dòng (Bài 05, 06 cao cấp chỉ góp 4); cột "tốt" có 24; phần thay đổi có 23 dòng, 11 của quy tắc chung.
- Mỗi mã một dòng đếm ("5 xấu, thêm 2 không tính vào mức 5 · 1 tốt"); bấm vào hiện đủ từng quy tắc, con số, ngày và ghi chú, xấu trước tốt sau. Mã từ 5 quy tắc xấu riêng mở sẵn. Nút "Mở tất cả" mở hết, "Thu gọn" về như ban đầu.
- Phần thay đổi hiện sẵn quy tắc riêng; quy tắc chung thu vào một dòng bấm có số đếm.
- Cách tính, thứ tự mã, tin Telegram, thẻ Sáu bước và Kiểm tra trước khi mua giữ nguyên.

## Quy tắc không còn rõ từ 7/2021 (chủ sở hữu chọn 30/12/2026)
- Quy tắc được ghi "không còn rõ từ 7/2021" khi, ở mọi mốc đang có kết quả rõ, phần từ 01/07/2021 của Kiểm chứng quy tắc kỹ thuật đo đủ lần mà không rõ (`faded_from` trong `clear_rules`). Chưa đủ lần thì không ghi.
- Hiện cạnh quy tắc ở bảng, phần thay đổi, quy tắc chung, thẻ Sáu bước, Kiểm tra trước khi mua, và trong tin Telegram (từng quy tắc, và số quy tắc như vậy ở dòng của mã).
- Tin Telegram về mã chỉ có 0 hoặc 1 quy tắc còn rõ ghi thêm "Phần lớn dựa vào quy tắc đã yếu." ở dòng của mã.
- Chỉ là ghi chú: mức 5, thứ tự bảng và lúc nhắc không đổi.
- Đã đo 30/12/2026 (98 mã VN100, dựng lại từng tối từ 2017, một năm gần nhất, số lần nhắc mỗi mã): hiện nay 18 quy tắc mức 5 là 2,38; chỉ đếm 6 quy tắc còn rõ thì mức 5 là 0,03, mức 4 là 0,30,
  mức 3 là 1,63, mức 2 là 2,78. Trong 229 lượt nhắc hiện nay, 70 lượt chỉ có 0 hoặc 1 quy tắc còn rõ.
- Không đổi cách đếm: từ 7/2021 mã vừa chạm mức 3 kém 1,0 điểm % sau 20 phiên (rõ; hiện nay 0,2, không rõ), nhưng 6 quy tắc được chọn trên chính giai đoạn đó và 36 trong 150 bộ 6 quy tắc ngẫu nhiên cho
  kết quả bằng hoặc tốt hơn. Chọn quy tắc bằng dữ liệu trước 4/2024 rồi đo từ đó: mức 3 kém 0,3, hiện nay kém 0,5, đều không rõ (phần thử ngắn, chỉ bắt được khác biệt lớn).

## Không làm
- Không có điểm tổng, không xếp hạng mua bán: các quy tắc trùng nhau nhiều, chênh lệch nhỏ, và so nhiều quy tắc cùng lúc thì vài kết quả rõ là do may rủi.

## Danh sách sau khi chia thời gian từ 20 điểm bắt đầu (30/12/2026)
- Quy tắc xấu tính vào mức 5 từ 18 còn 16 (thử trên giá cũ hơn một phiên là 15: thủng MA20 khi MACD dương nằm sát ngưỡng, rõ ở 11 trong 20 cách chia sau 60 phiên): bỏ sát đáy cũ, hụt kênh giảm, MACD âm dưới Signal; thêm vượt cạnh trên kênh điều chỉnh khi MACD ngày còn âm (`break_line_neg`). Mức 5 và cách nhắc không đổi.
- Dựng lại từng tối từ 2017: số lần chạm mức 5 sau 20 phiên yên từ 1.483 còn 1.351. Lúc vừa chạm, so với phiên dưới mức 5 cùng xu hướng và đà giá: −0,8 điểm % sau 20 phiên (rõ 4/5) và −1,3 sau 60 (rõ 5/5); danh sách cũ −0,2 và −0,7, không rõ. Quy tắc được chọn trên chính dữ liệu này nên có phần tự khen mình;
  chỉ tính trước 7/2021 thì −0,5 và −1,1, không rõ; từ 7/2021 −1,0 (rõ 5/5) và −1,4 (rõ 3/5).
- Tin Telegram nêu số đo lúc vừa chạm mức ở trên, kèm hai giới hạn của nó (chủ sở hữu duyệt 30/12/2026); trước đó tin viết là chưa thấy báo trước giá.
- Đo lại với đúng 16 quy tắc đang chạy (98 mã, giá đến 29/12/2026): lúc vừa chạm mức 5, so với phiên dưới mức 5 cùng xu hướng và đà giá: −0,7 điểm % sau 20 phiên (rõ 4/5) và −1,3 sau 60 (rõ 5/5); trước 7/2021 −0,5 và −1,1, không rõ. Tin Telegram dùng hai số này.
- Đang ở mức 5, câu số đo của bảng (44.140 lượt, mỗi mã cách 4 phiên, chia thời gian từ 20 điểm bắt đầu): kém mã dưới mức 5 là 1,3 điểm % sau 20 phiên và 2,6 sau 60, kém mã cùng xu hướng 1,0 và 1,5, đều rõ 20/20.
  Chọn quy tắc chỉ bằng phần trước 7/2021 (18 quy tắc) rồi thử từ đó: −0,9 (rõ 20/20) và −1,1 (rõ 0/20); ở giai đoạn thử, 1 đến 4 quy tắc so với 0 là 0,0 và +0,6, 3 đến 4 so với dưới 3 là −0,1 và +0,3, không rõ.
