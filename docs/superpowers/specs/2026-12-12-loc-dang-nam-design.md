# Theo dõi: lọc theo mã đang nắm ở từng mục (chủ sở hữu duyệt 12/12/2026)

Chủ sở hữu muốn mỗi mục của trang Theo dõi lọc được theo mã đang nắm.

## Thiết kế đã duyệt
- Một hàng nút giống nhau **Tất cả · Đang nắm · Chưa nắm** ở từng mục còn thiếu, kết hợp "và" với bộ lọc sẵn có của mục.
  - **Dòng tiền & kỹ thuật:** thêm hàng nút trên các nút tín hiệu (ví dụ Đang nắm và KL đột biến).
  - **Các mã đang theo dõi:** "Đang nắm" tách khỏi hàng Tất cả / VN30 / VN100 sang hàng riêng, để lọc được VN30 và đang nắm.
  - **Định giá so với chính nó và tăng trưởng lợi nhuận:** lọc cả biểu đồ lẫn bảng; số mã trong từng vùng và dòng "mã ẩn tên" theo
    các mã đang hiện. Cỡ bóng và trục vẫn tính trên mọi mã, để hình không đổi thang khi lọc.
  - **Bộ lọc tín hiệu:** giữ nguyên (đã có Đang nắm: Có / Không).
  - **Ma trận tín hiệu** (bổ sung 12/12/2026, chủ sở hữu báo còn thiếu): cùng hàng nút, cạnh bộ lọc số nhóm tích cực và ngành;
    số "n/m mã" theo các mã đang hiện.
- Mặc định Tất cả, không nhớ khi tải lại trang; không có công tắc chung cho cả trang.
- Lọc ra không còn mã nào thì ghi "Không có mã nào khớp bộ lọc." thay vì bảng trống.
- Chỉ đổi giao diện: dữ liệu "đang nắm" đã có trong các API của trang, không đổi backend.
