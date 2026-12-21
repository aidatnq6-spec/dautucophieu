---
name: dautu-vimo
description: "Tóm tắt chỉ báo vĩ mô từ dữ liệu công khai trên máy — lạm phát, PMI, lãi suất, tỷ giá, lợi suất trái phiếu, hàng hóa, chỉ số Mỹ. Dùng khi người dùng gõ /dautu-vimo [chủ đề hoặc mã chỉ báo] hoặc hỏi vĩ mô đang thế nào."
argument-hint: "[chủ đề như \"lãi suất\", \"tỷ giá\", \"hàng hóa\", hoặc mã chỉ báo]"
---

# Vĩ mô: $ARGUMENTS

## Lấy dữ liệu (server dautucophieu-cong-khai)

1. Gọi `danh_sach_vi_mo` để biết mã nào đang có và trạng thái cập nhật.
2. Chọn chỉ báo:
   - Có chủ đề hoặc mã: lấy các mã trong danh sách khớp chủ đề đó (ví dụ lãi suất: vn_interbank_on, vn_interbank_1w, deposit_12m, vn10y, fed_effr, us10y; tỷ giá: usd_vnd_central, usd_vnd_free, dxy; hàng hóa: brent, wti, com_ các loại, xau_usd).
   - Không có gì: vn_cpi_yoy, vn_pmi, vn_interbank_on, deposit_12m, usd_vnd_central, usd_vnd_free, vn10y, us10y, dxy, brent.
   - Chỉ dùng mã có trong danh sách; mã không có thì ghi là thiếu.
3. Gọi `chi_bao_vi_mo` cho từng mã, so_diem 6.
4. Chủ đề lãi suất, Fed, GDP, chu kỳ hoặc không có chủ đề: gọi thêm `lo_trinh_fed`, `gdp_viet_nam` (so_nam 10) và `dieu_chinh_hay_dao_chieu`.
5. Không có chủ đề, hoặc hỏi nền kinh tế đang ở đâu trong chu kỳ: gọi thêm `nhom_chi_bao_vi_mo` (dẫn dắt, trùng, trễ theo bài MAI buổi 1). Hỏi lãi suất, đường lãi suất đảo ngược hay chính sách tiền tệ đang nới lỏng hay thắt chặt, tín dụng so với M2, tiền mặt trên M2: gọi `truyen_dan_tien_te`. Hỏi tài khóa, ngân sách, giải ngân đầu tư công, phối hợp chính sách, nợ công hay trần nợ công: gọi `tai_khoa`. Hỏi lãi suất điều hành, hành lang lãi suất hay dự trữ bắt buộc: gọi `hanh_lang_lai_suat`. Hỏi áp lực tỷ giá, chênh lệch lãi suất VND và USD, chênh lệch lạm phát Việt Nam và Mỹ, cán cân thanh toán hay dự trữ ngoại hối, hoặc chủ đề tỷ giá: gọi `ap_luc_ty_gia`. Hỏi GDP từng quý hay sốc cung, sốc cầu: gọi `bon_cu_soc`. Hỏi đồng hồ đầu tư, đang ở pha nào hay ngành nào hợp pha nào: gọi `dong_ho_dau_tu`. Hỏi một biến vĩ mô (lãi suất, tỷ giá, giá dầu, cầu trong nước, xuất nhập khẩu) tác động ngành nào: gọi `su_kien_vi_mo` với nhóm tương ứng. Hỏi xuất nhập khẩu, hàng hóa Hải quan theo tháng (dược, sắt thép, chất dẻo, than, dệt may, cao su, phân bón): gọi `xuat_nhap_khau`.

## Trình bày

1. Bảng: chỉ báo, giá trị mới nhất, ngày, giá trị kỳ trước, chiều thay đổi. Thay đổi chỉ tính từ hai quan sát trong kho.
2. Chỉ báo có trạng thái lỗi, hoặc ngày mới nhất đã cũ, thì ghi rõ "chưa cập nhật" kèm ngày. Trạng thái manual là chỉ báo nhập tay, chỉ xét theo ngày. Trạng thái da_ngung là chuỗi không còn nguồn đọc: không đưa vào bảng như số hiện hành, dùng mã ở thay_bang và ghi nguyên văn ghi_chu nếu người dùng hỏi tới mã đó.
3. **Thiếu**: mục nào trả `thieu` thì ghi lý do nguyên văn.
4. Lộ trình Fed: bảng năm, trung vị kỳ mới, kỳ trước, quy đổi số lần 0,25 so với biên độ hiện hành (chỉ là quy đổi). GDP: năm mới nhất và thứ hạng từ 1996; nguyên tắc vàng (nguyen_tac_vang): năm gần nhất GDP so với CPI bình quân và các năm thu nhập thực bị bào mòn. CPI bình quân từ đầu năm (lam_phat_binh_quan): số tháng, CPI bình quân và lạm phát cơ bản của Cục Thống kê. VN-Index: từ đầu năm, cách đỉnh, giảm sâu nhất và vùng theo quy ước, cạnh chiều lãi suất; không kết luận điều chỉnh hay đảo chiều.
5. Có `nhom_chi_bao_vi_mo` thì thêm bảng ba nhóm (dẫn dắt, trùng, trễ): chỉ báo, giá trị, ngày, hướng so với kỳ trước; chỉ báo thiếu ghi ly_do nguyên văn. Có `truyen_dan_tien_te` thì nêu chênh lệch mới nhất, canh_bao nếu có, nhãn kèm ngưỡng ±0,5 điểm của chủ sở hữu, hướng M2, liên ngân hàng, OMO, và tín dụng so với M2 kèm canh_bao nếu có; không tự kết luận ngoài nhãn đó. Hỏi nợ công thì từ no_cong của `tai_khoa` nêu nợ công/GDP kèm năm và loại số (thực hiện, điều chỉnh, sơ bộ, ước tính), khoảng cách tới trần, nhac nếu có; không cộng các phần thành tổng, không lấy số World Bank thay tổng. Có `tai_khoa` thì nêu thu, chi, vốn đầu tư (% dự toán hay kế hoạch, % so cùng kỳ), tiến độ giải ngân so cùng kỳ, nhãn kèm ngưỡng 10% của chủ sở hữu và mô tả phối hợp nguyên văn. Có `hanh_lang_lai_suat` thì nêu trần, lãi suất OMO, sàn (thiếu thì ghi lý do), số phiên vượt trần trong 20 phiên kèm nhãn, và phiên mới nhất đang trên hay dưới trần. Có `ap_luc_ty_gia` thì nêu nhãn và dấu hiệu dẫn dắt (thiếu thì ghi lý do), chênh lệch 1 tuần với SOFR, khoảng cách tới trần; bảng ba quý mới nhất: vãng lai, vốn và tài chính, lỗi và sai sót cạnh trung vị, tổng thể, nhãn; dự trữ kèm tháng; từ lam_phat nêu nhãn 12 tháng, chênh lệch tháng mới nhất và bình quân, nói rõ là bối cảnh dài hạn, không báo trước tỷ giá; không kết luận có đầu cơ, không dự báo tỷ giá. Có `bon_cu_soc` thì nêu GDP, CPI của quý gần nhất, mức đổi so với quý trước và xếp loại, không rõ thì ghi ly_do; không suy ra nguyên nhân. Có `dong_ho_dau_tu` thì nêu pha của quý mới nhất (pha trống thì nói chỉ nghiêng về pha nào, kèm ly_do), tài sản và ngành bài nêu cho pha đó, rồi bảng các ngành bài nêu: số năm hơn thị trường trên số năm có số, kèm số năm chỉ nghiêng; từ chuoi_theo_pha của pha đó nêu mỗi ngành các chuỗi giá trị kèm tỷ trọng tốt/xấu và yếu tố đang tốt, đang xấu (chuỗi chưa duyệt ghi rõ, ngành không có chuỗi ghi chưa có); nói rõ mỗi pha chỉ có vài năm, không gợi ý tỷ trọng. Có `su_kien_vi_mo` thì bảng mỗi dòng một chuỗi: khâu, chỉ báo, khi tăng là tốt hay xấu, trọng số, chiều 1 tháng (nhóm xuat_nhap_khau: tổng 3 tháng so cùng kỳ năm trước, ghi rõ) và tác động hiện tại; chuỗi chưa duyệt ghi rõ; không dự báo, không nêu mã. Có `xuat_nhap_khau` thì bảng mỗi dòng một mặt hàng: số các tháng, tổng 3 tháng so cùng kỳ năm trước kèm tháng cuối, chuỗi đọc dòng đó; tháng thiếu ghi thiếu, dòng không có số ghi lý do nguyên văn; nêu bản của số mỗi tháng (chính thức, điều chỉnh hay sơ bộ, từ ban_thang) và nói rõ khi phép so 3 tháng so số sơ bộ với số chính thức.
6. Một đoạn ngắn nêu những gì số cho thấy; không dự báo, không suy ra tác động lên mã cụ thể nào.

## Quy tắc

- Không đoán số, không nội suy, không lấy số từ kiến thức có sẵn hay nguồn ngoài.
- Không nhắc tới danh mục hay giao dịch của người dùng.
