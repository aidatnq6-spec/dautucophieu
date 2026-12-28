# Nhịp chỉnh và Stochastic tháng của VN-Index (chủ sở hữu duyệt 28/12/2026)

Ba bước từ DHE Phân tích kỹ thuật cao cấp, Bài 03 (Biểu đồ Cường độ Xu hướng: nến Heiken Ashi, EMA6, MA10, MA30, RSI, Stochastic).

## Số đo làm căn cứ (28/12/2026, VN100 từ 2016, trừ VN-Index, điểm % so với ngày thường; "rõ" là kiểm định 5% trên các đợt tách nhau)

- Khung tuần xếp đủ lớp tăng (nến xanh > EMA6 > MA10 > MA30): 1.494 lần, +0,1 sau 20 phiên, −0,1 sau 60. Thêm RSI tháng trên 60: 826 lần, +0,6 và −0,2. Đều không rõ.
- Stochastic tháng (14, 3) từ 85: 1.452 lần, +0,4 và +0,5, không rõ. RSI tháng trên 60, 40 đến 60, dưới 40: không rõ.
- EMA6 cắt lên MA10 khi còn dưới MA30 ("sóng 1", ngày): 5.436 lần, −0,5 sau 20 phiên (rõ 5/5), −0,3 sau 60.
- Nhịp chỉnh ngày, tính từ nến xanh lại: chạm MA30 4.276 lần, −0,6 (rõ 4/5) và −0,9 (rõ 5/5); chỉ chạm EMA6, MA10 6.250 lần, +0,4 và +0,6, không rõ. So thẳng: −0,9 (rõ 5/5) và −1,5 (rõ 3/5). Khung tuần: không rõ.
  Trước / sau giữa 2021, chạm MA30: −0,8 rõ / −0,5 không rõ sau 20 phiên; −0,6 không rõ / −1,4 rõ sau 60.
- Ngày xếp đủ lớp giảm: kém ngày thường, nhưng không thêm gì so với quy tắc Tuần xác nhận giảm đã có.
- Khoảng 90 phép so, riêng may rủi cho 4 đến 5 kết quả rõ. VN100 là danh sách hôm nay.

Không làm: vẽ nến Heiken Ashi (giá mở, đóng là số tính ra); bộ lọc RSI, Stochastic tháng và tín hiệu "đánh sóng 3"; khung 4H (chỉ có khoảng một năm nến giờ); tự đếm sóng Elliott.

## Bước 1: dòng Nhịp chỉnh trên biểu đồ ngày

- Nhịp chỉnh bắt đầu ở nến Heiken Ashi đỏ đầu tiên ngay sau một nến xanh có EMA6 > MA10 > MA30, hết ở nến xanh kế tiếp. Độ sâu theo giá thấp nhất trong nhịp (kể cả râu): chạm MA30, chỉ chạm EMA6 hoặc MA10, hoặc chưa chạm.
- Nêu nhịp đang chạy hoặc mới xong trong 20 phiên, ba mức trung bình, và số đo. Đang xếp lớp tăng mà chưa chạm MA30 thì có nút đặt cảnh báo ở MA30 của phiên đó. Không vẽ thêm đường nào.
- Chỉ tính phiên đã xong. Chỉ số chưa đo nên không ghi số đo.

`domain/pullback.py`, `GET /internal/trend/pullback/{mã}`, `components/pullback-line.tsx`.
