# Độ trễ khi xác nhận đỉnh, đáy VN-Index (27/12/2026)

Từ DHE Bài 09 (đáy 3/2020: MACD tháng báo chậm 8 đến 9 tháng). Chủ sở hữu duyệt ngày 27/12/2026 ("làm cả bốn bước theo thứ tự trên").

## Cách tính (`domain/index_delay.py`, `/internal/history-stats/delay`, trang Lịch sử)
- Đỉnh, đáy lớn: VN-Index đảo chiều từ 25% kể từ 2009, như Chu kỳ VN-Index bằng ngày thật.
- Năm cách: giá so với MA10 tuần; tuần xác nhận (giá, MA6, MA10); MACD tuần, MACD tháng so với Signal; MA50 so với MA200. Tuần, tháng đang chạy không tính.
- Với mỗi đỉnh, đáy: phiên đầu tiên cách đó chuyển sang đúng phía, chậm mấy tháng, chỉ số đã đi bao nhiêu, và còn bao nhiêu tới mốc sau. Đã ở phía đó từ trước, chưa kịp báo thì đã đảo chiều, hoặc chưa báo thì ghi đúng như vậy, không có ngày.
- Số lần đổi bên từ 2009 của từng cách đặt cạnh độ trễ: báo sớm thì đổi ý nhiều.

## Số lúc làm (đến 25/12/2026; 5 đáy, 4 đỉnh)
| Cách | Sau đáy | Sau đỉnh | Đổi bên |
|---|---|---|---|
| Giá qua MA10 tuần | 0,7 tháng, +20% | 0,5 tháng, −6% | 132 |
| Tuần xác nhận | 1,5 tháng, +20% | 1,1 tháng, −11% | 70 |
| MACD tuần | 1,4 tháng, +20% | 0,5 tháng, −9% | 68 |
| MA50 qua MA200 | 4,7 tháng, +37% | 3,7 tháng, −23% | 28 |
| MACD tháng | 6,7 tháng, +42% | 4,8 tháng, −18% | 14 |

Riêng đáy 24/03/2020, MACD tháng báo sau 8,2 tháng khi VN-Index đã tăng 52%, đúng như bài nói.
