# Beta và CAPM theo CGBA buổi 6 (19/12/2026)

Nguồn: bài CGBA buổi 6 phần 1 (CAPM, beta, chi phí vốn chủ). Chủ sở hữu chọn làm cả bốn bước, mỗi bước một nhánh.

## Số đo trước khi làm (danh sách theo dõi, 19/12/2026)

- BETA của VNDirect trùng beta lợi suất ngày 250 phiên so với VN-Index: chênh trung vị 0,008, lớn nhất 0,101 (59 mã).
  Khung 100 phiên chênh trung vị 0,105; khung 500 phiên 0,162.
- R² 250 phiên: trung vị 0,19 (tứ phân vị 0,12–0,28); 31/59 mã dưới 0,2.
- Khớp lệnh bình quân 20 phiên: 3 mã dưới 100.000 cp, 4 mã dưới 200.000 cp.
- β 250 phiên: 48 mã dưới 1, 11 mã trên 1.
- 13/59 mã có lợi suất 250 phiên nằm trên SML (Rf tạm 3%, VN-Index −0,2%).

Bài giảng ghi beta đo rủi ro không hệ thống; đúng ra beta đo mức nhạy với rủi ro hệ thống, phần riêng của công ty là 1 − R².

## Bước 1. Beta theo nhiều khung

`valuation/beta_profile.py`: β = Cov(Ri, Rm) / Var(Rm) trên lợi suất ngày của chuỗi đóng cửa đã lưu (`trend-sources/<MÃ>-1d`),
100, 250 và 500 phiên so với VN-Index, 250 phiên so với VN30; R² và 1 − R² mỗi khung. Chỉ ghép các phiên cả hai chuỗi cùng có,
không lấp phiên thiếu. Khung thiếu phiên ghi lý do ("Chưa đủ 250 phiên chung với VN-Index (có 180)"), không tính trên số
phiên ít hơn. Đi kèm `GET /internal/fairvalue/capm/{mã}` dưới khóa `beta_khung`; thẻ CAPM trên trang mã hiện một dòng.
Ke vẫn dùng BETA của VNDirect như trước.

## Bước 2. Điều kiện thanh khoản

Khớp lệnh bình quân 20 phiên dưới 100.000 cp/phiên thì thẻ CAPM ghi nhãn "beta kém tin cậy". Ke và WACC vẫn dùng beta của mã
(chủ sở hữu chọn chỉ ghi nhãn, không thay bằng beta ngành).

## Bước 3. Phòng thủ, tấn công và SML

β < 1 phòng thủ, β > 1 tấn công (không có vùng trung tính). Biểu đồ SML: trục ngang β, trục dọc lợi suất 12 tháng của các mã
theo dõi, đường từ (0, Rf) đến (1, Rm) với Rf là TPCP 10 năm; mã trên đường có alpha dương. Chỉ dữ liệu công khai.

`valuation/sml.py`, `GET /internal/fairvalue/sml`, khối "Đường thị trường chứng khoán (SML)" dưới bảng định giá trang Định giá. β là beta
250 phiên tự tính (bước 1), lợi suất 250 phiên trên giá đã điều chỉnh, Rm là VN-Index cùng 250 phiên. Mã có giá dừng trước phiên
cuối của VN-Index thì ghi lý do, không tính. Thẻ CAPM của từng mã ghi nhãn phòng thủ/tấn công theo beta 250 phiên. Lần chạy đầu
(19/12/2026): 12 mã trên đường, 44 dưới, 3 mã có giá dừng trước 18/12.

## Bước 4. Beta danh mục

Beta bình quân theo giá trị các mã đang nắm và tỷ trọng phòng thủ/tấn công. Chỉ hiện trong ứng dụng; không đưa vào MCP,
không gửi AI.

Tính trên trình duyệt (`portfolioBeta` trong `stress-view.tsx`) từ chính các dòng của Kiểm tra sức chịu đựng: beta VNDirect như kịch
bản, trọng số là giá trị hiện tại; mã thiếu giá hoặc beta được nêu tên, không lấp. Một dòng trên khối đó kèm ý nghĩa: VN-Index giảm
10% thì phần đã tính ước giảm beta × 10%.
