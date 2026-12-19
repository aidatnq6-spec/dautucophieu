# Quy tắc thị trường dùng trong ứng dụng

Tra cứu ngày 2026-10-25. Số liệu máy đọc: `config/market-rules-hose.json` (ghim digest) và `config/trading-calendar-hose-2026.json`. Mỗi con số ghi căn cứ và mức kiểm chứng; khi quy định đổi, tạo phiên bản cấu hình mới thay vì sửa tại chỗ.

## Thông số và mức kiểm chứng

| Thông số | Giá trị | Căn cứ | Mức kiểm chứng |
|---|---|---|---|
| Lô chẵn (khớp lệnh) | 100 cổ phiếu; tối đa 500.000/lệnh | Quy chế giao dịch HOSE 352/QĐ-SGDHCM ngày 30/6/2021, Điều 8 khoản 1 | Văn bản gốc 2021; tài liệu DNSE 04/2025 xác nhận giữ nguyên khi vận hành KRX (05/5/2025) |
| Lô lẻ | 1–99 cổ phiếu, chỉ lệnh LO | Quy chế niêm yết và giao dịch 22/QĐ-HĐTV ngày 16/3/2026 của SGDCK Việt Nam (hiệu lực từ ngày ký), Điều 34 | Văn bản gốc hiện hành (đọc qua luatvietnam.vn) |
| Bước giá cổ phiếu | < 10.000: 10 đ; 10.000–49.950: 50 đ; ≥ 50.000: 100 đ | 352/QĐ-SGDHCM Điều 8 khoản 4 | Như lô chẵn |
| Biên độ ngày | ±7% giá tham chiếu; trần làm tròn xuống, sàn làm tròn lên theo bước giá | 352/QĐ-SGDHCM Điều 9; công thức tại 22/QĐ-HĐTV/2026 Điều 32 | Như lô chẵn. Trường hợp đặc biệt (ngày đầu niêm yết, sau tạm ngừng ≥ 25 phiên, ngày không hưởng quyền…) theo Phụ lục III — **chưa đọc được**, ứng dụng không tính các trường hợp này |
| Chu kỳ thanh toán | T+2 | Tài liệu công ty chứng khoán (VNDirect, BSC); văn bản gốc Thông tư 119/2020/TT-BTC (sửa đổi bởi 18/2025/TT-BTC, hiệu lực 05/5/2025) | **Chỉ nguồn thứ cấp** — chưa đối chiếu điều khoản gốc |
| Thuế bán chứng khoán | 0,1% giá chuyển nhượng từng lần | Luật Thuế TNCN 109/2025/QH15, hiệu lực 01/7/2026, Điều 13 | Nội dung luật trích qua trang pháp luật; nghị định hướng dẫn đang dự thảo |
| Thuế cổ tức | 5% thu nhập từ đầu tư vốn | Luật 109/2025/QH15, Điều 12 | Như trên |
| Phí môi giới | Theo biểu phí của công ty chứng khoán của bạn | Nhập trong Cài đặt | Không có mức mặc định |
| Hủy niêm yết bắt buộc do ý kiến kiểm toán (nhãn Ý kiến kiểm toán, 13/12/2026) | Nguyên văn điểm h: “Tổ chức kiểm toán không chấp nhận thực hiện kiểm toán hoặc có ý kiến kiểm toán trái ngược hoặc từ chối cho ý kiến đối với báo cáo tài chính năm gần nhất của tổ chức niêm yết hoặc có ý kiến kiểm toán ngoại trừ đối với báo cáo tài chính năm trong 03 năm liên tiếp;” | Nghị định 155/2020/NĐ-CP, Điều 120 khoản 1 điểm h (bản ký số trên cổng văn bản quy phạm pháp luật tỉnh Điện Biên, qppl.dienbien.gov.vn, trang 102; đọc 13/12/2026); **Nghị định 245/2025/NĐ-CP không sửa điểm h** (khoản 47 Điều 1 chỉ sửa các điểm b, c, đ, e, i, l, o khoản 1; đọc bản ký số 13/12/2026) | Có văn bản gốc cho cả hai (bản quét, nhận dạng chữ trên máy rồi đối chiếu từng chữ). Ngoại trừ cần 3 năm liên tiếp; trái ngược, từ chối cho ý kiến hay kiểm toán không nhận kiểm toán chỉ cần BCTC năm gần nhất. Ứng dụng báo loại ý kiến, đếm số năm ngoại trừ liền và, khi năm mới nhất đã đọc là trái ngược, từ chối hoặc ngoại trừ năm thứ 3 liền, ghi “trường hợp hủy niêm yết bắt buộc nếu đây là BCTC năm gần nhất” (chủ sở hữu, 13/12/2026); không kết luận mã bị hủy niêm yết, không biết ca kiểm toán không nhận kiểm toán |
| Hủy niêm yết bắt buộc do lỗ (nhãn Lỗ nhiều năm liền và Lỗ lũy kế, 13/12/2026) | "Hoạt động kinh doanh bị thua lỗ trên báo cáo tài chính năm được kiểm toán trong 03 năm liên tục gần nhất hoặc tổng số lỗ lũy kế vượt quá số vốn điều lệ thực góp hoặc vốn chủ sở hữu âm trong báo cáo tài chính được kiểm toán năm gần nhất trước thời điểm xem xét"; Thủ tướng có thể quyết định không áp dụng điểm này cho từng trường hợp đặc biệt (khoản 7 mới) | Nghị định 155/2020/NĐ-CP Điều 120 khoản 1 điểm e, **sửa đổi bởi Nghị định 245/2025/NĐ-CP** (khoản 47 Điều 1, hiệu lực 11/9/2025) | **Văn bản gốc:** bản ký số 245-cp.signed.pdf trên cổng hành chính công tỉnh Nghệ An, trang 25–27, đọc bằng OCR trên máy 13/12/2026. Ứng dụng báo lỗ từ 2 năm liền đến năm gần nhất; lỗ từ 3 năm liền thì ghi “trường hợp hủy niêm yết bắt buộc nếu đúng trên BCTC năm đã kiểm toán” (chủ sở hữu, 13/12/2026; lợi nhuận đọc từ VNDirect; khi mọi năm lỗ khớp dòng lợi nhuận sau thuế của BCTC năm đã kiểm toán thì bỏ chữ “nếu đúng trên BCTC”, xem nhãn Lợi nhuận VNDirect lệch BCTC năm đã kiểm toán); ghi trường hợp lỗ lũy kế vượt vốn góp hoặc vốn chủ âm ở nhãn Lỗ lũy kế; không kết luận mã bị hủy niêm yết |
| Báo cáo tài chính đã công bố từ ngày nào (chuỗi định giá) | Năm Y: từ 01/4 năm Y+1. Quý: 45 ngày sau ngày kết thúc quý (Q1 15/5, Q2 14/8, Q3 14/11, Q4 14/2 năm sau) | Thông tư 96/2020/TT-BTC Điều 14 khoản 3: tổ chức niêm yết công bố báo cáo quý trong 20 ngày sau khi hết quý, bản soát xét không quá 45 ngày; báo cáo năm kiểm toán trong 90 ngày | **Chỉ nguồn thứ cấp** (bài tư vấn pháp luật, tra 07/11/2026). Gói Cộng đồng không có ngày công bố thật, nên lấy hạn muộn nhất để không dùng số trước khi công bố; doanh nghiệp xin gia hạn hoặc nộp trễ thì vẫn có thể lệch. Mã có báo cáo VNDirect: dùng ngày VNDirect đưa số lên nếu trong 120 ngày sau khi hết kỳ (từ 07/11/2026) |

## Lịch nghỉ giao dịch 2026

Theo Thông báo 2294/TB-SGDHCM ngày 09/12/2025 và bản cập nhật Tết Dương lịch ngày 25/12/2025 (13 ngày nghỉ trong tuần): 01–02/01; 16–20/02 (Tết Nguyên đán); 27/04 (Giỗ Tổ, nghỉ bù); 30/04–01/05; 31/08–02/09. Thứ Bảy làm bù 10/01 và 22/08 **không giao dịch**. Đọc qua bản đăng lại của CafeF, Vietstock, Thư viện Pháp luật; chưa mở được bản gốc trên hsx.vn.

## Lịch nghỉ giao dịch 2027

Theo Thông báo 2356/TB-SGDHCM ngày 11/12/2026 (13 ngày nghỉ trong tuần): 01/01; 04–10/02 (Tết Nguyên đán); 16/04 (Giỗ Tổ); 30/04 và 03/05 (nghỉ bù); 27/07 (Ngày Tổ quốc tri ân và Ngày Thương binh, liệt sĩ); 02–03/09; 24/11 (Ngày Văn hóa Việt Nam). Đọc bản gốc trên hsx.vn (tin 2520608) và tệp PDF đính kèm ngày 19/12/2026.

Lịch năm sau: khi HOSE công bố (thường tháng 12), tạo `config/trading-calendar-hose-<năm>.json` mới. Lịch tự động dùng `data\trading-calendar.json` nếu bạn tạo riêng, nếu không thì dùng file của năm hiện tại trong `config\`.
- File của năm hiện tại được đọc cùng file năm trước và năm sau, nếu có và nối liền nhau, để các phép tính nhìn lùi qua mốc đổi năm vẫn đúng (23/11/2026).
- Thiếu file năm hiện tại thì các bước theo lịch dừng và ghi rõ lý do trong `logs\scheduler.log`. App không đoán ngày nghỉ.
- Từ 01/12, Tình trạng hệ thống đã nhắc nếu chưa có lịch năm sau.

## Ứng dụng dùng các quy tắc thế nào

- Phí, thuế bán, thuế cổ tức trong **sổ giao dịch** vẫn là số thực tế trên chứng từ; tỷ lệ trong cấu hình chỉ dùng để ước tính.
- Ngày thanh toán của từng lệnh vẫn lấy từ sao kê. Tiền có thể mua dùng số bạn xác nhận cho đúng ngày, nếu không thì dùng ngày thanh toán đã ghi; lệnh bán thiếu ngày thanh toán làm tiền khả dụng ở trạng thái "chưa rõ". Ứng dụng không tự suy T+2.
- Khuyến nghị mua đề xuất số tiền và **gợi ý** số lượng theo lô chẵn (hoặc lô lẻ khi chưa đủ 100 cổ phiếu), đã tính phí của bạn. Số lượng vẫn cần bạn xác nhận với công ty chứng khoán trước khi đặt lệnh.
- Cổ tức, cổ phiếu thưởng, tách/gộp ghi theo chứng từ; quyền mua, đổi mã, sáp nhập bị chặn phân tích cho đến khi hỗ trợ.
- Sự kiện niêm yết bổ sung của VNDirect mang **ngày được giao dịch** của cổ phiếu niêm yết thêm, không phải ngày niêm yết có hiệu lực (chủ sở hữu, 14/12/2026): cổ phiếu ESOP hạn chế chuyển nhượng 1 năm chỉ hiện khi hết hạn chế (KDH: ESOP 2025 niêm yết 13/08/2025, hiện ngày 24/07/2026 theo thông báo HOSE 1445/TB-SGDHCM), nên ứng dụng gọi sự kiện LISTED (VNDirect ghi "GD bổ sung") là "Niêm yết bổ sung, ngày được giao dịch"; bản trùng updateListed ("NY bổ sung") không có ngày và giữ tên "Niêm yết bổ sung"; Lịch sự kiện bỏ bản trùng này khi cùng mã có sự kiện LISTED cùng số lượng (bản không có cặp vẫn hiện).

## Còn phải kiểm chứng

1. Phụ lục III của Quy chế 22/QĐ-HĐTV/2026: thông số chính thức hiện hành (lô, bước giá, biên độ, biên độ đặc biệt, giờ giao dịch).
2. Điều khoản thời hạn thanh toán trong Thông tư 119/2020 sau sửa đổi 18/2025.
3. Bản gốc thông báo lịch nghỉ 2026 trên hsx.vn.
4. Nghị định hướng dẫn Luật Thuế TNCN 2025 về chứng khoán khi ban hành.
5. Điều 14 Thông tư 96/2020/TT-BTC trên văn bản gốc (hạn công bố báo cáo quý, báo cáo năm).

## Nguồn

- [Quyết định 22/QĐ-HĐTV 2026 — Quy chế niêm yết và giao dịch chứng khoán](https://luatvietnam.vn/chung-khoan/quyet-dinh-22-qd-hdtv-2026-ban-hanh-quy-che-niem-yet-va-giao-dich-chung-khoan-430733-d1.html)
- [Quyết định 22/QĐ-HĐTV 2025 (bị thay thế)](https://luatvietnam.vn/chung-khoan/quyet-dinh-22-qd-hdtv-2025-ban-hanh-quy-che-niem-yet-va-giao-dich-chung-khoan-399805-d1.html)
- [Quy chế giao dịch HOSE 352/QĐ-SGDHCM (bản PDF do MBS đăng)](https://www.mbs.com.vn/files/uploads/2025/04/352_qd-sgdhcm_quy-che-giao-dich-ck-tai-hsx.pdf)
- [DNSE — Cập nhật quy định giao dịch trên hệ thống KRX, 04/2025](https://cdn.dnse.com.vn/dnse-news/2023/10/DNSE_Cap-nhat-quy-dinh-giao-dich-sau-KRX_2025.pdf)
- [CafeF — HOSE thông báo lịch nghỉ giao dịch năm 2026](https://cafef.vn/du-lieu/hose-2678210/hose-thong-bao-lich-nghi-giao-dich-nam-2026.chn)
- [Vietstock — HOSE cập nhật lịch nghỉ Tết Dương lịch 2026](https://vietstock.vn/2025/12/hose-thong-bao-ve-viec-cap-nhat-lich-nghi-giao-dich-tet-duong-lich-nam-2026-830-1384826.htm)
- [Thư viện Pháp luật — Luật Thuế TNCN 109/2025/QH15](https://thuvienphapluat.vn/van-ban/Thue-Phi-Le-Phi/Luat-Thue-thu-nhap-ca-nhan-2025-so-109-2025-QH15-665870.aspx)
- [Thư viện Pháp luật — Thông tư 18/2025/TT-BTC](https://thuvienphapluat.vn/van-ban/Chung-khoan/Thong-tu-18-2025-TT-BTC-sua-doi-Thong-tu-119-2020-TT-BTC-dang-ky-luu-ky-bu-tru-chung-khoan-654990.aspx)
- [BSC — Chu kỳ thanh toán T+2](https://www.bsc.com.vn/tin-tuc/tin-chi-tiet/94965-chu-ky-thanh-toan-t2-la-gi-khi-nao-tien-va-co-phieu-ve-tai-khoan/)
