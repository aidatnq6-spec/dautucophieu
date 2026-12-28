# Chờ hồi rồi bán và các quy tắc của Bài 06 (chủ sở hữu duyệt 28/12/2026)

Kaizen từ DHE Phân tích kỹ thuật cao cấp, Bài 06 (chỉ báo và mẫu hình đảo chiều cổ điển). Không làm: vẽ mục tiêu biên độ H (vai đầu vai 41% tới đích trước điểm dừng, thường 32%; vai đầu vai ngược 56%, thường 48%; hai đáy 67%,
thường 62%; chỉ vai đầu vai ngược hơn rõ và từ 7/2021 không còn rõ), chỉ báo Stochastic trên biểu đồ, đếm sóng Elliott, khung H4 và H6. Mỗi bước một nhánh.

## Bước 1: Chờ hồi rồi bán, trong bảng Phá đỉnh, thủng đáy
- Nhóm Đóng cửa dưới đáy cũ có thêm một ý trong kết luận ngắn và hai đoạn trong Số đo và cách tính; dòng đáy đôi ghi số riêng của đáy đôi. Số cố định, không khuyên bán hay giữ.
- Đo trên VN100 hiện nay từ 2016. Bán ngay: giá đóng cửa phiên thủng. Chờ: bán ở mức hồi x% khi giá cao nhất của một trong 20 phiên sau chạm tới, không thì bán ở giá đóng cửa phiên thứ 20. Chênh là chờ trừ bán ngay, trừ thay đổi của
  VN-Index đến phiên bán; khoảng 95% khi lấy mẫu lại theo đợt 60 phiên. Chưa trừ phí, thuế.

| | Số lần | Hồi | Hồi đủ | Chênh, trung bình | Khoảng | Không hồi đủ, trung vị |
|---|---|---|---|---|---|---|
| Thủng đáy cũ | 1.490 | 3% | 77% | −0,5% | −1,2 đến +0,2 | −8,7% |
| | | 5% | 64% | −0,7% | −1,5 đến +0,2 | −7,2% |
| | | 7% | 52% | −1,0% | −1,9 đến −0,0 | −5,7% |
| Thủng đáy đôi | 128 | 3% | 76% | −1,5% | −3,1 đến +0,2 | −8,9% |
| | | 5% | 59% | −2,1% | −3,6 đến −0,4 | −5,2% |
| | | 7% | 41% | −3,0% | −4,7 đến −1,3 | −4,0% |
| Phiên bất kỳ | 9.159 | 5% | 58% | +0,1% | −0,2 đến +0,3 | −4,4% |

- Đáy đôi, hồi 5%: trước 7/2021 −1,4% (45 lần, −3,6 đến +0,5, không rõ), từ 7/2021 −2,5% (83 lần, −4,3 đến −0,3, rõ).
- RSI ngày lúc thủng đáy cũ: từ 30 trở xuống (715 lần) −0,5 đến +0,3 điểm % sau 20 phiên, +0,2 đến +1,3 sau 60, không rõ; 31 đến 39 (676 lần) −0,9 đến −1,7 (rõ 2/5 cách cắt đợt) và −2,0 đến −2,3 (không rõ). So thẳng chưa khác biệt rõ
  sau 20 phiên. Vậy RSI quá bán không báo giá bật lên hơn ngày thường.

`components/old-levels.tsx`.

## Bước 2: mười hai quy tắc "Cao cấp, Bài 06" trong Kiểm chứng quy tắc kỹ thuật

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Kết luận |
|---|---|---|---|---|---|
| Vai đầu vai có phân kỳ RSI và MACD, thủng cổ | kém | 34 | −4,2 rõ | −5,0 | Có |
| Vai đầu vai, thủng cổ lúc RSI ngày trên 30 | kém | 106 | −0,9 | −3,2 | Không thấy |
| Vai đầu vai, thủng cổ lúc RSI ngày từ 30 trở xuống: bẫy | hơn | 47 | −2,9 rõ | −2,3 | Ngược lại |
| Dưới đáy cũ lúc RSI ngày từ 30 trở xuống: bẫy | hơn | 715 | +0,3 | +0,6 | Không thấy |
| Hai đáy có phân kỳ, vượt đỉnh giữa | hơn | 84 | +1,1 | −0,3 | Không thấy |
| Hai đáy, vai đầu vai ngược xác nhận lúc RSI tuần từ 60 | kém | 99 | +3,6 rõ | +3,6 | Ngược lại |
| Phân kỳ dương RSI tuần, vượt đỉnh giữa | hơn | 61 | +1,4 | +4,7 | Không thấy |
| Nến đảo chiều tuần ở đỉnh | kém | 566 | +0,2 | +0,4 | Không thấy |
| Nến đảo chiều tuần ở đáy | hơn | 293 | +0,3 | +3,3 | Không thấy |
| Nến đảo chiều ngày ở đỉnh | kém | 1.726 | −0,9 | +0,3 | Không thấy |
| Stochastic tuần từ 20 trở xuống | hơn | 1.388 | −0,7 | −1,1 | Không thấy |
| Cao nhất 60 phiên mà MACD tuần dưới Signal | kém | 605 | +0,9 | −0,8 | Không thấy |

- Chênh lệch là điểm % so với ngày thường, đã trừ VN-Index. Không quy tắc cũ nào đổi kết luận. Stochastic tuần là trạng thái, đọc cứ 20 phiên một lần như mọi trạng thái; mười một quy tắc còn lại là sự kiện.
- Ba quy tắc nến và Stochastic cần giá cao, thấp (nến cần cả giá mở); thiếu thì không nêu. Không quy tắc nào tính vào mức 5 quy tắc xấu riêng.

`domain/lesson_reversal.py`, `domain/lesson_patterns.py` (`heads`).
