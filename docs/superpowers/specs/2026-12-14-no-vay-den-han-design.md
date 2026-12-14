# Nợ vay đến hạn trong 12 tháng lớn

Ngày: 14/12/2026. Chủ sở hữu yêu cầu sau khi đọc thuyết minh vay của KDH quý 3/2026.

## Mục đích

Bước 1 "Động cơ" của quy trình điều tra hỏi "nợ đến hạn?". Ban điều hành phải trả hay gia hạn một khoản vay lớn trong năm có lý do làm đẹp số: giữ hạn mức tín dụng, phát hành, đàm phán với ngân hàng. Dấu hiệu này đặt câu hỏi đó thành số.

## Quy tắc

- Dùng quý gần nhất có dòng vay ngắn hạn trong kho báo cáo theo quý của VNDirect (`st_debt`, dòng 13110 "Vay và nợ thuê tài chính ngắn hạn", đã gồm vay dài hạn đến hạn trả trong 12 tháng).
- So với tiền và tương đương tiền (`cash`, 11100) cộng đầu tư tài chính ngắn hạn (`st_investments`, 11200).
- Bật khi vay ngắn hạn **từ 1,5 lần** tiền cộng đầu tư ngắn hạn (chủ sở hữu chọn, 14/12/2026). Tiền cộng đầu tư ngắn hạn không dương: bật.
- Chỉ xét khi vay ngắn hạn từ 5% tổng tài sản; dưới mức đó thì không bật.
- Thiếu một trong bốn dòng của quý đó thì không đánh giá, ghi dòng thiếu.
- Chỉ áp dụng cho doanh nghiệp phi tài chính.
- Bước 1 "Động cơ", sau `interest_unpaid`.

## Giới hạn

Vay dài hạn mà bảng cân đối chưa xếp vào đến hạn trả thì không tính, dù thuyết minh ghi bắt đầu trả gốc trong năm. KDH quý 3/2026 là ví dụ: khoản VietinBank 3.015,7 tỷ trả gốc từ 24/02/2027 nhưng "Vay dài hạn đến hạn trả" ghi "-", nên dấu hiệu chỉ thấy 1.651 tỷ vay ngắn hạn, 0,25 lần tiền và đầu tư ngắn hạn, và không bật.

## Số mã bật khi chọn ngưỡng

42 mã phi tài chính trong kho, quý 3/2026, sàn 5% tổng tài sản: 1 lần bật 10 mã, 1,5 lần bật 6 mã, 2 lần bật 4 mã.

## Hiển thị

Tên dấu hiệu được thêm vào docstring `chat_luong_bao_cao`, skill `/dautu-ma` và hướng dẫn Project; plugin 0.39.0.

## Khoản dài hạn bắt đầu trả gốc trong 12 tháng (14/12/2026)

Chủ sở hữu hỏi có đọc được phần vay dài hạn bắt đầu trả gốc trong năm từ thuyết minh vay không. Đo trên BCTC mới nhất của 55 mã có văn bản trong kho: 53 mã có trang thuyết minh vay, 6 mã có dòng vay ghi cả số tiền lẫn ngày trả gốc, 2 mã có khoản dài hạn bắt đầu trả gốc trong 12 tháng, 1 mã có bảng kỳ hạn "dưới 1 năm" ở mục rủi ro thanh khoản. Báo cáo chỉ ghi khoảng thời gian trả gốc, không ghi số tiền từng kỳ, nên không tính được số tiền đến hạn.

Chủ sở hữu chọn không làm dấu hiệu tự động mà hướng dẫn Claude đọc: skill `/dautu-ma` (bước `van_ban_cong_bo`) và hướng dẫn Project yêu cầu liệt kê các khoản vay dài hạn bắt đầu trả gốc trong 12 tháng sau ngày khóa sổ (bên cho vay, số dư, ngày, trang), so với dòng vay dài hạn đến hạn trả của chính báo cáo, và không tính số tiền đến hạn. Plugin 0.40.0.
