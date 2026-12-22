# Báo cáo lưu chuyển tiền tệ: ba nhóm dòng tiền, đối chiếu tiền, sống nhờ tài trợ (22/12/2026)

Kaizen từ bài "Báo cáo lưu chuyển tiền tệ và Thuyết minh BCTC" (Đọc BCTC, Phần I, Long Phan). Chủ sở hữu chọn cả ba bước.

## Vì sao
- Bài: lưu chuyển tiền tệ giải trình tiền đầu kỳ đến cuối kỳ (tiền đầu kỳ + dòng tiền ròng = tiền cuối kỳ); ba nhóm CFO, CFI, CFF trả lời
  kinh doanh có đủ tiền cho đầu tư không và có phải dựa vào vay, phát hành không.
- Đã có trước: Lãi nhưng dòng tiền kinh doanh âm, dồn tích, FCFF; Thuyết minh gián tiếp (tiền thuê theo kỳ hạn, nợ tiềm tàng), Sổ cam kết
  (thuê ngoại bảng như VJC); phải thu bên liên quan; Báo cáo bộ phận (doanh thu theo mảng như bán tàu bay VJC).
- Không làm: đối chiếu phải thu theo tiền thu từ khách hàng; VNDirect chỉ có lưu chuyển theo phương pháp gián tiếp (không có dòng tiền thu
  bán hàng).

## Nguồn (thử 22/12/2026)
VNDirect mô hình 3: 35000 lưu chuyển tiền thuần, 36000 tiền đầu kỳ, 36100 ảnh hưởng tỷ giá, 37000 tiền cuối kỳ (CFO 32000, CFI 33000,
CFF 34000 đã có). VJC 2018 khớp bài: doanh thu 53.577 tỷ; 4.429 − 178 − 4.015 = 236 (dòng 35000: 237); 6.862 + 237 + 67 = 7.166 (cuối kỳ
7.165). VJC 2019: −2.027, −3.101, +3.400.

## Bước 1: ba nhóm dòng tiền trong Bảng số tài chính
- Nhóm Dòng tiền: CFO, CFI, CFF, lưu chuyển thuần, tiền đầu kỳ, ảnh hưởng tỷ giá, tiền cuối kỳ, mẫu dấu CFO · CFI · CFF kèm ý nghĩa (8 mẫu,
  dòng bằng 0 tính là +). `LINES_VERSION` 23: chạy `statements-sync --data-dir data --all` sau khi triển khai.
- Đối chiếu mới: tiền đầu kỳ + lưu chuyển thuần + ảnh hưởng tỷ giá lệch tiền cuối kỳ quá 0,5% thì vào danh sách kiểm tra.
- Mẫu năm gần nhất trên 41 mã phi tài chính đang theo dõi: + − − 15, + − + 13, − − + 5, + + − 4, − + + 3, − + − 1.

## Bước 2: dấu hiệu Sống nhờ tài trợ bên ngoài
- Chất lượng báo cáo, bước Động cơ (`outside_funding`): cả 3 năm gần nhất CFO + CFI âm và CFF dương (ngưỡng chủ sở hữu chọn: 3/3 năm).
  Chi tiết ghi CFO, CFI, CFF từng năm; thiếu năm nào thì để trống và ghi cần số. Báo cáo cơ bản thêm `cfi`, `cff`: chạy
  `fundamentals-sync` cho các mã phi tài chính sau khi triển khai.
- Đếm 22/12/2026 trên kho báo cáo: 3 bật, 38 không, 1 thiếu năm.

## Bước 3: /dautu-ma trình bày cấu trúc dòng tiền
- Bảng 5 năm CFO, CFI, CFF, lưu chuyển thuần, tiền cuối kỳ kèm mẫu dấu; trả lời kinh doanh có đủ tiền cho đầu tư không và có dựa vào vay,
  phát hành không; dẫn sang dấu hiệu Sống nhờ tài trợ bên ngoài khi bật; tự đối chiếu tiền cuối kỳ. Plugin 0.82.0.

## Tiếp theo 1: mẫu dấu trong công cụ bao_cao_tai_chinh
- Kết quả có thêm `mau_dau_dong_tien` {kỳ: "+ − +: ý nghĩa"} cho các kỳ đủ CFO, CFI, CFF, cùng hàm với Bảng số tài chính; không kỳ nào đủ
  thì không có khóa. /dautu-ma dùng nguyên văn thay vì tự đọc dấu (plugin 0.83.0).

## Tiếp theo 2: /dautu-sosanh đặt dấu hiệu cạnh nhau
- Mỗi mã gọi thêm `chat_luong_bao_cao`, chỉ dùng dấu hiệu outside_funding; bảng chung thêm dòng mẫu dấu 3 năm (mau_dau_dong_tien) và dòng
  Sống nhờ tài trợ bên ngoài; mã bật thì Khác biệt chính nêu CFO, CFI, CFF từng năm. Ngân hàng, chứng khoán, bảo hiểm ghi không áp dụng.
  Plugin 0.84.0.
