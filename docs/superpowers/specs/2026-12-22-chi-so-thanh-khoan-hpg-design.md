# Chỉ số thanh khoản HPG (22/12/2026)

Bài: phần 2, IV.2 "Chỉ số thanh khoản HPG". Chủ sở hữu chọn cả ba bước, nhãn ở mốc "từ 2 chỉ số, 3 năm".

## Đối chiếu HPG 2021 với VNDirect
- Khớp: tài sản ngắn hạn 94.155, hàng tồn kho 42.134, tiền 22.471, nợ ngắn hạn 73.459, vay ngắn hạn 43.748 tỷ; hiện hành 1,28; nhanh 0,71.
- Bài ghi đầu tư tài chính ngắn hạn 10.836 tỷ, VNDirect 18.236 tỷ; tức thời 0,55 của bài chỉ ra khi dùng 18.236 (10.836 cho 0,45).
- Chuỗi tức thời HPG: 2020 0,42; 2021 0,55; 2022 0,55; 2023 0,48; 2024 0,34; 2025 0,30.
- Đếm 42 mã: giảm 3 năm liền hiện hành 6, nhanh 5, tức thời 4; từ hai chỉ số 5; cả ba 2. Đầu tư ngắn hạn từ 50% vay ngắn hạn
  ở 28/42 mã: quá phổ biến, không làm nhãn.

## Bước 1. Thanh toán tức thời
- APP_IMMEDIATE_RATIO "Thanh toán tức thời ((tiền + đầu tư tài chính ngắn hạn) ÷ nợ ngắn hạn, ứng dụng tính)" từng quý từ kho báo cáo,
  sau Thanh toán bằng tiền trong nhóm Khả năng thanh toán; không có mốc; thiếu dòng đầu tư ngắn hạn thì để trống (không lấy tiền một mình).
- chi_so_ung_dung của chi_so_tai_chinh có thêm chỉ số này.

## Bước 2. Khả năng thanh toán theo năm
- Bảng số tài chính có nhóm "Khả năng thanh toán" ngay trước Vốn lưu động ròng, ở cả chế độ năm và quý (số dư cuối kỳ, không "(4 quý)"):
  thanh toán hiện hành, nhanh, bằng tiền, tức thời, hai số lẻ; nợ ngắn hạn không dương hoặc thiếu dòng thì để trống.
- `bao_cao_tai_chinh` (ky nam) thêm thanh_khoan từng năm: hien_hanh, nhanh, bang_tien, tuc_thoi.

## Bước 3. Khả năng thanh toán giảm 3 năm liền
- Nhãn liquidity_falling của Chất lượng báo cáo, bước 1 (Động cơ): từ hai trong ba hệ số hiện hành, nhanh, tức thời (tiền + đầu tư
  ngắn hạn) giảm cả 3 năm gần nhất (số cuối năm, 4 năm số liệu). Hệ số thiếu dòng thì không tính là giảm; thiếu tài sản ngắn hạn hay nợ
  ngắn hạn năm nào thì không đánh giá. Chi tiết nêu chuỗi 4 năm của từng hệ số và các hệ số giảm cả 3 năm.
