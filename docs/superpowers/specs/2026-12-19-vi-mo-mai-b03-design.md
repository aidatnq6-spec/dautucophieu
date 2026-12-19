# Tín dụng, tiền mặt và thước đo Fisher (MAI buổi 3), 19/12/2026

Chủ sở hữu chọn bước 1 và 2 trong năm bước đề xuất. Sau đó chọn tiếp tài khóa, hành lang lãi suất điều hành và bốn cú sốc cung – cầu (cuối tài liệu), nên cả năm bước đã làm.

## Ngưỡng chủ sở hữu chọn

- M2 so cùng kỳ lệch từ 3 điểm % trở lên so với mức tham chiếu: "vượt xa" hoặc "thấp hơn xa"; còn lại "gần mức tham chiếu".
- Chưa có số so cùng kỳ: hiện mức tăng từ đầu năm cạnh mức cả năm, không gắn nhãn, không chia đều theo tháng.
- Tín dụng tăng nhanh hơn M2 từ 3 điểm % trở lên (cùng so với cuối năm trước): cảnh báo.

## Nguồn

- Trang "Dư nợ tín dụng đối với nền kinh tế" và "Tiền mặt lưu thông trên tổng phương tiện thanh toán" của NHNN (robots.txt cho phép). Số lấy từ mảng của biểu đồ 12 tháng viết trong trang (`labels`, `tongCong`, `tyTrongTienMat`): `parse_sbv_chart` trong `market/leading.py`. Số tháng và số giá trị lệch nhau thì báo lỗi, không ghép.
- Hai chỉ báo mới `vn_credit_ytd`, `vn_cash_m2` trong `config/macro-indicators.json`, theo tháng, nhập tay được khi nguồn lỗi, không xếp tốt hay xấu.
- NHNN gộp lại nhóm "Các hoạt động khác" từ kỳ tháng 9/2026 nên chỉ đọc số tổng, không đọc theo ngành. Báo cáo của Cục Thống kê dùng ngày chốt sớm hơn (cuối tháng 9/2026: 10,89% so với 11,69% của NHNN), không trộn hai nguồn.

- M2, tín dụng và tiền mặt có `once_a_day` trong nguồn: hôm nay (giờ Việt Nam) đã đọc được thì các lượt sau trong ngày bỏ qua; đọc lỗi thì lượt sau thử lại. Lý do: tối 19/12/2026 NHNN trả 403 cho mọi trang khoảng 10 phút sau nhiều lần gọi liên tiếp. Lãi suất liên ngân hàng, tỷ giá trung tâm và OMO đổi theo ngày nên vẫn đọc mọi lượt.

## Cách tính

- Module thuần `domain/money_demand.py`. `credit_and_cash(credit, m2, cash)`: mỗi tháng một dòng (13 tháng gần nhất), chênh lệch tại tháng mới nhất có cả hai số. M2 so cuối năm trước dùng `m2_growth`, nên các tháng năm 2025 để trống vì cuối năm 2024 theo phương pháp cũ.
- `fisher(m2, targets)`: %ΔM2 tham chiếu = chỉ tiêu GDP + chỉ tiêu lạm phát của đúng năm của số M2, mỗi loại lấy chỉ tiêu công bố muộn nhất; thiếu một chỉ tiêu thì ghi lý do. Công thức giả định vòng quay tiền không đổi.
- Chỉ báo dẫn dắt: dòng tín dụng thay cho dòng ghi thiếu; kỳ trước và hướng là so với cùng tháng năm trước, vì số lũy kế tự tăng trong năm (có từ số tháng 10/2026).

## Hiển thị

- Trang Vĩ mô, cuối khối "Lãi suất ngắn–dài và truyền dẫn tiền tệ" (`/internal/macro/transmission` → `tin_dung_tien_mat`, `fisher`).
- MCP `truyen_dan_tien_te` có `tin_dung_tien_mat`. Thước đo Fisher chỉ có trên trang, vì chỉ tiêu là số chủ sở hữu nhập.

## Số thật 19/12/2026

Tháng 9/2026: tín dụng +11,69%, M2 +8,36%, chênh 3,33 điểm (có cảnh báo, từ tháng 5/2026 chênh đều trên 3 điểm); tiền mặt 9,50% M2, từ 10,68% tháng 10/2025. Mức tham chiếu Fisher 2026 là 14,5%, chưa gắn nhãn đến khi có M2 tháng 10/2026.

## Tài khóa và phối hợp chính sách

- Ngưỡng chủ sở hữu chọn: mở rộng khi tổng chi ngân sách và vốn đầu tư từ ngân sách (lũy kế từ đầu năm) cùng tăng từ 10% so cùng kỳ; thắt chặt khi cả hai cùng giảm; còn lại trung tính. Thiếu một số thì không gắn nhãn cho tháng đó, nhãn hiện tại là của tháng gần nhất đủ cả hai.
- Nguồn: "Báo cáo tình hình kinh tế – xã hội" hằng tháng của Cục Thống kê (`NSO_REPORT`), bộ đọc `parse_fiscal` trong `market/fiscal.py`, mỗi tháng một bản ghi trong `data/fiscal.json`: thu, chi, vốn đầu tư (nghìn tỷ đồng, % dự toán hay kế hoạch, % so cùng kỳ) và % kế hoạch của cùng kỳ năm trước. Không lấy khoản thành phần thay cho tổng. Báo cáo quý không có số đầu tư lũy kế, để thiếu.
- Để riêng một tệp, không thêm vào danh sách chỉ báo, để bảng tín hiệu và tin nhắn số mới không dài thêm. `macro-sync` đọc mỗi ngày một lần (khóa `fiscal`), quá 75 ngày không có số mới là cũ.
- Module thuần `domain/fiscal_stance.py`: `fiscal_view` (nhãn, thu trừ chi, tiến độ giải ngân so cùng kỳ, 12 tháng), `policy_mix` (ghép nhãn tiền tệ của `transmission` với nhãn tài khóa, mô tả từng ô; ô thuận lợi nhất theo bài là nới lỏng và mở rộng).
- Trang Vĩ mô: khối "Tài khóa và phối hợp chính sách" (`/internal/macro/fiscal`). MCP: công cụ `tai_khoa`. Nợ công chưa có vì chưa kiểm tra nguồn.
- Số thật 11 tháng 2026: thu 2.673,0 nghìn tỷ (105,7% dự toán, +11,1%), chi 2.337,9 nghìn tỷ (74,0%, +14,0%), đầu tư 913,7 nghìn tỷ (77,4% kế hoạch, +20,1%; cùng kỳ 74,8%). Nhãn mở rộng; tiền tệ đang thắt chặt.

## Hành lang lãi suất điều hành

- Chủ sở hữu chọn: trần là lãi suất tái cấp vốn (OMO hiện bên cạnh); "căng thẳng" khi lãi suất qua đêm vượt trần từ 10 trong 20 phiên gần nhất, ít hơn là "chưa căng thẳng", dưới 20 phiên thì không gắn nhãn. Bằng trần không tính là vượt.
- Nguồn: hai trang NHNN "Lãi suất" và "Dự trữ bắt buộc", bộ đọc trong `market/policy_rates.py`, lưu `data/policy-rates.json`, mỗi quyết định một bản ghi. Lãi suất đọc mỗi ngày một lần, dự trữ bắt buộc mỗi 7 ngày, để không gọi NHNN quá dày. Khóa `policy_rates` trong `macro-sync`.
- NHNN ghi ngày áp dụng 19/03/2023 cho quyết định ngày 16/06/2023. Giữ nguyên như công bố, hiện rõ chỗ lệch, và chỉ tính mức đó từ ngày quyết định.
- Module thuần `domain/rate_corridor.py`: mỗi phiên so với mức trần đang áp dụng ngày đó; sàn là lãi suất phiên bán tín phiếu gần nhất trong kho OMO, không có thì ghi lý do, không lấy lãi suất tái chiết khấu thay.
- Bài học coi trần là cứng, nhưng số thật vượt thường xuyên, nên khối chỉ mô tả mức căng, không phải tín hiệu.
- Trang Vĩ mô: khối "Hành lang lãi suất điều hành" (`/internal/macro/corridor`). MCP: công cụ `hanh_lang_lai_suat`.
- Số thật đến 17/12/2026: tái cấp vốn 4,5%, tái chiết khấu 3%; qua đêm vượt trần 14/20 phiên gần nhất (29/57 phiên đã lưu) nhưng ngày 17/12 còn 2,16%; 1 tháng vượt 53/55 phiên. Chưa có sàn vì từ 13/11/2026 không có phiên bán tín phiếu.

## Bốn cú sốc cung – cầu

- Chủ sở hữu chọn: GDP hoặc CPI đổi dưới 0,5 điểm % so với kỳ liền trước thì "không rõ"; hiện cả quý và năm.
- Xếp loại theo bảng của bài: cầu tích cực (GDP tăng, CPI tăng), cầu tiêu cực (cùng giảm), cung tiêu cực (GDP giảm, CPI tăng), cung tích cực (GDP tăng, CPI giảm). "Tăng", "giảm" là tăng trưởng và lạm phát của kỳ này so với kỳ liền trước, đều tính theo mức so cùng kỳ năm trước.
- Nguồn quý: báo cáo quý của Cục Thống kê (`parse_quarters` trong `market/quarterly.py`, lưu `data/quarterly.json`, khóa `quarterly` trong `macro-sync`, mỗi ngày đọc một lần, dùng chung lượt tải với tài khóa). Báo cáo quý sau sửa GDP các quý trước thì lấy số sửa (quý I/2026: 7,83% thành 8,15%). Nguồn năm: World Bank như nguyên tắc vàng.
- Chỉ so với kỳ liền trước; thiếu kỳ đó hay thiếu một số thì không xếp loại, ghi lý do.
- Giới hạn: chỉ nhìn hướng hai con số, không biết nguyên nhân. Bài nêu Covid-19 là sốc cầu tiêu cực, còn số năm 2020 (GDP −4,49 điểm, CPI +0,44 điểm) ra "không rõ".
- Trang Vĩ mô: khối "Bốn cú sốc cung – cầu" sau Tăng trưởng GDP (`/internal/macro/shocks`). MCP: công cụ `bon_cu_soc`.
- Số thật 19/12/2026: quý II/2026 là cầu tích cực (GDP +0,66 điểm, CPI +1,74 điểm); quý III/2026 không rõ (GDP +1,14 điểm, CPI −0,45 điểm).
