# Phải thu theo tiến độ hợp đồng xây dựng — thiết kế

Ngày: 13/12/2026. Đề xuất 1 của kaizen từ bài "Behind the Numbers" buổi 2 (Long Phan, kế toán điều tra), mục 3: HBC ghi doanh thu theo
tiến độ kế hoạch nhà thầu tự ước tính (khoản "Phải thu theo tiến độ kế hoạch hợp đồng xây dựng" lớn, vay ngắn hạn lớn, ít tiền), CTD ghi
theo nghiệm thu A-B (khoản này bằng 0, không vay). Chủ sở hữu chọn làm ngày 13/12/2026: hai dòng mới, cột trong khối Phải thu, và nhãn.

## Đã dò (13/12/2026)

- VNDirect `v4/financial_models` (mẫu chung, NON_FINANCE): 11340 "Phải thu theo tiến độ kế hoạch hợp đồng xây dựng", 13180 "Phải trả theo
  tiến độ kế hoạch hợp đồng xây dựng". Ứng dụng chưa đọc hai dòng này.
- **Đối chiếu bài:** HBC phải thu theo tiến độ 4.082 tỷ cuối 2020, 4.735 tỷ cuối 2021 (bài: 4.770 tỷ "thời kỳ 2020"; gần số 2021); vay
  ngắn hạn 4.972 và 4.699 tỷ (bài: 4.400 tỷ). CTD 2019–2020: 0 và không vay. HBC 2019–2025: 23–51% doanh thu.
- **Hiếm trên HOSE:** năm 2025 chỉ 6/412 mã có dòng này lớn hơn 0 (năm 2024: 5), không mã nào đạt 10% doanh thu. HBC nay không còn trên
  HOSE. Nhãn để dành cho khi theo dõi một nhà thầu.

## Thiết kế

- **Dòng:** `progress_receivable` (1, 11340) và `progress_payable` (1, 13180) trong `market/statements.py`; `LINES_VERSION` 17, nên mỗi mã
  lấy lại cả lịch sử một lần ở lượt đồng bộ báo cáo tới.
- **Khối Phải thu:** cột "Theo tiến độ HĐXD" (cuối quý), chỉ hiện khi một trong các quý đang hiện có khoản này khác 0.
- **Nhãn `progress_receivable` "Phải thu theo tiến độ hợp đồng xây dựng lớn"** trong Chất lượng báo cáo, công ty phi tài chính, từ số năm
  đã lưu (`data/statements/`): năm gần nhất có doanh thu dương. **Báo khi phải thu theo tiến độ cuối năm từ 20% doanh thu năm** (chủ sở hữu
  chọn). Chi tiết: số dư, tỷ lệ năm đó và năm trước, phải trả theo tiến độ, dòng tiền kinh doanh, vay ngắn hạn. Không có khoản này: không
  báo. Mã chưa đồng bộ dòng mới: chưa đánh giá, nói rõ. Có trên bảng Định giá và công cụ MCP `chat_luong_bao_cao`.

## Chạy thử (13/12/2026, trong bộ nhớ, không ghi `data/`)

HBC năm 2025: báo, 2.368 tỷ = 51,3% doanh thu 4.620 tỷ (năm 2024 35,2%), dòng tiền kinh doanh 1.101 tỷ, vay ngắn hạn 3.940 tỷ. CTD năm 2025:
không báo (1,2 tỷ, 0,0% doanh thu).

## Không làm

- Không đoán phương pháp ghi nhận doanh thu của nhà thầu; chỉ đọc số dư khoản này.
