# Bảng tóm tắt vĩ mô, 20/12/2026

Chủ sở hữu duyệt ngày 20/12/2026. Trang Vĩ mô có nhiều khối từ ba buổi MAI, mỗi khối một nhãn. Bảng ở đầu trang gom các nhãn đó để mở trang là thấy ngay bối cảnh.

## Các dòng

| Dòng | Nhãn lấy từ | Coi là cũ khi |
|---|---|---|
| Tiền tệ | `transmission` | quá 3 phiên (liên ngân hàng 1 tháng) |
| Tài khóa | `fiscal_view`, tháng có nhãn gần nhất | quá 75 ngày |
| Đường lãi suất | `rate_spread` (`dao_nguoc_tu`) | quá 3 phiên |
| Hành lang lãi suất | `corridor` | quá 5 phiên |
| Tín dụng so với M2 | `credit_and_cash` (`canh_bao`) | quá 100 ngày |
| Áp lực tỷ giá (thêm 20/12/2026, MAI buổi 4) | `fx_pressure` | quá 3 phiên (liên ngân hàng 1 tuần) |
| Cú sốc cung – cầu | `shocks` (`hien_tai`, theo quý) | quá 130 ngày từ cuối quý |
| Lạm phát bình quân so với chỉ tiêu | `inflation_vs_target`, năm mới nhất | quá 40 ngày |

Mỗi dòng có nhãn, số chính, kỳ của số và liên kết xuống khối chi tiết.

## Quy tắc

- Dùng lại nhãn và ngưỡng chủ sở hữu đã chọn; không tính lại, không đặt ngưỡng mới. Hạn cũ là hạn đang có của từng nguồn.
- Dòng thiếu số vẫn hiện, kèm lý do. Số cũ vẫn hiện, gắn "số cũ".
- Màu cảnh báo chỉ cho dòng mà khối chi tiết đã cảnh báo: đảo ngược, căng thẳng, tín dụng vượt ngưỡng, lạm phát vượt chỉ tiêu. Các nhãn khác không xếp tốt hay xấu.
- Không chấm điểm tổng, không kết luận mua hay bán.
- Chỉ trên trang web. Không vào bản tin Telegram, không vào MCP (dòng lạm phát dùng chỉ tiêu chủ sở hữu nhập).

## Cách làm

Đã cân nhắc ghép nhãn ngay trên trang (nhanh hơn, nhưng nơi khác không dùng lại được). Chủ sở hữu duyệt cách ghép ở backend: module thuần `domain/macro_summary.py`, `services/macro_summary.py` đọc kho và xét hạn cũ, `GET /internal/macro/summary`, khối `MacroSummary`.
