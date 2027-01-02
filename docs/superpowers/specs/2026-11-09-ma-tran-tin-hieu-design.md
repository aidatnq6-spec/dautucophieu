# Ma trận tín hiệu

Duyệt 09/11/2026 (chủ sở hữu). Trên trang Theo dõi, trong Bộ lọc tín hiệu, dùng lại đúng các tín hiệu đã lưu, không nguồn mới, không AI.

- Ba nhóm: Định giá (so với giá hợp lý); Cơ bản (chất lượng, chuỗi giá trị); Dòng tiền & xu hướng (khối ngoại 20 phiên, MACD tuần, MACD ngày, RSI ngày).
- Nhóm tích cực khi tín hiệu tốt nhiều hơn xấu, tiêu cực khi ngược lại. Ô thiếu số liệu không tính và ghi lý do. RSI chỉ hiển thị, không có chiều.
- Lọc: mọi mã, từ 2 nhóm tích cực, cả 3 nhóm; theo ngành. Xếp theo số nhóm tích cực, rồi ít nhóm tiêu cực.
- Không cộng thành điểm, không khuyến nghị. Không có cột giá mục tiêu công ty chứng khoán vì chưa có nguồn số này.

## Bổ sung 15/12/2026: nhóm Chiến lược & vốn

Chủ sở hữu yêu cầu thêm nhóm cột này vào Ma trận tín hiệu.

- Nhóm "Chiến lược & vốn" gồm ba cột: Ô BCG, Cấu trúc vốn, Vốn ngắn hạn tài trợ dài hạn.
- Ba cột chỉ để xem, không tính vào số nhóm tích cực hay tiêu cực. Vì vậy bộ lọc "Cả 3 nhóm" vẫn giữ nghĩa cũ.
- Ô tô đỏ khi:
  - Cấu trúc vốn là "Vay quá mức, có nguy cơ phá sản" hoặc "Vay quá mức mà vẫn chia cổ tức tiền";
  - hoặc Vốn ngắn hạn tài trợ dài hạn đang bật.

## Bổ sung 16/12/2026: cột ROIC so với WACC

- Nhóm Chiến lược & vốn có thêm cột "ROIC so với WACC".
- Cột chỉ để xem, không tính vào nhóm.
- Ô tô đỏ khi ROIC dưới WACC.

**Bổ sung 16/12/2026: P/E so với ngành, P/B so với ngành** (chủ sở hữu duyệt)
- Hai cột đặt trong nhóm **Định giá**, cạnh "So với giá hợp lý", và được tính vào trạng thái của nhóm.
- Màu:
  - **cao bất thường**: đỏ (−1);
  - **thấp bất thường** và **trong khoảng ngành**: trung tính, vì thấp bất thường có thể là bẫy giá trị (lợi nhuận đột biến, mô hình kinh doanh khác).
- Nhóm Định giá lấy bên có nhiều tín hiệu hơn, nên một mã "Rẻ" mà P/E cao bất thường sẽ thành trung tính ở nhóm này.
- Cách tính mức ở mục 4 của [2026-12-16-dinh-gia-cong-ty-design.md](2026-12-16-dinh-gia-cong-ty-design.md).

**Bổ sung 16/12/2026: Tăng trưởng ngầm định** (DCF ngược, chủ sở hữu duyệt)
- Cột đặt trong nhóm **Định giá**, sau P/B so với ngành, và được tính vào trạng thái của nhóm.
- Màu:
  - **trên tăng trưởng dài hạn**: đỏ (−1), vì giá đòi hỏi FCFF tăng nhanh hơn mức dài hạn mãi mãi;
  - **âm** và **từ 0 đến tăng trưởng dài hạn**: trung tính, vì DCF rất nhạy với WACC và FCFF 3 năm có thể đột biến.

**Bổ sung 02/01/2027 (chủ sở hữu yêu cầu): rút gọn trên điện thoại.** Màn hình từ 650px trở xuống, mỗi mã chiếm một dòng: tên mã và dấu của ba nhóm được tính (Giá, Cơ bản, Dòng tiền: + tích cực, − tiêu cực, 0 ngang nhau, · chưa có số liệu). Chạm vào dòng thì hiện ngành và đủ mọi tín hiệu; chạm vào tên mã vẫn mở trang mã. Cách tính, thứ tự và màn hình rộng không đổi.
