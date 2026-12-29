# Cho vay theo thuyết minh BCTC

Chủ sở hữu duyệt ngày 29/12/2026.

## Vì sao
Từ 2026 (Thông tư 99) VNDirect trả 0 cho phải thu về cho vay; ứng dụng coi là thiếu. Khoản này nay nằm trong "Đầu tư nắm giữ đến ngày đáo hạn",
và chỉ thuyết minh của công ty còn tách riêng. BCTC đã có sẵn trong `data/filings/`, không cần thêm nguồn hay lượt tải.

## Đã đo (29/12/2026, BCTC quý 3/2026, 22 mã phi tài chính còn cho vay cuối 2025)
- 14 mã đọc được phần ngắn hạn, khớp từng đồng: MWG, VCG, KBC, KDC, DXG, GVR, NLG, SBT, CTD, HAH, DGW, GMD, BMP, FPT.
- NVL, VIC (ngắn hạn) lệch 2 đơn vị ở chữ số cuối do OCR; cột "giá trị có thể thu hồi" cộng khớp.
- MSN, REE, TLG, CMG không thấy dòng cho vay; PNJ ghi "-".
- PAN quý 3 chỉ ghi phần cho bên liên quan vay (47 tỷ), nằm dưới "Trong đó"; bản bán niên ghi đủ (869 tỷ).
- Cột đầu năm 2026 có khi khác số VNDirect cuối 2025 vì công ty tính thêm lãi phải thu hoặc khoản khác (VCG 7.176 so với 6.140 tỷ).

## Quy tắc đọc
1. Chỉ BCTC hợp nhất (hoặc BCTC của công ty không có công ty con), kỳ từ 2026, mã phi tài chính.
2. Chỉ bảng thuyết minh "Đầu tư nắm giữ đến ngày đáo hạn"; ngắn hạn và dài hạn đọc riêng, cuối kỳ và đầu năm đọc riêng.
3. Nhận dòng "Cho vay" khi mọi dòng cấp trên cùng cộng đúng bằng dòng tổng của bảng, **và** tổng đó có trên bảng cân đối (dòng 123 hoặc 265),
   không có dung sai. Dòng tổng OCR hỏng thì được cộng thẳng ra số trên bảng cân đối.
4. Cột giá gốc không khớp thì thử cột "giá trị có thể thu hồi", so với giá gốc cộng dự phòng trên bảng cân đối; số lấy từ cột này ghi rõ là
   sau dự phòng.
5. Bảng có nhiều dòng cho vay (VIC, KBC) thì cộng lại và liệt kê từng dòng. Dòng "Lãi cho vay" riêng không cộng vào.
6. Không nhận dòng nằm dưới "Trong đó", dòng con của một dòng khác, hoặc dòng chỉ ghi bên liên quan khi bảng không có dòng còn lại.
7. Hai cách đọc ra hai số khác nhau thì không nhận số nào.
8. Không đọc được thì ghi thiếu, kèm một trong các lý do: chưa có BCTC của kỳ; không thấy dòng cho vay; các dòng không cộng khớp; chỉ có phần của
   bên liên quan. "Không thấy dòng" không được viết thành "không cho vay". Dòng ghi "-" thì hiện "công ty ghi -".

## Hiện ở đâu
Trang mã, tab Thuyết minh & rủi ro, khối "Phải thu", ngay dưới câu "cho vay và phải thu khác so với vốn chủ". Phần nhỏ "Cho vay theo thuyết minh":
- mỗi kỳ có BCTC từ 2026 một dòng: ngắn hạn, dài hạn, mỗi phần gồm đầu năm, cuối kỳ và thay đổi; tên BCTC, trang, đường dẫn bản gốc;
- cùng kỳ có bản tự lập và bản soát xét thì lấy bản soát xét hoặc kiểm toán; bản đó không đọc được thì lấy bản tự lập và ghi rõ;
- câu nhắc: chỉ so đầu năm với cuối kỳ trong cùng một thuyết minh; cách tính khác số VNDirect trước 2026.

## Cách làm
- `market/loan_notes.py`: hàm đọc thuần trên các trang văn bản, và hàm dựng phần xem từ `data/filings/`. Tính lúc xem (đo cả 42 mã dưới 3 giây),
  không thêm bước vào lượt 20:00, không thêm tệp dữ liệu.
- Một đường dẫn nội bộ đọc theo mã, một component web, từ khóa Tìm kiếm.
- Test trước: mỗi dạng bảng đã gặp một ca (nhiều dòng, tổng ở đầu bảng, sáu cột, OCR lệch, "Trong đó", dòng "-"), dùng số tự đặt.
- Đo lại trên dữ liệu thật trước khi merge và báo số mã đọc được, đối chiếu bằng mắt từng mã với nguyên văn.

## Không làm
- Không ghi vào `st_loans_receivable`, `lt_loans_receivable`; không nối với chuỗi VNDirect; không đổi nhãn Chất lượng báo cáo, trung vị ngành,
  hay tỷ lệ cho vay trên vốn chủ.
- Không nhắc Telegram, không ngưỡng. Không gửi gì cho AI. Công cụ MCP: để bước sau (dưới đây).

## Kết quả sau khi làm (đo lại 29/12/2026 trên BCTC đã lưu)
- Quý mới nhất: 17 trong 22 mã còn cho vay cuối 2025 đọc được phần ngắn hạn cuối kỳ (thêm NVL, VIC từ cột sau dự phòng, PNJ ghi "-"); HDG, NKG
  cũng đọc được dù VNDirect ghi 0 cuối 2025. MSN, REE, TLG, CMG không thấy dòng; PAN quý 3 chỉ có phần bên liên quan, bán niên đọc đủ.
- Đối chiếu bằng mắt với nguyên văn bắt được và đã sửa: tiêu đề "Cho vay bên thứ ba" không kèm số (NKG bán niên) bị lấy số của người vay đầu
  tiên. Nay bảng còn dòng cho vay chưa rõ số thì không nhận số nào, vì tổng vẫn có thể khớp trong khi phần cho vay bị thiếu.
- Lý do thêm: "báo cáo còn theo mẫu cũ" (năm tài chính bắt đầu trước 2026: CTD), và "bảng cân đối ghi -".
- BCTC quá 120 trang không có trong kho (VHM) nên không đọc được.

## Công cụ MCP (chủ sở hữu chọn 29/12/2026, `feat/mcp-cho-vay-thuyet-minh`)
- `can_doi_ke_toan` thêm `cho_vay_thuyet_minh` cho công ty phi tài chính: 4 kỳ mới nhất trong kho, ngắn hạn và dài hạn, đầu năm, cuối kỳ, thay đổi, từng dòng, trang, tên và địa chỉ báo cáo. Chỗ thiếu có `thieu` và lý do
  bằng chữ như trên trang mã, không phải số 0. Ngân hàng, công ty chứng khoán có dòng cho vay riêng nên không có trường này.
- Chỉ đọc báo cáo công khai đã lưu. Trả lời từng mã được hỏi, không liệt kê mã nào đang theo dõi.
