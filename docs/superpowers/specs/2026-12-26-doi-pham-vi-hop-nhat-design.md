# Đổi phạm vi hợp nhất

Ngày: 26/12/2026. Chủ sở hữu yêu cầu sau khi xem vì sao doanh thu FPT giảm mà lợi nhuận tăng.

## Mục tiêu

Từ 01/01/2026, FPT không còn hợp nhất toàn bộ FPT Telecom mà tính theo phương pháp vốn chủ sở hữu. Doanh thu quý 3/2026 vì vậy thấp hơn số đã công bố của cùng kỳ, dù tăng khi tính trên cùng phạm vi. Nhãn này báo khi số so với cùng kỳ không còn cùng phạm vi, và trích nguyên văn câu của công ty.

## Nguồn

Báo cáo tài chính đã lưu trong `data/filings/` (văn bản công bố, lượt 20:00). Không gọi thêm nguồn nào, không dùng AI. Báo cáo riêng của công ty mẹ không được đọc.

## Câu được nhận (`market/scope_changes.py`)

- **Đổi cách hợp nhất một công ty:** "thay đổi phương pháp hợp nhất", "thay đổi phạm vi hợp nhất".
- **Công ty con rời tập đoàn:** "không còn là công ty con"; hoặc "trở thành công ty liên kết của …" khi ngay trước đó có chữ tỷ lệ sở hữu giảm.
- **Thêm công ty con:** "trở thành công ty con của …".

Bỏ qua:
- câu chính sách kế toán mà báo cáo nào cũng có ("ngày mất quyền kiểm soát", "ngày bên được đầu tư trở thành công ty liên kết");
- "công ty con trực tiếp": công ty được chuyển trong nội bộ tập đoàn nên vẫn được hợp nhất;
- câu không ghi ngày.

## Ngày thay đổi

Nhãn chỉ tính khi ngày thay đổi sau ngày đầu của quý cùng kỳ năm trước, xét theo báo cáo mới nhất. Ví dụ với báo cáo quý 3/2026, mốc là 01/07/2025:
- TPB có thêm Chứng khoán Tiên Phong từ 31/12/2025: tính.
- VPB có thêm GPBank từ 17/01/2025: không tính, vì quý 3/2025 đã gồm GPBank.

Nhờ vậy nhãn tự tắt khi hai kỳ đã cùng phạm vi. Ngày rơi vào sau ngày công bố là do đọc sai bản quét (năm 2026 thành 2028): câu vẫn được trích, còn ngày thì ghi là không chắc.

## Dấu hiệu

Nhãn `consolidation_scope`, tên "Đổi phạm vi hợp nhất", bước 1 của Chất lượng báo cáo, mọi ngành. Có trên trang Định giá, trang mã và công cụ `chat_luong_bao_cao`.

- **Bật:** có ít nhất một câu. Mỗi loại trích câu đầu tiên trong báo cáo mới nhất có loại đó, kèm ngày, tên báo cáo, trang và các trang khác cũng nhắc. Nếu báo cáo có bảng số cùng kỳ "theo cùng một phương pháp kế toán" thì chỉ ra trang đó.
- **Không bật:** đã đọc báo cáo mà không thấy câu nào.
- **Không đánh giá được:** chưa lưu báo cáo hợp nhất nào.

## Giới hạn

- Công ty viết theo cách khác thì không thấy, nên không bật chưa chắc là không có.
- Ứng dụng không ước lượng quy mô của công ty thêm bớt. Công ty con nhỏ cũng làm nhãn bật.
- Khi làm, nhãn bật ở 11 trong 59 mã có văn bản đã lưu: đổi cách hợp nhất 1 mã, công ty con rời đi 4 mã, thêm công ty con 6 mã.
