# Khung phân tích vĩ mô (MAI buổi 1), 19/12/2026

Chủ sở hữu chọn cả 5 bước. CPI tháng 1–5/2026 còn thiếu: đọc lại bài của Cục Thống kê, tháng nào không đọc được thì để thiếu. CPI tháng 11/2026 (3,14%): kiểm tra bộ đọc trước.

## Kiểm tra CPI tháng 11/2026

Bài gốc của Cục Thống kê (03/12/2026) ghi "CPI tháng Mười Một giảm 1,41% so với tháng trước; tăng 2,94% so với tháng 12/2025 và tăng 3,14% so với cùng kỳ năm trước". Bộ đọc lấy đúng số, không sửa. Cùng bài ghi "Bình quân mười một tháng năm 2026, CPI tăng 4,44%; lạm phát cơ bản tăng 4,19%": bước 3 đọc thẳng số bình quân này, không tự tính từ các tháng.

## Bước 1. Chỉ báo dẫn dắt, trùng và trễ

- Module thuần `domain/indicator_groups.py`, hàm `indicator_groups(series, gdp_years)`: ba nhóm theo bảng của bài, mỗi chỉ báo có `gia_tri`, `ngay`, `truoc` (kỳ trước), `huong` (tang, giam, ngang so với kỳ trước của chính chuỗi; không phải tốt hay xấu), `ghi_chu`, `ly_do`.
- Dẫn dắt: PMI sản xuất, tổng mức bán lẻ so cùng kỳ (danh nghĩa), chênh lệch lợi suất TPCP 10 năm − liên ngân hàng 1 tháng (ngày gần nhất cả hai cùng có; âm là đường lãi suất đảo ngược), tăng trưởng tín dụng (chưa có nguồn).
- Trùng: sản xuất công nghiệp của World Bank (USD giá cố định 2010, đã điều chỉnh mùa vụ; đại diện IIP), container qua cảng so cùng kỳ (đại diện khối lượng vận tải), doanh thu bán lẻ thực: số lũy kế từ đầu năm đã trừ giá trong Báo cáo tình hình kinh tế – xã hội của Cục Thống kê (tháng Một là chính tháng đó), kỳ trước là lũy kế đến tháng trước, kèm số cùng kỳ năm trước báo cáo ghi trong ngoặc (chủ sở hữu duyệt 21/12/2026; Cục không công bố số đã trừ giá của riêng từng tháng, ứng dụng không tự trừ lạm phát).
- Trễ: tăng trưởng GDP thực theo năm (World Bank), CPI so cùng kỳ (Cục Thống kê), tỷ lệ thất nghiệp trong độ tuổi lao động theo quý, từ Báo cáo hoặc Thông cáo báo chí tình hình kinh tế – xã hội quý của Cục Thống kê, kỳ trước là quý trước (chủ sở hữu duyệt 21/12/2026; không lấy tỷ lệ bình quân từ đầu năm hay của thanh niên).
- Chỉ báo bài nêu mà chưa có nguồn công khai đọc tự động thì giữ dòng, ghi lý do; không lấy số ước lượng. Dự báo GDP chủ sở hữu nhập không vào đây.
- Trang Vĩ mô: khối "Chỉ báo dẫn dắt, trùng và trễ" dưới bảng tín hiệu (`GET /internal/macro/indicator-groups`). MCP: công cụ `nhom_chi_bao_vi_mo`; skill `/dautu-vimo` gọi khi không có chủ đề hoặc hỏi chu kỳ.
- Số thật 19/12/2026: PMI 52,1 (giảm từ 52,3), bán lẻ +16,7%, chênh lệch 10 năm − 1 tháng −3 điểm % (đảo ngược), CPI 3,14% (giảm từ 5,09%), GDP 2025 8,02%.

## Bước 2. Nguyên tắc vàng GDP > CPI

Bảng theo năm: tăng trưởng GDP thực (World Bank) so với CPI bình quân năm; năm CPI không thấp hơn GDP gắn nhãn thu nhập thực bị bào mòn.

- Module thuần `domain/golden_rule.py`, hàm `golden_rule(gdp_years, cpi_monthly)`. CPI năm là bình quân 12 tháng CPI so cùng kỳ của World Bank (`wb_vn_cpi_yoy`, từ 2010), lệch số bình quân chính thức khoảng 0,1 điểm (2011: 18,64% so với 18,58%; 2015: 0,65% so với 0,63%). Năm thiếu GDP hoặc chưa đủ 12 tháng không xếp loại; năm hiện tại chưa đủ ghi riêng (`nam_chua_du`) kèm số tháng.
- Trang Vĩ mô: bảng trong khối Tăng trưởng GDP Việt Nam (`/internal/macro/gdp` → `nguyen_tac_vang`). MCP: `gdp_viet_nam` → `nguyen_tac_vang` (chỉ số công khai, không có dự báo chủ sở hữu nhập).
- So năm nay với chỉ tiêu và dự báo để ở bước 3, khi đã đọc CPI bình quân chính thức của Cục Thống kê.
- Số thật 19/12/2026: 16 năm 2010–2025, 5 năm thu nhập thực bị bào mòn (2010, 2011, 2012, 2013, 2020); 2026 mới có 7 tháng CPI World Bank.

## Bước 3. CPI bình quân cùng kỳ so với chỉ tiêu

Đọc số "Bình quân N tháng năm …, CPI tăng …%" và lạm phát cơ bản trong bài CPI hằng tháng của Cục Thống kê; chỉ tiêu do chủ sở hữu nhập kèm nguồn.

- Bộ đọc `parse_nso_cpi(text, field=…)` trong `market/leading.py`: `avg_ytd` đọc câu "Bình quân N tháng (đầu) năm YYYY, CPI tăng X%" (cũng nhận "Tính chung N tháng…", tháng 12 là "Bình quân năm YYYY"), `core_avg_ytd` đọc phần "; lạm phát cơ bản tăng Y%" ngay sau trong cùng câu. Số tháng trong câu phải đúng tháng ở tiêu đề bài, không thì bỏ qua. Không tự tính bình quân từ các tháng.
- Hai chỉ báo mới trong `config/macro-indicators.json`: `vn_cpi_avg_ytd`, `vn_core_cpi_avg_ytd` (nguồn `nso_cpi` kèm `field`, nhập tay khi thiếu, theo tháng). API bài viết của Cục Thống kê chỉ trả 20 bài gần nhất (từ tháng 6/2026), nên các tháng và năm trước đó chỉ có khi nhập tay.
- Chỉ tiêu: thêm loại `cpi_target` ("Chỉ tiêu lạm phát") vào danh sách dự báo chủ sở hữu nhập (`vn-gdp-forecasts.json`, cùng ô nhập, bắt buộc tên nguồn và ngày công bố). Một năm có nhiều chỉ tiêu thì lấy chỉ tiêu công bố muộn nhất.
- Module thuần `domain/inflation_target.py`, hàm `inflation_vs_target(avg, core, targets)`: mỗi năm lấy tháng bình quân mới nhất, kèm lạm phát cơ bản cùng tháng, chênh lệch với chỉ tiêu (`chenh`) và `vuot` khi bình quân cao hơn chỉ tiêu; năm chưa có chỉ tiêu thì không so, ghi lý do.
- Trang Vĩ mô: mục "Lạm phát bình quân so với chỉ tiêu" trong khối Tăng trưởng GDP Việt Nam (`/internal/macro/gdp` → `lam_phat_chi_tieu`). MCP: `gdp_viet_nam` → `lam_phat_binh_quan`, chỉ số Cục Thống kê, không có chỉ tiêu chủ sở hữu nhập.

## Bước 4 và 5. Lãi suất ngắn–dài, truyền dẫn tiền tệ

Chênh lệch TPCP 10 năm với liên ngân hàng qua đêm và 1 tháng theo ngày, cảnh báo khi âm; M2 so cùng kỳ, lãi suất liên ngân hàng, OMO ròng với hướng đi; nhãn nới lỏng hay thắt chặt chỉ theo ngưỡng chủ sở hữu đặt.

- Ngưỡng (chủ sở hữu chọn 19/12/2026): lãi suất liên ngân hàng 1 tháng so với 20 phiên trước, giảm từ 0,5 điểm % trở lên là "nới lỏng", tăng từ 0,5 điểm trở lên là "thắt chặt", còn lại "trung tính"; dưới 21 phiên thì không gắn nhãn. M2 và OMO chỉ hiện hướng, không quyết định nhãn.
- Module thuần `domain/monetary_transmission.py`: `rate_spread(vn10y, on, m1)` lấy các ngày có đủ ba số, `dao_nguoc_*` khi chênh âm, `dao_nguoc_tu` là ngày bắt đầu chuỗi đảo ngược đang diễn ra, `canh_bao` khi đang đảo ngược. `transmission(m2, on, m1, omo, today)`: M2 so cùng tháng năm trước (hai số gốc đi kèm), liên ngân hàng so với 20 phiên trước, OMO bơm (mua kỳ hạn) 5 phiên so với 5 phiên trước.
- OMO ròng = bơm trừ khoản đáo hạn trong 5 phiên; chỉ tính khi các phiên trong kho lùi đủ 91 ngày (kỳ hạn dài nhất) trước phiên đầu của cửa sổ, không thì ghi ngày đủ. Kho OMO chỉ có mua kỳ hạn, không có tín phiếu hút về, nên luôn ghi kèm.
- Trang Vĩ mô: khối "Lãi suất ngắn–dài và truyền dẫn tiền tệ" sau Mốc chu kỳ lãi suất (`/internal/macro/transmission`). MCP: công cụ mới `truyen_dan_tien_te` (60 ngày chênh lệch gần nhất).
- Số thật 19/12/2026: 54 ngày có đủ ba số, 52 ngày lãi 1 tháng cao hơn TPCP 10 năm, đảo ngược liên tục từ 26/11/2026 (17/12: 7,46% so với 4,46%); 1 tháng tăng 1,7 điểm so với 18/11 nên nhãn "thắt chặt". OMO ròng đủ từ 12/02/2027.
- M2 (soát 19/12/2026, chủ sở hữu chọn): trang NHNN ghi từ kỳ tháng 10/2025 số liệu đổi phương pháp (phân tổ lại khu vực, loại giấy tờ có giá do TCTD khác trong nước mua). Tháng 9/2025 theo phương pháp cũ là 19.981.000 tỷ, tháng 10/2025 theo phương pháp mới là 18.728.084 tỷ, nên không ghép được; điểm tháng 9/2025 đã gỡ khỏi kho.
  - `M2_METHOD` trong `domain/monetary_transmission.py`: chỉ so khi cả hai tháng từ 10/2025 trở đi, kể cả khi số cũ được nhập lại. Không so được thì `ly_do_cung_ky` ghi lý do; so cùng kỳ có từ số tháng 10/2026.
  - Thêm mức tăng so với cuối năm trước (`tang_so_cuoi_nam`): tháng 9/2026 tăng 8,36%, khớp số NHNN công bố.

## Chỉ tiêu GDP và dòng chỉ tiêu của nguyên tắc vàng (chủ sở hữu, 19/12/2026)

- Loại mới `gdp_target` ("Chỉ tiêu GDP") trong danh sách dự báo và chỉ tiêu chủ sở hữu nhập (`vn-gdp-forecasts.json`). Chỉ tiêu GDP được xếp hạng so với các năm World Bank như dự báo GDP, nhưng ghi "(chỉ tiêu)".
- `target_row(targets, cpi_avg_ytd)` trong `domain/golden_rule.py`: năm mới nhất có chỉ tiêu GDP, so với chỉ tiêu lạm phát cùng năm và CPI bình quân từ đầu năm của Cục Thống kê. Mỗi loại lấy chỉ tiêu công bố muộn nhất. Thiếu một vế thì vế đó để trống kèm lý do. Không tính vào số năm thu nhập thực bị bào mòn.
- Chỉ hiện trên trang Vĩ mô (`/internal/macro/gdp` → `nguyen_tac_vang.chi_tieu`); MCP không có, vì chỉ tiêu là số chủ sở hữu nhập.
