---
name: dautu-thitruong
description: "Bảng nhanh thị trường từ dữ liệu công khai trên máy — VN-Index, P/E và P/B của VN-Index và VN30, chỉ số châu Á, giá vàng, OMO, tự doanh, khối ngoại. Dùng khi người dùng gõ /dautu-thitruong hoặc hỏi thị trường hôm nay thế nào."
argument-hint: "(không cần)"
---

# Bảng nhanh thị trường

## Lấy dữ liệu (server dautucophieu-cong-khai, gọi song song được)

1. `gia_ngay` với ma "VNINDEX", so_phien 20.
2. `dinh_gia_chi_so`: VNINDEX pe, VNINDEX pb, VN30 pe, VN30 pb, mỗi chuỗi so_diem 20.
3. `chi_so_chau_a`, `gia_vang`, `omo` với so_phien 5.
4. `tu_doanh` và `khoi_ngoai`, mỗi công cụ so_phien 60; `cung_chieu` với so_phien 20.
5. `khoi_ngoai` thêm một lần với so_phien 20, cho phần khối ngoại xả tập trung.
6. Chỉ khi người dùng hỏi ngành nào đi cùng thị trường, ngành tấn công hay phòng thủ: `tuong_quan_nganh`.
7. Chỉ khi người dùng hỏi margin hay dư nợ cho vay của công ty chứng khoán: `du_no_cho_vay`.
8. Chỉ khi người dùng hỏi VN-Index ở đáy, đã rẻ chưa hay các lần giảm trước ra sao: `day_mot_nam`.
9. Chỉ khi người dùng hỏi cả sàn đã giảm bao nhiêu, bán tháo hay mã giảm sàn: `muc_roi_ca_san`.
10. Chỉ khi người dùng hỏi có nên bắt đáy mã đã giảm sâu: `ma_roi_sau` (kèm ma khi hỏi về một mã).

## Trình bày

1. **VN-Index**: phiên mới nhất trong kho, điểm đóng, khối lượng; thay đổi so với phiên trước và so với 20 phiên trước, ghi rõ hai phiên dùng để tính.
2. **Định giá**: bảng P/E, P/B mới nhất của VN-Index và VN30, kèm thấp nhất và cao nhất trong 20 điểm.
3. **Châu Á**: tên, giá, % thay đổi như trong kho.
4. **Vàng**: giá mua/bán từng loại, đơn vị và thời điểm.
5. **OMO**: các phiên gần nhất, khối lượng và lãi suất.
6. **Tự doanh và khối ngoại 60 phiên**: với mỗi bên, tổng mua, bán, ròng toàn sàn (tỷ đồng), 5 mã mua ròng và 5 mã bán ròng mạnh nhất; ghi phiên đầu, phiên cuối, số phiên thiếu và số phiên chậm.
7. **Khối ngoại xả tập trung 20 phiên**: các mã bán ròng mạnh có cờ xả tập trung (tỷ trọng từ 10% trong tổng bán ròng của khoảng), mỗi mã kèm tỷ trọng (phần trăm) và giá trị bán ròng (tỷ đồng); ghi tổng bán ròng của mọi mã bị bán ròng (tỷ đồng) và khoảng phiên. Không mã nào từ 10% thì nói là không có. Tỷ trọng không nói lên lý do khối ngoại bán.
8. **Cùng chiều 20 phiên**: các mã khối ngoại và tự doanh cùng mua ròng, cùng bán ròng (tỷ đồng mỗi bên); ghi khoảng phiên, số phiên bỏ và số phiên chậm.
9. Có `tuong_quan_nganh`: bảng ngành, số mã, tương quan và beta 250 phiên, nhãn (không có thì ghi ly_do_nhan), mức đổi trong phiên VN-Index giảm từ 1% cạnh VN-Index; nêu ngày cuối và ngưỡng 0,8 và 0,6 của chủ sở hữu.
10. Có `du_no_cho_vay`: dư nợ quý mới nhất (nghìn tỷ đồng, gồm cả ứng trước tiền bán), số lần so với vốn chủ cạnh mức cao nhất từ 2021, đổi so với quý trước; nêu quý của số và quý đang chờ nếu có. Số cuối quý không cho biết áp lực giải chấp hôm nay. Hỏi margin cao có báo trước đợt giảm không: thêm bảng các đợt VN-Index giảm từ 15% kể từ 2021 (đỉnh, đáy, mức giảm, tỷ lệ đã biết lúc ở đỉnh) và nói kết quả đo là chưa thấy, với rất ít đợt.
11. Có `day_mot_nam`: chỉ số cách đáy và đỉnh 1 năm bao nhiêu; bảng 20, 60, 120, 250 phiên sau đáy 1 năm cạnh ngày thường (số lần tăng trên số lần, trung vị); số lần còn giảm thêm hơn 10%. Nói rõ số lần ít, không kết luận đã rẻ hay sắp hồi.
12. Có `muc_roi_ca_san`: VN-Index thấp hơn đỉnh 1 năm bao nhiêu cạnh mã đứng giữa, tỷ lệ mã giảm từ 30% và 50%; bảng hôm nay cạnh các đáy trước (đợt chưa kết thúc ghi "thấp nhất đến nay"); số mã giảm sát sàn. Không nói là sắp hồi.
13. Có `ma_roi_sau`: bảng ba nhóm theo hai cách mua (số lượt, trung vị sau 250 phiên, tỷ lệ có lúc mất thêm từ 30%), nêu số đợt; trung vị hai cách trái chiều thì nói chưa kết luận được về lời. Không nói nên mua.
14. **Thiếu**: mục nào trả `thieu` thì ghi lý do nguyên văn; phiên trống giữa các ngày thì nói là thiếu, không lấp.
15. **Nguồn** và thời điểm lấy.

## Quy tắc

- Không đoán số, không nội suy, không dự báo, không khuyến nghị mua bán.
- Không nhắc tới danh mục hay giao dịch của người dùng.
