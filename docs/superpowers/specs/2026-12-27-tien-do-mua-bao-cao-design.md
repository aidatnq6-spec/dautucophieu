# Tiến độ mùa báo cáo (trước mùa quý 4/2026)

Chủ sở hữu duyệt ngày 27/12/2026. Cần xong trước khoảng 15/01/2027.

## Để làm gì

Từ giữa tháng 1 đến đầu tháng 2, báo cáo quý 4 ra dồn trong vài ngày. Chủ sở hữu cần một nơi trả lời ba câu hỏi: mã nào đã ra, mã nào chưa;
mã nào vừa bật thêm nhãn Chất lượng báo cáo; mã đang nắm nào cần rà lại luận điểm.

## Đã có gì

- Trang Mùa báo cáo ([spec](2026-11-10-mua-bao-cao-design.md)): kết quả từng mã, số mã đã có báo cáo, ngành, lợi nhuận với dòng tiền, và phần ghi
  kết luận sau báo cáo cho mã đang nắm (chưa rà thì nhắc ở Việc cần xem).
- Telegram "Báo cáo quý mới" (kèm M-Score, F-Score Dechow) và "Dấu hiệu báo cáo mới ở mã đang nắm".

## Còn thiếu gì (đo ngày 27/12/2026 trên 59 mã đang theo dõi)

1. **Số vào kho chậm.** Lượt 20:00 chỉ đọc lại báo cáo của một mã khi bản lưu đã đủ 7 ngày, mỗi đêm tối đa 8 mã cho mỗi nhóm (phi tài chính;
   tài chính), kể cả trong mùa. Báo cáo vừa ra có thể phải chờ một tuần. Phần Định giá đọc lại sau 3 ngày trong mùa, nhưng lấy số từ chính bản lưu
   này nên không nhanh hơn được.
2. **Báo cáo ra rất dồn.** Quý 4/2025: VNDirect đưa số của 31 trên 59 mã lên trong ngày 30/01/2026, mã sớm nhất ngày 16/01, chín mã cuối ngày 02/02.
   Trang chỉ ghi "chưa có", không nói mã đó năm trước ra ngày nào.
3. **Nhãn đổi cùng lúc với quý 4.** Số cả năm của VNDirect lên cùng ngày với quý 4 (58 mã cùng ngày, 1 mã sau một ngày), nên phần lớn nhãn đổi
   trong mùa này. Thử với năm 2025 so với 2024: 74 nhãn mới bật ở 30 mã, 76 nhãn hết bật, 29 mã không có nhãn mới, nhiều nhất 7 nhãn một mã.
   Muốn biết nhãn nào mới bật hiện phải mở từng trang mã. (Lần thử này chưa tính các nhãn cần kho riêng như báo cáo đầy đủ của ngân hàng,
   nên số thật có thể cao hơn.)

## Các cách làm

- **A. Bổ sung trang Mùa báo cáo (đề xuất).** Mọi thứ về mùa ở một chỗ, dùng lại bảng và phần rà luận điểm đã có. Đổi lại, bảng kết quả rộng thêm
  một cột.
- **B. Trang mới riêng cho quý 4.** Gọn cho mùa này, nhưng trùng phần lớn trang đã có và ba mùa còn lại trong năm gần như trống.
- **C. Chỉ gửi Telegram mỗi tối.** Không phải mở ứng dụng, nhưng đêm có 31 mã thì tin rất dài và không ghi được kết luận.

## Thiết kế (theo cách A)

### 1. Đọc báo cáo mới ngay trong đêm

- Trong mùa, mã theo dõi nào chưa có quý vừa hết thì lượt 20:00 đọc lại báo cáo **mỗi đêm**, không chờ đủ 7 ngày và không tính vào giới hạn 8 mã.
- Mùa bắt đầu ngày thứ 10 sau khi hết quý và kết thúc khi mọi mã đã có số, muộn nhất ngày thứ 60 (quý 4: từ 10/01 đến 01/03/2027).
- Mã vừa có quý mới thì số của Định giá dựng lại ngay trong đêm đó, để tin "Báo cáo quý mới" và các nhãn không chậm hơn bảng.
- Đo thử trên bản sao của kho (27/12/2026): đọc báo cáo cả 59 mã mất 3 phút 20 giây; dựng Định giá mất khoảng 5 giây một mã (nguồn HOSE trả
  lời chậm), và mỗi lần rớt mạng chờ thêm 65 giây (nay còn 10 giây), nên mã vừa có quý mới dùng trước suất trong đêm, mã đọc lại định kỳ lấy phần còn lại, và bước này được chạy tối đa 20 phút. Trần của cả
  lượt theo lịch nâng từ 90 lên 120 phút (các lượt tối gần đây mất 32–68 phút).
- Ngoài mùa, và với mã đã có số, giữ nguyên cách đọc hiện nay. Nguồn vẫn là API công khai của VNDirect, giữ khoảng nghỉ giữa các lần gọi như cũ.

### 2. Tiến độ, ở đầu trang

```
Mùa báo cáo Q4/2026: 34/59 mã đã có báo cáo · mới trong 3 ngày: 21 mã

Chưa có (25)              Q4/2025 lên ngày
AAA  đang nắm             22/01/2026        quá ngày của năm trước
BBB                       30/01/2026
CCC                       không có ngày
```

- "Lên ngày" là ngày VNDirect đưa số lên, không phải ngày công ty công bố; chú thích trên trang ghi rõ.
- Mã đang nắm xếp trước, rồi theo ngày của năm trước. "Quá ngày của năm trước" chỉ để biết mà xem, không kết luận công ty nộp trễ. Không ghi hạn
  theo luật: quy tắc này hiện chỉ có nguồn thứ cấp trong `market-rules.md`.
- Bảng "Kết quả từng mã" ghi thêm ngày số lên và có nút lọc "Mới trong 3 ngày".
- Trước khi có mã đầu tiên ra báo cáo quý mới, trang vẫn hiện quý trước như hiện nay.

### 3. Nhãn đổi so với năm trước

- Bảng kết quả thêm cột "Nhãn đổi", ví dụ "+2 · −1". Bấm vào hiện tên và chi tiết từng nhãn, dẫn tới trang mã.
- "Mới bật": năm trước đánh giá được và không bật, năm nay bật. "Hết bật": ngược lại. Một trong hai năm không đánh giá được thì không tính là đổi.
- Năm trước tính lại từ số đã lưu, bỏ năm mới nhất, như M-Score trong tin "Báo cáo quý mới" ([spec](2026-12-12-thong-bao-quy-mo-hinh-design.md)).
  Không lưu trạng thái riêng.
- Nhãn không dựa trên số cả năm (ý kiến kiểm toán, đổi lãnh đạo, đổi phạm vi hợp nhất, văn bản công bố) không so được theo cách này; chú thích ghi rõ.
- Số quý 4 chưa kiểm toán. Chú thích ghi "theo số chưa kiểm toán, có thể đổi khi có BCTC năm kiểm toán"; cột tính lại mỗi lần mở trang.
- Cột chỉ hiện ở mùa quý 4. Quý 1 đến quý 3 không có số năm mới.

### 4. Rà luận điểm

- Bảng "Rà luận điểm sau báo cáo" thêm hai cột cho mỗi mã đang nắm: điều kiện luận điểm đang bị phá, và nhãn mới bật.
- Mã chưa rà xếp trên; trong đó mã có điều kiện bị phá hoặc có nhãn mới bật lên đầu.
- Phần mềm không tự chọn kết luận. Lưu kết luận và nhắc ở Việc cần xem giữ như cũ.

## Không làm

- Không thêm tin Telegram và không đổi hai tin đang có.
- Không gửi gì cho AI. Danh mục chỉ dùng để đánh dấu và sắp xếp trên trang; không thêm công cụ MCP.
- Không dự đoán ngày ra báo cáo, không chấm điểm mã, không khuyến nghị.

## Kiểm tra khi làm

- Test với ngày giả: trước mùa, giữa mùa, đủ số giữa chừng, quá ngày thứ 60, mã chưa có quý cùng kỳ năm trước, mã ngân hàng.
- Đếm lại 74 nhãn mới bật và 76 nhãn hết bật ở trên bằng code mới; số khác thì phải giải thích được.
- Đo thời gian đọc trong một đêm khi cả 59 mã chưa có số, để lượt 20:00 không quá giờ.

## Thứ tự làm

Bước 1 (đọc trong đêm) làm trước và đưa vào chạy riêng, vì thiếu nó thì phần còn lại hiện số chậm. Sau đó bước 2, 3, 4.

## 5. Sửa sau khi chạy thử với số thật quý 4/2025 (chủ sở hữu duyệt 27/12/2026)

- Ngày VNDirect đưa số lên mà trước ngày hết quý (SBT, CTD: 8 quý từ năm 2024) coi như không có ngày.
- Bảng "Kết quả từng mã" chỉ gồm mã đã có báo cáo; mã chưa có chỉ nằm ở Tiến độ (12 mã đầu, còn lại bấm "Xem thêm").
- "Rà luận điểm sau báo cáo" đứng ngay sau Tiến độ.
- Tăng trên 1.000% ghi số lần ("gấp 271 lần").
- Trên điện thoại, thẻ của bảng Kết quả xếp hai số một dòng: LNST quý, so cùng kỳ, so quý trước, lũy kế, nhãn đổi; % kế hoạch và so dự phóng chỉ hiện khi
  có số. "Hiện đủ số trên mỗi thẻ" mở hết các cột. Máy tính giữ nguyên bảng đủ cột.
- Trang chia tab như Danh mục và Vĩ mô ([spec](2026-12-27-tab-danh-muc-vi-mo-design.md)): Tiến độ & rà soát (`#tien-do`, mặc định; `#ra-soat` vẫn dẫn tới
  phần rà), Kết quả (`#ket-qua`), Ngành & dòng tiền (`#nganh`: tăng trưởng theo ngành, lợi nhuận và dòng tiền, lợi nhuận từ công ty liên kết), Tất cả (`#tat-ca`).

## 6. Lưu chuyển tiền tệ lên sau (chủ sở hữu duyệt 28/12/2026)

- Phát lại 16 đêm mùa quý 4/2025 bằng số thật: VNDirect đưa lưu chuyển tiền tệ lên sau lợi nhuận ở 6 trên 59 mã (quý 4/2024: 10 mã, chậm nhất 14 ngày), mà mã
  đã có lợi nhuận thì không còn được đọc mỗi đêm. Ngày 08/02/2026 còn 5 mã thiếu dòng tiền quý 4.
- Trong mùa, mã phi tài chính được đọc mỗi đêm đến khi có cả lưu chuyển tiền tệ của quý (quý 4: và của năm), muộn nhất ngày thứ 60. Dòng tiền cả năm
  vừa vào kho thì Định giá dựng lại ngay đêm đó. Ngân hàng, chứng khoán, bảo hiểm giữ như cũ.
- Số "đã có báo cáo" trên trang vẫn tính theo lợi nhuận.
- Tin "Báo cáo quý mới" ghi số lần khi tăng trên 1.000%, như trang Mùa báo cáo.

## Kết quả khi làm (27/12/2026)

- Đếm lại trên 59 mã, năm 2025 so với 2024: chỉ cắt số cả năm thì ra đúng 74 nhãn mới bật và 76 nhãn hết bật như lần thử. Bản đưa vào dùng cắt cả số
  quý theo từng năm nên có thêm các nhãn đọc báo cáo quý (ví dụ quý 4 tăng vọt, tồn kho tăng nhanh), và bỏ 4 mã có năm tài chính không kết thúc 31/12
  (nhãn của các mã đó theo năm tài chính riêng, không so ở mùa này): 85 mới bật, 92 hết bật, nhiều nhất 8 nhãn mới một mã.
- "Mới trong 3 ngày" tính theo ngày VNDirect đưa số lên, từ ba ngày trước đến hôm nay.
