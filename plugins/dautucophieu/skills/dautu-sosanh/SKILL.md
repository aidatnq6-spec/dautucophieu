---
name: dautu-sosanh
description: "So sánh hai đến bốn mã cổ phiếu HOSE cạnh nhau từ dữ liệu công khai trên máy: ngành, giá, kết quả kinh doanh, EPS, cổ tức, chỉ số tài chính. Dùng khi người dùng gõ /dautu-sosanh <MÃ1> <MÃ2> … hoặc nhờ so sánh vài mã."
argument-hint: "<MÃ1> <MÃ2> [MÃ3] [MÃ4] (ví dụ FPT CMG)"
---

# So sánh: $ARGUMENTS

Các mã là những từ người dùng gõ sau lệnh, viết hoa, từ 2 đến 4 mã. Ít hơn 2 thì hỏi lại; nhiều hơn 4 thì chỉ lấy 4 mã đầu và nói rõ.

## Lấy dữ liệu (server dautucophieu-cong-khai, gọi song song được)

Với từng mã:
1. `thong_tin_ma`.
2. `gia_ngay` với so_phien 60.
3. `bao_cao_tai_chinh` với ky "nam", so_ky 3; thêm ky "quy", so_ky 8.
4. `eps_co_tuc` với so_ky 4.
5. `chi_so_tai_chinh` với so_ky 4.
6. `dinh_gia_ma`.
7. `chat_luong_bao_cao` (chỉ dùng dấu hiệu Sống nhờ tài trợ bên ngoài).

## Trình bày

1. **Một bảng chung**, mỗi mã một cột: ngành, nhóm chỉ số, giá đóng phiên mới nhất (kèm ngày), thay đổi 60 phiên, doanh thu và lợi nhuận 3 năm, EPS gần nhất, cổ tức gần nhất, số cổ phiếu lưu hành, vốn hoá, P/E, P/B do VNDirect công bố (kèm ngày).
   **Dòng tiền**: thêm vào bảng chung một dòng mẫu dấu CFO · CFI · CFF của 3 năm (mau_dau_dong_tien của `bao_cao_tai_chinh` năm, nguyên văn phần dấu, ví dụ 2023 + − + · 2024 + − −) và một dòng Sống nhờ tài trợ bên ngoài (dấu hiệu outside_funding của `chat_luong_bao_cao`): bật, không bật, hoặc chưa đánh giá được kèm lý do trong detail. Mã nào bật thì ở Khác biệt chính nêu CFO, CFI, CFF từng năm trong detail: kinh doanh không đủ tiền cho đầu tư và phải vay, phát hành bù vào cả 3 năm. Đây là điểm cần đọc kỹ báo cáo, không kết luận xấu; ngân hàng, chứng khoán, bảo hiểm không có dấu hiệu này thì ghi không áp dụng.
   **Chu kỳ tiền**: thêm vào bảng chung các dòng số ngày tồn kho, thu tiền khách hàng, trả người bán và chu kỳ chuyển đổi tiền mặt của năm gần nhất cả hai mã có (chu_ky_tien của `bao_cao_tai_chinh` năm), nguyên số; nói mã nào giam tiền lâu hơn và ở khâu nào. Hai mã khác ngành thì nói chu kỳ khác nhau một phần do ngành. Dòng Kéo dài trả người bán khi thiếu tiền (supplier_stretch của `chat_luong_bao_cao`) khi một mã bật.
2. **Chỉ số tài chính**: chỉ đặt cạnh nhau những chỉ số mà mọi mã đều có. Doanh nghiệp thường: xếp các dòng theo nhom_chi_so của `chi_so_tai_chinh` (Khả năng thanh toán, Hoạt động, Nợ và đòn bẩy, Sinh lợi, Cổ tức và thị trường, Dòng tiền, Tăng trưởng; bài Các phương pháp phân tích BCTC), mỗi nhóm một dòng tiêu đề. Ngân hàng, chứng khoán, bảo hiểm có bộ chỉ số khác doanh nghiệp thường; khác loại thì tách bảng và nói rõ là không so trực tiếp được.
3. **Khác biệt chính**: 3 đến 5 gạch đầu dòng, chỉ nêu điều số trong bảng cho thấy.
4. **Thiếu**: mục nào trả `thieu` thì ghi mã, mục và lý do nguyên văn; ô thiếu trong bảng để "thiếu", không để trống.
5. **Nguồn** và thời điểm lấy của từng mã.

## Quy tắc

- Lợi nhuận cho EPS, P/E là npat_parent (LNST công ty mẹ). equity là vốn chủ GỒM cổ đông không kiểm soát: vốn chủ công ty mẹ = equity − minority_equity cùng kỳ. Xem pham_vi và ten_dong mà công cụ trả về.
- Chỉ nói một kỳ "không có trong kho" khi công cụ trả `thieu` cho đúng kỳ đó; kỳ chỉ nằm ngoài số kỳ đã xin thì gọi lại với so_ky lớn hơn.
- Không đoán số, không nội suy, không lấy số từ kiến thức có sẵn hay nguồn ngoài.
- Mọi phép tính (thay đổi %, đổi đơn vị sang tỷ đồng) chỉ dùng số trong kho và ghi rõ kỳ dùng để tính.
- Không xếp hạng "nên mua mã nào", không khuyến nghị mua bán, không đặt giá mục tiêu.
- Không hỏi, nhắc hay suy đoán danh mục, giá vốn, danh sách theo dõi của người dùng.
