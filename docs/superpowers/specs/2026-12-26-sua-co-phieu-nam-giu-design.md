# Thêm, Sửa, Xóa ở Cổ phiếu đang nắm giữ (26/12/2026, chủ sở hữu yêu cầu)

Số lượng và giá vốn vẫn chỉ tính từ Sổ giao dịch, không có số nhập đè. Các thao tác đều ghi vào sổ:

- **Thêm:** biểu mẫu giao dịch mở sẵn loại Mua, ngay tại bảng (tiền trong sổ giảm theo lệnh mua, vẫn kiểm tra trước khi mua và hỏi khi trùng dòng).
- **Mua thêm, Bán** ở từng dòng: cùng biểu mẫu, điền sẵn loại và mã; số lượng, giá, phí để trống hoặc 0 cho chủ sở hữu nhập theo chứng từ. Khi bán, ghi số cổ phiếu bán được (không gồm phần chờ về).
- **Sửa:** mã chỉ có một lệnh thì mở thẳng lệnh đó; có nhiều dòng thì liệt kê để chọn dòng Sửa hoặc Hủy. Cần lý do sửa như ở Sổ giao dịch.
- **Xóa** (`POST /internal/ledger/holdings/remove`): sau khi xác nhận, hủy mọi dòng đang hiệu lực của mã (mua, bán, quyền và cổ tức kèm theo) và bỏ mã khỏi số dư đầu kỳ, trong một lần ghi, được hết hoặc không gì cả. Các dòng bị hủy khôi phục được ở Sổ giao dịch, mọi thay đổi có lưu vết. Sổ không chịu được (tiền âm) thì từ chối. Lời xác nhận nhắc: đã bán thật thì ghi lệnh Bán, không xóa.

Mỗi lúc trang chỉ mở một biểu mẫu giao dịch.
