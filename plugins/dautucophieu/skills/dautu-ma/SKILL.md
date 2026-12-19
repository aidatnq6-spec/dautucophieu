---
name: dautu-ma
description: "Tóm tắt một mã cổ phiếu HOSE từ dữ liệu công khai trên máy — hồ sơ, giá, kết quả kinh doanh, EPS, cổ tức, sự kiện, cổ đông, giao dịch nội bộ. Dùng khi người dùng gõ /dautu-ma <MÃ> hoặc nhờ tóm tắt nhanh một mã."
argument-hint: "<MÃ> (ví dụ FPT)"
---

# Tóm tắt một mã: $ARGUMENTS

Mã là phần người dùng gõ sau lệnh, viết hoa. Không có mã thì hỏi lại, không tự chọn.

## Lấy dữ liệu (server dautucophieu-cong-khai, gọi song song được)

1. `thong_tin_ma`: niêm yết HOSE, ngành ICB, VN30/VN100.
2. `gia_ngay` với so_phien 20.
3. `bao_cao_tai_chinh` với ky "quy", so_ky 8 (đủ để so cùng kỳ năm trước); thêm ky "nam", so_ky 3.
4. `chi_so_tai_chinh` với so_ky 4: ROAE, ROIC, biên lợi nhuận, nợ vay/vốn chủ, khả năng trả lãi… theo tên ở ten_chi_so.
5. `eps_co_tuc` với so_ky 8.
6. `su_kien_doanh_nghiep`, `co_dong_ban_lanh_dao`, `giao_dich_noi_bo`.
7. `dinh_gia_ma`: vốn hoá, P/E, P/B do VNDirect công bố; `so_sanh_nganh`: vị trí của mã trong ngành ICB; `dinh_gia_lich_su`: P/E, P/B so với 3 và 5 năm của chính mã.
8. `thuyet_minh` 4 quý: khoản nào làm doanh thu, chi phí tài chính hay nợ vay đổi lớn.
9. `lich_su_gia` từ 3 năm trước: giá cuối tháng, đã điều chỉnh khi kho có (dieu_chinh), kèm các đợt thưởng hay phát hành.
10. `chuoi_gia_tri`: chuỗi giá trị của ngành và các yếu tố vĩ mô.
11. `van_ban_cong_bo` khi canh_bao_loi_nhuan_ngoai_ban_hang vượt ngưỡng hoặc nợ vay tăng mạnh: tu_khoa "thoái vốn", "thu nhập khác", "mua rẻ" cho khoản lãi lớn; "vay và nợ thuê tài chính" hoặc tên ngân hàng cho bên cho vay và số tiền, con_nua true thì gọi lại với bo_qua = bo_qua_tiep tới khi gặp thuyết minh vay; gặp bảng kỳ hạn trả gốc của thuyết minh vay thì liệt kê các khoản vay dài hạn bắt đầu trả gốc trong 12 tháng sau ngày khóa sổ của báo cáo (bên cho vay, số dư, ngày bắt đầu trả gốc, trang) và so với dòng vay dài hạn đến hạn trả của chính báo cáo đó; báo cáo chỉ ghi khoảng thời gian trả gốc nên không tính số tiền đến hạn, chỉ nêu số dư khoản vay. Dấu hiệu nợ vay đến hạn trong 12 tháng lớn chỉ thấy phần đã xếp vào vay ngắn hạn; không tu_khoa để xem nghị quyết, quyết định gần nhất. Trích nguyên văn kèm văn bản và trang; chữ OCR có thể sai số, không sửa.
12. `thuyet_minh_gian_tiep` với so_bao_cao 3: cam kết vốn, tiền thuê theo kỳ hạn, nợ tiềm tàng, giao dịch với bên liên quan; có tranh_chap thì nêu câu trích, không đoán công ty là bên kiện hay bị kiện. Thiếu mục thì nói là báo cáo không có mục đó.
13. `chat_luong_bao_cao`: F-Score Piotroski (hoặc điểm sức khỏe ngành) và các dấu hiệu cần xem kỹ, gồm M-Score Beneish, F-Score Dechow và các thủ thuật kế toán: năm gột rửa, hộp bánh dự phòng (ngân hàng), lãi đầu tư không về tiền, lãi bán khoản đầu tư một lần lớn (từ 30% lợi nhuận trước thuế năm), thu nhập khác bất thường lớn (bồi thường, lãi mua rẻ…), lãi vay ghi nhận mà không trả, lãi vay vốn hoá lớn (tiền lãi đã trả vượt xa chi phí lãi vay), nợ vay đến hạn trong 12 tháng lớn (vay ngắn hạn gấp 1,5 lần tiền và đầu tư ngắn hạn), số dư đẹp đúng ngày chốt năm, lãi đánh giá lại chiếm phần lớn lợi nhuận và lãi FVTPL, lỗ nằm ở AFS (công ty chứng khoán).

## Trình bày (tiếng Việt, gọn, bảng khi có nhiều số)

1. **Hồ sơ**: ngành, nhóm chỉ số.
2. **Giá**: phiên mới nhất trong kho, giá đóng, cao/thấp 20 phiên. Thay đổi % chỉ tính từ hai giá trong kho và ghi rõ hai phiên dùng để tính.
   Giá 3 năm (cuối tháng): nêu cao, thấp kèm tháng. Giá đã điều chỉnh thì được tính % thay đổi 1 và 3 năm (ghi hai tháng dùng để tính); giá chưa điều chỉnh mà có đợt thưởng hay phát hành ở giữa thì không tính % qua đợt đó và ghi rõ lý do.
3. **Kết quả kinh doanh**: 4 quý gần nhất kèm cùng kỳ năm trước, và 3 năm gần nhất với các dòng có trong kho (doanh thu, lợi nhuận, dòng tiền…). Số gốc là đồng; đổi sang tỷ đồng khi trình bày và ghi đơn vị.
4. **So với ngành** (`so_sanh_nganh`): ghi ngành và cấp ICB mà công cụ trả về (cấp 4 là nhóm hẹp như Xây dựng công trình, cấp 3 rộng hơn như Công nghiệp tổng hợp, cấp 2 là ngành rộng), quý so và số doanh nghiệp cùng ngành. Một bảng các chỉ số mà mã nằm ngoài khoảng tứ phân vị 25–75%: tên chỉ số, giá trị của mã, trung vị, khoảng 25–75%, thứ hạng. Các chỉ số còn lại chỉ nói gọn là nằm trong khoảng giữa của ngành. Với các chỉ số lệch khỏi ngành, dùng theo_quy (4 quý) để nói mã đang tiến gần hay xa dần trung vị, ghi các quý dùng; quý trung vị null thì nói là không đủ doanh nghiệp, không lấp. Tỷ lệ đổi sang % khi trình bày. Không nói tốt hay xấu chỉ vì cao hay thấp hơn trung vị (nợ vay, số ngày phải thu, tồn kho cao chưa chắc tốt). Với doanh nghiệp thường, thêm một câu về ô ma trận BCG (kèm hai trục và câu chiến lược công cụ trả về; nếu có nhận xét dòng tiền thì nêu, cảnh báo thì nói rõ là cảnh báo) và một câu về cấu trúc vốn (tỷ lệ nợ so với trung vị ngành, nhóm và câu nhắc); thiếu thì nói lý do công cụ ghi. Ngân hàng được so với các ngân hàng HOSE trên 9 chỉ số (NPL, nợ quá hạn, bao phủ nợ xấu, NIM, LDR, tăng trưởng cho vay, vốn chủ/tài sản, ROAA, ROAE); công ty chứng khoán được so với các mã HOSE thuộc ICB cấp 4 Dịch vụ đầu tư trên 5 chỉ số; bảo hiểm được so với 4 mã bảo hiểm HOSE còn lại (gồm cả nhân thọ BVH, nói rõ khi so tỷ lệ kết hợp và biên).
   **Định giá**: vốn hoá, P/E, P/B từ `dinh_gia_ma` kèm ngày. Nếu canh_bao_loi_nhuan_ngoai_ban_hang của `bao_cao_tai_chinh` vượt ngưỡng thì nêu tỷ lệ, kỳ và nói P/E dựa nhiều vào lợi nhuận không từ bán hàng. Thiếu thì ghi thiếu; nếu tự tính thì ghi rõ là tự tính và công thức.
   **Chi phí vốn** (chi_phi_von của `dinh_gia_ma`, doanh nghiệp thường): một câu Ke (Rf, beta, ERP Damodaran kèm ngày), WACC kèm tỷ trọng nợ vay và Kd (nói khi Kd lấy Rf), và ROIC 4 quý so với WACC cùng quý (dưới WACC là hủy giá trị theo bài 3.2); thêm beta_theo_nganh của `so_sanh_nganh` cạnh beta riêng khi hai số lệch nhau rõ. Thêm một câu beta theo khung (beta_khung: 100/250/500 phiên, so với VN30, R² 250 phiên và phần rủi ro riêng 1 − R²; β < 1 phòng thủ, β > 1 tấn công), và nói beta kém tin cậy khi thanh_khoan.kem_tin_cay. Nêu vị trí của mã so với đường SML (sml.ma: lợi suất 250 phiên, kỳ vọng CAPM, alpha), nói rõ là quá khứ. Nêu hạng tổng hợp và Kd tổng hợp (kd_tong_hop) cạnh Kd thực tế khi có. Nêu tăng trưởng ngầm định theo FCFE (dcf_fcfe, chiết khấu bằng Ke) cạnh DCF ngược theo FCFF; nói khi vay ròng làm FCFE dao động mạnh. Nêu cấu trúc vốn tối ưu (cau_truc_toi_uu: nợ hiện tại, mức tối ưu, nhánh) và nói không đủ kết luận khi phang. Thiếu thì nói lý do công cụ ghi; đây là ước tính, không kết luận từ chênh lệch nhỏ.
   **Bội số và DCF ngược** (boi_so_tham_chieu và phần dcf của chi_phi_von, `dinh_gia_ma`): P/E, P/B của mã cạnh trung vị cùng nhóm HOSE (nêu nhóm, số mã, outlier đã bỏ; nêu khi lech_nganh cho thấy cao hoặc thấp bất thường so với rào Tukey của nhóm; P/B cao vì ROE cao hơn ngành thì nói là xứng với ROE, không phải đắt; nhóm phân tán rộng thì nói so sánh kém tin cậy; P/E cao vì lợi nhuận 4 quý giảm mạnh thì nói là do lợi nhuận, không phải do giá), EV/EBITDA hiện tại cạnh trung vị 20 quý của chính mã, và mức tăng trưởng FCFF giá hôm nay hàm ý (DCF ngược, kèm một câu về bảng độ nhạy); DCF chỉ để tham khảo, không phải giá hợp lý.
   **So với lịch sử của chính mã** (`dinh_gia_lich_su`): một bảng P/E và P/B, mỗi dòng có giá trị hiện tại (hien_tai: tính trên giá phiên mới nhất khi nguon_gia là "phiên mới nhất", nếu không thì giá cuối chuỗi tháng), trung vị và khoảng 25–75% của 3 năm và 5 năm theo chuỗi tháng, thấp nhất, cao nhất, và thang_thap_hon_hien_tai (bao nhiêu tháng thấp hơn hiện tại). Ghi rõ đây là số tự tính theo cong_thuc của công cụ, ghi ngày và giá của điểm hiện tại (hien_tai.ngay, hien_tai.gia) và ngày cuối của chuỗi tháng (ngay_cuoi); nếu hien_tai.ngay cũ hơn ngày của `dinh_gia_ma` thì nói rõ hai ngày khác nhau. Không đặt P/E của `dinh_gia_ma` cạnh trung vị lịch sử như cùng một cách tính. Tháng bị bỏ (bo_qua_lo, bo_qua_thieu) khác 0 thì nêu số tháng.
5. **Ngành và vĩ mô** (`chuoi_gia_tri`): công cụ trả mọi chuỗi của ngành ICB, không cho biết mã có thuộc chuỗi hay không; chọn chuỗi sát với hoạt động của mã và nói rõ khi chưa chắc. Ghi chuỗi đã duyệt hay chưa; chưa duyệt thì không nói ngành thuận lợi hay bất lợi chung, chỉ nêu từng yếu tố. Một bảng các yếu tố chính: yếu tố, chỉ báo, chiều 1 tháng, tốt hay xấu cho ngành, trọng số, ngày của số; yếu tố chưa đánh giá được thì ghi lý do. Thêm hiệu suất bình quân của cả ngành (1 tháng, 1 năm, từ đầu năm, kèm số mã có giá và ngày của giá; ngày giá cũ hơn phiên gần nhất thì nói rõ) và P/E, P/B trung vị của ngành so với trung vị 5 năm, kèm số mã đang thấp hơn trung vị 5 năm của chính nó; ghi ngày cũ nhất và mới nhất của số định giá, và nêu số mã chưa đủ 60 tháng nếu khác 0; nói rõ đây là cả ngành ICB, không riêng chuỗi. Ngành chưa có chuỗi thì nói là thiếu, không suy từ ngành khác.
6. **EPS, cổ tức, số cổ phiếu lưu hành**; nếu có shares_check thì nêu hai nguồn đang lệch.
7. **Chất lượng báo cáo** (`chat_luong_bao_cao`): điểm và mức (ghi năm hoặc quý); rồi chỉ các dấu hiệu bật (flag true), mỗi dấu hiệu một dòng kèm số trong detail và quy tắc; M-Score, F-Score Dechow nêu điểm (value) và ngưỡng kể cả khi không bật; dấu hiệu không đánh giá được thì gộp một dòng với lý do. Các dấu hiệu thủ thuật kế toán (năm gột rửa, hộp bánh dự phòng, lãi đầu tư không về tiền, lãi bán khoản đầu tư một lần lớn (từ 30% lợi nhuận trước thuế năm), thu nhập khác bất thường lớn (bồi thường, lãi mua rẻ…), lãi vay ghi nhận mà không trả, lãi vay vốn hoá lớn (tiền lãi đã trả vượt xa chi phí lãi vay), nợ vay đến hạn trong 12 tháng lớn (vay ngắn hạn gấp 1,5 lần tiền và đầu tư ngắn hạn), số dư đẹp đúng ngày chốt năm, lãi đánh giá lại chiếm phần lớn lợi nhuận, lãi FVTPL, lỗ nằm ở AFS) khi bật thì nêu năm và số trong detail, kèm mục thuyết minh mà quy tắc gợi ý đọc. Đây là điểm cần đọc kỹ báo cáo, không kết luận gian lận.
8. **Sự kiện**: sắp tới trước, rồi gần đây nhất.
9. **Cổ đông lớn** (tối đa 5) và **giao dịch nội bộ** gần nhất.
10. **Thiếu**: mỗi công cụ trả `thieu` thì ghi tên mục và lý do nguyên văn.
11. **Nguồn**: nguồn và thời điểm lấy của từng nhóm số.

## Quy tắc

- Không đoán số: không nội suy, không ước lượng, không lấp chỗ trống bằng kiến thức có sẵn hay nguồn ngoài.
- Lợi nhuận cho EPS, P/E là npat_parent (LNST công ty mẹ). equity là vốn chủ GỒM cổ đông không kiểm soát: vốn chủ công ty mẹ = equity − minority_equity cùng kỳ. Xem pham_vi và ten_dong mà công cụ trả về.
- Chỉ nói một kỳ "không có trong kho" khi công cụ trả `thieu` cho đúng kỳ đó; kỳ chỉ nằm ngoài số kỳ đã xin thì gọi lại với so_ky lớn hơn.
- Cổ tức cổ đông nhận lấy từ dividends của `eps_co_tuc`; dòng dividends_paid của BCTC có thể gồm tiền trả cho cổ đông không kiểm soát.
- Điều gì chỉ là suy đoán thì ghi "Suy luận:" ở đầu câu.
- Không khuyến nghị mua bán, không đặt giá mục tiêu.
- Không hỏi, nhắc hay suy đoán danh mục, giá vốn, danh sách theo dõi của người dùng.
