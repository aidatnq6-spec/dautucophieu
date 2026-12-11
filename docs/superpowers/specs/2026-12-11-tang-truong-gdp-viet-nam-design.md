# Tăng trưởng GDP Việt Nam

Ngày: 11/12/2026. Kaizen từ bài "Fed tăng lãi suất, dot plot 2027, GDP Việt Nam theo World Bank" (Đi theo dòng tiền, 11/12/2026).

## Mục đích

Bài viết nêu "GDP 2026 9,2%, cao nhất 30 năm" và "2027 8,6%" theo báo cáo World Bank tháng 12/2026. Ứng dụng chưa có GDP Việt Nam. Bảng mới đặt số thực tế từng năm cạnh các dự báo có nguồn, và nói một dự báo đứng thứ mấy so với số thực tế từ 1996.

## Nguồn

- Số thực tế: API World Bank, chỉ tiêu `NY.GDP.MKTP.KD.ZG` (GDP thực, % so với năm trước), `api.worldbank.org/v2/country/VNM/indicator/NY.GDP.MKTP.KD.ZG?format=json` (robots.txt: không có, trả 404). Lượt `us-calendar` đọc một lần mỗi ngày, giữ số như nguồn ghi kèm `lastupdated`.
- Dự báo: API không có dự báo của World Bank. Chủ sở hữu tự nhập: chỉ tiêu (GDP hoặc CPI bình quân), năm, giá trị, tên nguồn, link nguồn, ngày công bố. Không tự lấy từ báo chí hay AI.

## Hành vi

- Trang Vĩ mô, mục "Tăng trưởng GDP Việt Nam":
  - Năm thực tế mới nhất, thứ hạng trong các năm từ 1996 (ví dụ "cao thứ 3 trong 30 năm 1996–2025"), năm cao nhất.
  - 10 năm gần nhất.
  - Các dự báo đã nhập (mới nhất trước), mỗi dự báo GDP có so sánh: "nếu đạt, cao nhất kể từ năm …" hoặc "đứng thứ … trong các năm từ 1996". Chỉ so với số thực tế, ghi rõ là dự báo.
  - Dự báo CPI hiện cạnh lạm phát thực tế mới nhất (`vn_cpi_yoy`) nếu có.
  - Xóa được một dự báo đã nhập.
- Nguồn lỗi thì giữ số đã lưu và ghi lỗi; không nội suy năm thiếu.
