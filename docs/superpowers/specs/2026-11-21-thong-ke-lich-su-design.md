# Thống kê lịch sử (21/11/2026)

Chủ sở hữu duyệt ngày 21/11/2026 (kaizen từ FireAnt Quant AI). Trang mới **Thống kê lịch sử** trong nhóm "Vĩ mô & thị trường".

## Nguyên tắc chung
- Mỗi phiên quá khứ được xếp theo trạng thái **đã biết ngay hôm đó** (không dùng số của tương lai), rồi xem VN-Index H phiên sau.
  H chọn được: 20, 60, 120, 250 phiên.
- Mỗi nhóm ghi: số mẫu, **số khoảng không chồng lấn** (các ngày cách nhau ít nhất H phiên, chọn từ sớm nhất), trung bình, trung vị,
  tỷ lệ tăng, và thống kê t **chỉ trên các khoảng không chồng lấn**. Các khoảng của những ngày liền nhau gối lên nhau, nên t trên mọi
  mẫu phóng đại bằng chứng.
- Cột "Độ tin cậy" nói thẳng: dưới 5 khoảng độc lập là "rất ít"; |t| dưới 2 là "chưa rõ khác 0".
- Chỉ mô tả quá khứ; không dự báo, không khuyến nghị. Kết quả giữ trong bộ nhớ 1 giờ.

## Mua ở mức P/E này thì sau đó thường ra sao?
- P/E VN-Index (VNDirect, từ 12/2017). Mỗi ngày xếp theo vị trí P/E so với 5 năm trước chính ngày đó (cần ít nhất 250 phiên), vào 5
  nhóm 20%: rẻ nhất, rẻ, giữa, đắt, đắt nhất. Khác FireAnt (chia theo toàn bộ lịch sử), để không dùng số của tương lai; vì vậy khoảng
  P/E của các nhóm gối lên nhau và được ghi kèm.
- Biểu đồ chấm (một ngày trong năm) P/E lúc đó so với VN-Index H phiên sau, đường xu hướng bình phương nhỏ nhất và R²; vạch dọc là P/E
  hôm nay. Nhóm của hôm nay tô đậm.

## Kiểm tra ngưỡng Đèn tín hiệu rủi ro vĩ mô
- Bốn đèn có lịch sử dài: giá dầu (từ 1986), USD rộng (từ 2006), lợi suất Mỹ 10 năm, P/E VN-Index. Mức của mỗi ngày tính bằng chính
  hàm của Đèn tín hiệu với ngưỡng đã duyệt; một phiên VN-Index lấy mức của ngày đo gần nhất trong 7 ngày trước nó.
- Bảng theo mức Bình thường / Cảnh báo / Nguy hiểm và "Mọi lúc"; mức hôm nay tô đậm; ghi "có từ …".
- Kết quả đầu tiên (21/11/2026, H = 60): đèn dầu đỏ đi kèm VN-Index **tăng** trung bình 11,2% (28 khoảng độc lập); đèn USD đỏ đi kèm
  −5,7% (11 khoảng). Chủ sở hữu tự quyết có chỉnh ngưỡng hay không.

## Lịch sử vĩ mô dài (nguồn đã kiểm 21/11/2026)
- **World Bank, Global Economic Monitor** (API mở, không khóa; robots.txt 404): theo tháng từ 01/2010, chậm khoảng 4 tháng —
  CPI Việt Nam % so cùng kỳ, sản xuất công nghiệp (điều chỉnh mùa vụ), tỷ giá USD/VND bình quân tháng, xuất khẩu hàng hóa (điều chỉnh
  mùa vụ). Lưu `wb_vn_*` trong kho vĩ mô.
- **FRED DGS10**: lợi suất Mỹ 10 năm từ 1962 (`us10y_long`), ghép với chuỗi gần đây (trùng khớp trên các ngày chung).
- `macro-sync` đọc các chuỗi này **mỗi tuần một lần**; lỗi thì lượt sau đọc lại. Đọc lỗi mà còn số trong hạn (tháng: 200 ngày,
  DGS10: 10 ngày) là "trễ".
- **Lãi suất trong nước: không có nguồn lịch sử công khai** (NHNN trả 403, IMF trả 502 lúc kiểm). Không lưu, không thay thế; trang ghi rõ.

## Trạng thái vĩ mô: hai điều kiện (2×2)
- 8 điều kiện có/không: lạm phát (CPI) tăng so với 3 tháng trước; tỷ giá USD/VND tăng hơn X% trong 3 tháng (X: 0,5 / 1 / 2 / 3%);
  sản xuất công nghiệp tăng (so cùng kỳ) nhanh hơn trung bình 12 tháng; xuất khẩu 3 tháng tăng so cùng kỳ; giá dầu, USD rộng, lợi suất
  Mỹ 10 năm tăng trong 3 tháng; P/E VN-Index trên trung vị 5 năm.
- **Biết từ khi nào:** CPI, sản xuất công nghiệp, xuất khẩu tháng M từ ngày 10 tháng sau (lịch công bố của Tổng cục Thống kê); tỷ giá
  bình quân tháng từ ngày 1 tháng sau; số ngày của FRED từ hôm sau; P/E cùng ngày. Một phiên lấy trạng thái mới nhất đã biết, nếu
  không cũ quá 130 ngày (số tháng, vì World Bank chậm khoảng 4 tháng) hoặc 10 ngày (số ngày).
- Chủ sở hữu chọn A và B; bảng 4 ô (A có/không × B có/không) và "Mọi lúc"; ô của hôm nay tô đậm, chỉ khi phiên mới nhất biết đủ cả
  hai. Bảng "Vĩ mô hôm nay" ghi từng điều kiện, số liệu tháng hay ngày nào, có từ khi nào. Biểu đồ VN-Index theo tuần, tô các giai
  đoạn cả A và B cùng đúng.

## Câu tóm tắt ở đầu trang (duyệt 21/11/2026)
- Một đoạn ngắn viết **theo mẫu cố định từ chính các số trên trang, không dùng AI**, tính lại theo số phiên đang chọn:
  1. P/E VN-Index hôm nay thuộc nhóm nào; trong quá khứ nhóm đó đi kèm VN-Index H phiên sau trung bình bao nhiêu (so với mọi lúc),
     tăng ở bao nhiêu % số lần, và độ tin cậy nói thẳng: dưới 5 khoảng không chồng lấn là "quá ít"; |t| dưới 2 là "chênh lệch chưa rõ";
     còn lại ghi số khoảng và t.
  2. Đèn nào trong 4 đèn có lịch sử dài đang không ở mức bình thường, và lịch sử của mức đó; nếu cả 4 bình thường thì nêu tên 4 đèn
     (để không lẫn với 9 đèn của trang Vĩ mô).
  3. Vĩ mô hôm nay: bao nhiêu điều kiện đã biết đang đúng (ngưỡng tỷ giá 1%), kể tên, và số điều kiện chưa biết.
- Kết thúc bằng "Chỉ mô tả quá khứ, không phải dự báo hay khuyến nghị."
## 500 phiên, rủi ro trong kỳ, Sau một cú sốc thì sao? (chủ sở hữu, 21/11/2026)
- Thêm kỳ 500 phiên (khoảng 2 năm). Nhóm có dưới 5 khoảng không chồng lấn thì không hiện số, ghi "không đủ dữ liệu cho kỳ này"
  (cờ `enough`); câu tóm tắt cũng không đọc số của nhóm đó.
- Mỗi nhóm thêm: Xấu thường gặp (P10) và Tốt thường gặp (P90) của VN-Index H phiên sau (phân vị bao gồm hai đầu, trên mọi mẫu);
  Giảm sâu nhất trong kỳ: mức thấp nhất của VN-Index trong H phiên sau so với ngày vào (0 nếu không xuống dưới), trung vị và tệ nhất.
- "Sau một cú sốc thì sao?", trên toàn bộ lịch sử VN-Index, mỗi loại kèm số lần, ngày gần nhất, cờ hôm nay và hàng "Mọi lúc":
  - giảm từ 3% trong một phiên;
  - giảm 5 phiên liền (phiên giảm thứ 5 của chuỗi);
  - cắt xuống trung bình 200 phiên (phiên đầu tiên đóng cửa dưới đường, phiên trước ở trên hoặc bằng);
  - giảm 20% từ đỉnh 52 tuần (đỉnh 250 phiên gần nhất; phiên đầu tiên vượt ngưỡng). Đỉnh mọi thời đại cho quá ít lần (5 lần từ 2000)
    nên dùng đỉnh 52 tuần.

## Cú sốc chồng cú sốc và Cú sốc hôm nay (chủ sở hữu, 21/11/2026)
- Cú sốc chồng cú sốc: giảm từ 3% trong một phiên và giảm 5 phiên liền, mỗi loại tách theo VN-Index ngày đó đang dưới / trên (hoặc bằng)
  trung bình 200 phiên, và đã giảm 20% từ đỉnh 52 tuần; cùng các cột như mọi bảng, kèm hàng "Mọi lúc".
- Cú sốc hôm nay: khi phiên mới nhất có cú sốc, câu tóm tắt đầu trang thêm một câu; ảnh chụp phiên (`data/brief/`) lưu mục `shocks`
  (kỳ 60 phiên) và bản tin trên web cùng Telegram 15:30 thêm một dòng sau dòng Mỹ. Câu viết theo mẫu, không dùng AI:
  tên cú sốc, rồi lịch sử của nó (số lần từ năm có dữ liệu, số khoảng không chồng lấn, trung bình so với mọi lúc, xấu thường gặp P10,
  giảm sâu nhất trong kỳ trung vị). Khi một nhóm tách hẹp hơn cũng đúng hôm nay và có đủ khoảng độc lập thì đọc nhóm đó
  (ưu tiên "đã giảm 20% từ đỉnh"); nhóm không đủ dữ liệu thì ghi "không đủ dữ liệu cho kỳ này", không đọc số.
  Không có cú sốc thì không có dòng. Kết thúc bằng "Chỉ mô tả quá khứ, không phải dự báo."

## Độ tin cậy so với các lúc còn lại (kaizen, chủ sở hữu duyệt 22/11/2026)
- Kiểm trên dữ liệu thật 22/11/2026: 16 nhóm có |t| ≥ 2 so với 0, nhưng không nhóm nào khác "Mọi lúc" (Welch). VN-Index tăng dần theo
  thời gian nên trung bình gần như nhóm nào cũng trên 0; câu hỏi đúng là nhóm có khác các phiên còn lại không.
- Mỗi nhóm (P/E, đèn, cú sốc, cú sốc chồng cú sốc, bảng 2×2) được so với **các phiên còn lại của cùng bảng**: thống kê t Welch trên khoảng
  không chồng lấn của cả hai bên; ngưỡng là t hai phía 5% theo bậc tự do (ví dụ 6 khoảng cần 2,57; nhiều khoảng gần 1,96), không cố
  định 2. Một bên dưới 5 khoảng thì "chưa so được". Hàng "Mọi lúc" là mốc so sánh.
- **Hai nửa lịch sử**: khoảng của nhóm chia đôi theo thời gian; mỗi nửa so với các lúc còn lại của cùng giai đoạn. Cùng chiều ở hai nửa:
  "ổn định ở hai nửa lịch sử"; ngược chiều: "nhưng đổi chiều giữa hai nửa lịch sử". Chỉ nói khi nhóm khác rõ.
- **Nhiều phép kiểm**: trang ghi số nhóm đã so ở kỳ đang chọn và khoảng 5% số đó vẫn vượt ngưỡng do ngẫu nhiên; câu tóm tắt cũng ghi.
- Câu tóm tắt đọc phép kiểm này cho nhóm P/E hôm nay và cho đèn đang không bình thường.
- Dòng Cú sốc hôm nay (trang, bản tin web, Telegram 15:30) thêm kết luận của phép kiểm sau "giảm sâu nhất trong kỳ trung vị", ví dụ
  "; chưa rõ khác các lúc còn lại (t = 0,84, cần 2,20)" (chủ sở hữu duyệt 22/11/2026). Ảnh chụp phiên lưu trước 22/11/2026 không có phép
  kiểm nên dòng của chúng giữ như cũ.
- Kết quả đầu tiên (22/11/2026): kỳ 20 phiên 2/27 nhóm khác rõ, 60 phiên 1/25, 120 phiên 1/23, 250 và 500 phiên 0, gần với số do ngẫu nhiên.

## Chia tab (chủ sở hữu duyệt 29/12/2026)

Trang xếp dọc 11 khối và tải mọi khối ngay khi mở. Chia thành năm tab theo câu hỏi người đọc mang đến, cùng khung với Danh mục, Vĩ mô
([spec](2026-12-27-tab-danh-muc-vi-mo-design.md)).

| Tab (đường dẫn) | Khối, theo thứ tự |
|---|---|
| Mua lúc này (`#mua-luc-nay`, mở đầu tiên) | Mua ở mức P/E này thì sau đó thường ra sao; Rẻ như 2022, nhưng khác gì |
| Vĩ mô & cú sốc (`#vi-mo`) | Sau một cú sốc; Trạng thái vĩ mô: hai điều kiện; Kiểm tra ngưỡng Đèn |
| Chu kỳ VN-Index (`#chu-ky`) | Chu kỳ bằng ngày thật; Các lần MA50 cắt MA200; Độ trễ khi xác nhận đỉnh, đáy; Các đợt Stochastic tháng cao |
| Cách mua (`#cach-mua`) | Mua một lần, mua đều hay mua thêm khi giảm sâu |
| Kiểm chứng quy tắc (`#kiem-chung`) | Kiểm chứng quy tắc kỹ thuật |
| Tất cả (`#tat-ca`) | Mọi khối, thứ tự như trước khi chia |

- Câu tóm tắt hôm nay luôn ở trên thanh tab. Nút chọn số phiên nhìn tới chỉ hiện ở tab có khối dùng đến nó (Mua lúc này, Vĩ mô & cú sốc,
  Tất cả) và là một lựa chọn chung cho các tab đó.
- Khối chỉ tải khi tab của nó được mở lần đầu, rồi được giữ khi chuyển tab. Không đổi số, nội dung hay API của khối nào.
