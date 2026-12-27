# Đỉnh, đáy tự động trên biểu đồ (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 2/3 từ DHE Phân tích kỹ thuật trung cấp, Bài 02: xu hướng theo Dow là chuỗi đỉnh và đáy. Trước đó phải tự nhìn và tự vẽ. Mốc này để đặt điều kiện cho luận điểm và cảnh
báo giá, **không phải tín hiệu mua bán**; kết quả đã đo ghi ngay bên cạnh.

## Hành vi (Bảng giá và biểu đồ, khung Ngày, chỉ số và mã đang theo dõi)
- Mũi tên ở mỗi đỉnh, đáy; đường nét đứt ở đỉnh và đáy gần nhất, tới nến đã xong cuối cùng. Nút Hiện hoặc Ẩn, trình duyệt nhớ, mặc định Hiện. Không có cho biến vĩ mô.
- Đỉnh, đáy: giá đóng cửa đảo chiều từ 10% (`domain/swings.py`), chỉ biết sau khi đã đảo chiều. Nến đang chạy trước 15:00 không tính.
- Trạng thái: tăng (đỉnh sau và đáy sau đều cao hơn), giảm (đều thấp hơn), lẫn lộn; dưới hai đỉnh và hai đáy thì chưa gọi tên. Vượt đỉnh cũ hoặc thủng đáy cũ được tính ngay.
- Mức giá gần nhất ở mỗi phía mà phiên tới đóng cửa qua đó thì trạng thái đổi, và đổi thành gì; tìm bằng cách thử lại đúng quy tắc tại từng mức có thể gây thay đổi. Một nút đặt Cảnh báo
  giá ở mức đó. Cảnh báo chạy theo giá trong phiên, trạng thái theo giá đóng cửa: giao diện nói rõ.
- Dòng "Đã đo" lấy từ Kiểm chứng quy tắc kỹ thuật (tháng gần nhất) cho đúng trạng thái đang có; trạng thái lẫn lộn không có dòng này.

`domain/swings.py` (`next_changes`), `/internal/trend/swings/{symbol}`, `swing-marks.tsx`.

## Làm điều kiện của Luận điểm đầu tư (chủ sở hữu yêu cầu 27/12/2026)
- Hai loại, không có tham số: "Xu hướng đỉnh, đáy không còn tăng" (từ tăng sang lẫn lộn hoặc giảm) và "chuyển sang giảm". Cùng quy tắc đảo chiều 10% với biểu đồ.
- Chỉ tính lần đổi có phiên từ ngày đặt trở đi: mã đang giảm sẵn lúc đặt thì chờ lần đổi kế tiếp, dòng điều kiện nói rõ. Khi đang đạt thì ghi luôn mức đóng cửa sẽ làm đổi xu hướng.
- Đọc kho giá dài hạn, không đọc kho Xu hướng: kho Xu hướng giữ giá cũ chưa điều chỉnh sau cổ tức, chia tách. Kho cập nhật lúc 20:00 nên điều kiện được kiểm ở lượt đó.
- Tin Telegram kèm lịch sử của chính mã như các điều kiện khác (dưới 5 lần thì không nêu trung vị). Giao diện nói đây là lời nhắc xem lại, chưa thấy báo trước được giá.

`domain/thesis.py` (`_dow`, `_trend_changes`), `services/theses.py` (`adjusted`).
