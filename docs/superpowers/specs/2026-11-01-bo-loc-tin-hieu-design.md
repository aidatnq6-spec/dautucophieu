# Bộ lọc tín hiệu cho mã theo dõi

Ngày: 01/11/2026 · Trạng thái: chủ sở hữu chọn "làm luôn với các mặc định hợp lý"; các lựa chọn dưới đây là quyết định của người làm.

## Mục tiêu
Thu hẹp 50 mã theo dõi bằng nhiều tín hiệu đã có cùng lúc (ví dụ "Rẻ + chất lượng mạnh + MACD tuần vừa cắt lên"), lưu bộ lọc, và nhắn
Telegram khi có mã mới lọt vào. Chỉ thu hẹp danh sách để xem, không khuyến nghị.

## Tiêu chí (trong một tiêu chí chọn nhiều giá trị = "hoặc"; giữa các tiêu chí = "và")
| Tiêu chí | Giá trị | Nguồn đã có |
|---|---|---|
| Định giá | Rẻ / Hợp lý / Đắt | Định giá tham khảo (kết luận theo ngưỡng trong Cài đặt) |
| Chất lượng | Mạnh / Trung bình / Yếu | F-Score (phi tài chính) hoặc Điểm sức khỏe (ngân hàng, chứng khoán, bảo hiểm) |
| MACD ngày / MACD tuần | Trên tín hiệu / Dưới tín hiệu | Bảng Xu hướng (lập sau 15:30) |
| MACD tuần vừa cắt lên | Có | Bảng Xu hướng: tuần đổi từ dưới lên trên so với phiên trước |
| RSI ngày | Quá bán (≤30) / Trung tính / Quá mua (≥70) | Bảng Xu hướng |
| Chuỗi giá trị | Thuận / Trung tính / Ngược | Chuỗi giá trị đã duyệt; mã thuộc nhiều chuỗi khớp nếu một chuỗi khớp |
| Khối ngoại 20 phiên | Mua ròng / Bán ròng | Tổng khối ngoại ròng của mã trong 20 ảnh chụp phiên gần nhất |
| Sự kiện 14 ngày tới | Có / Không | Lịch sự kiện (cổ tức, phát hành, đại hội) |
| Đang nắm | Có / Không | Sổ giao dịch |

- Một mã thiếu dữ liệu cho tiêu chí đang dùng thì **không khớp**, và được đếm riêng "thiếu dữ liệu" kèm tên tiêu chí — không coi là đạt.
- Khối ngoại theo mã chưa từng được lưu: từ bản này ảnh chụp phiên (`data/brief/`) lưu thêm khối ngoại ròng của từng mã HOSE. Tiêu chí
  này "chưa đủ 20 phiên" cho đến khi đủ; không lấy nguồn khác bù.

## Bộ lọc đã lưu và Telegram
- Lưu tối đa 20 bộ lọc ở kho cá nhân (`settings/screens`): tên, tiêu chí, có nhắn Telegram hay không.
- Sau mỗi lượt sau giờ đóng cửa (sau Xu hướng và ảnh chụp phiên), với bộ lọc bật nhắn: mã **mới lọt vào** so với lần trước thì nhắn một tin
  (chỉ khi "gửi theo lịch" đang bật). Lần đầu chỉ ghi mốc; sửa tiêu chí, tắt rồi bật nhắn cũng ghi mốc lại. Khi "gửi theo lịch" tắt,
  danh sách khớp vẫn được ghi (không nhắn). Mã thiếu dữ liệu trong ngày giữ chỗ cũ, không tính là rời rồi vào lại. Mã rời bộ lọc
  không nhắn. Danh sách mã khớp lần trước lưu ở `data/alerts/screens.json` (trên máy này, không vào Git).
- "MACD tuần vừa cắt lên" = bảng trước dưới đường tín hiệu, bảng này trên (đường MACD chỉ đổi dấu thì không tính). Bảng Xu hướng hay
  khối ngoại cũ quá 7 ngày, hay thiếu một phiên trong 20 phiên, thì tiêu chí đó "thiếu dữ liệu" kèm lý do.
- Tin nhắn liệt kê mã mới và giá trị các tiêu chí của mã; kết bằng "Chỉ để thu hẹp danh sách. Không phải khuyến nghị."

## Giao diện
Trang Theo dõi: mục "Bộ lọc tín hiệu" — chọn tiêu chí, bảng kết quả (mỗi mã kèm giá trị từng tiêu chí), số mã thiếu dữ liệu, lưu/xóa bộ
lọc, bật/tắt nhắn. Không gửi gì cho AI.

## Bổ sung 15/12/2026: tiêu chí từ CGBA buổi 4

Chủ sở hữu yêu cầu thêm ba tiêu chí, để trên trang Theo dõi thấy ngay mã nào đang bị cảnh báo.

**Ma trận BCG**
- Giá trị: Ngôi sao, Dấu hỏi, Bò sữa, Con chó.
- Lấy từ dòng Ma trận BCG trên Định giá.

**Cấu trúc vốn**
- Giá trị:
  - Vay quá mức, có nguy cơ phá sản.
  - Vay quá mức mà vẫn chia cổ tức tiền.
  - Vay quá mức, khác. Gồm trường hợp không có nguy cơ phá sản và không chia cổ tức, và trường hợp chưa có số khả năng trả lãi.
  - Gần mức ngành.
  - Còn dư địa đòn bẩy.
- Lấy từ dòng Cấu trúc vốn trên Định giá.

**Vốn ngắn hạn tài trợ dài hạn**
- Giá trị: Bật, Không bật.
- Lấy từ dấu hiệu `short_funds_long` của Chất lượng báo cáo.

**Khi thiếu số**
- Ngân hàng, chứng khoán, bảo hiểm và mã không có So sánh ngành: không có giá trị BCG và Cấu trúc vốn. Lý do ghi là "Chỉ xếp cho doanh nghiệp thường có So sánh ngành".
- Các trường hợp thiếu khác: ghi đúng lý do mà Định giá hoặc Chất lượng báo cáo đã nêu.

## Bổ sung 16/12/2026: ROIC so với WACC

Thêm tiêu chí "ROIC so với WACC" (CGBA bài 3.2), lấy từ câu so sánh trên trang mã.

- Giá trị: "ROIC dưới WACC" hoặc "ROIC từ WACC trở lên".
- Thiếu số thì ghi đúng lý do trang mã nêu. Spec: [2026-12-16-chi-phi-von-wacc-design.md](2026-12-16-chi-phi-von-wacc-design.md).

**Bổ sung 16/12/2026: P/E so với ngành, P/B so với ngành**
- Mỗi tiêu chí có ba mức: cao bất thường, trong khoảng ngành, thấp bất thường.
- Mức lấy từ bội số VNDirect của mã so với rào Tukey của nhóm So sánh ngành trên HOSE. Cách tính ở mục 4 của [2026-12-16-dinh-gia-cong-ty-design.md](2026-12-16-dinh-gia-cong-ty-design.md).
- Mã thiếu số được đếm riêng, kèm lý do.

**Bổ sung 16/12/2026: Tăng trưởng ngầm định** (DCF ngược, chủ sở hữu duyệt)
- Mức FCFF phải tăng đều mãi mãi để giá hôm nay đúng bằng giá trị DCF, chia ba mức so với tăng trưởng dài hạn trong Cài đặt:
  - **âm**: giá hàm ý FCFF giảm dần;
  - **từ 0 đến tăng trưởng dài hạn**: tính cả mức bằng;
  - **trên tăng trưởng dài hạn**.
- WACC lấy ERP của chủ sở hữu, không có thì của Damodaran, như tiêu chí ROIC so với WACC.
- Mã không tính được DCF ngược (FCFF bình quân không dương, thiếu năm, ngân hàng, chứng khoán, bảo hiểm) được đếm riêng, kèm lý do của DCF ngược.
- Đếm ngày 16/12/2026 với tăng trưởng 5%: âm 6, từ 0 đến 5% 10, trên 5% 6, không tính được 34.

**Bổ sung 02/01/2027: xếp lại trang Theo dõi** (chủ sở hữu duyệt)
- Danh sách theo dõi lên đầu trang; Bộ lọc tín hiệu đứng ngay sau, rồi Dòng tiền & kỹ thuật và các khối còn lại như cũ.
- Các ô tiêu chí, phần giải thích và ô lưu bộ lọc gập lại sau dòng "Chọn tiêu chí và lưu bộ lọc". Bộ lọc đã lưu, tiêu chí đang dùng, số mã khớp và bảng kết quả luôn hiện.
- Trên điện thoại mỗi mã trong danh sách chiếm hai dòng ngắn thay cho một thẻ.
- Cách lọc, cách lưu và tin nhắn Telegram không đổi.
