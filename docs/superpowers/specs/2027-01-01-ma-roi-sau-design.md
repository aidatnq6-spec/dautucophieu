# Mã đã rơi sâu thì sau đó ra sao (01/01/2027, chủ sở hữu duyệt 01/01/2027)

Bước 2/2 của kaizen từ bài "Call margin tổ chức và cú bán tháo lịch sử". Bài khuyên chuẩn bị tiền để săn mã giảm 50–70% chờ bật 50–100%. Khối này cho thấy các mã như vậy đã ra sao. Chỉ mô tả.

## Định nghĩa
- **Ba nhóm theo mức rơi** (như "Mức rơi của cả sàn"): dưới 30%, từ 30% đến dưới 50%, từ 50%.
- **Cách mua 1, một lần:** giá đóng cửa phiên đầu tiên VN-Index thấp hơn đỉnh 250 phiên từ 15% trong mỗi đợt; đợt sau chỉ bắt đầu khi VN-Index đã về cách đỉnh dưới 5%.
- **Cách mua 2, mua rải:** mỗi 20 phiên khi VN-Index còn thấp hơn đỉnh từ 15%.
- Kết quả: sau 250 phiên, và mức thấp nhất trong 250 phiên đó. Chỉ dùng giá đến phiên mua để xếp nhóm.

## Đã đo (HOSE, giá đã điều chỉnh, 2014 đến 2026)
| | Mức rơi lúc mua | Lượt | Trung vị | Tăng từ 50% | Có lúc mất thêm từ 30% |
|---|---|---|---|---|---|
| Một lần, 9 đợt | dưới 30% | 1.929 | +15% | 22% | 13% |
| | 30–50% | 738 | +9% | 21% | 28% |
| | từ 50% | 165 | −9% | 19% | 55% |
| Mua rải | dưới 30% | 7.836 | +10% | 19% | 16% |
| | 30–50% | 3.718 | +8% | 19% | 25% |
| | từ 50% | 2.174 | +17% | 26% | 32% |

- Mua một lần: nhóm từ 50% có trung vị thấp hơn nhóm dưới 30% ở 7/9 đợt; hai đợt ngược lại là 2020 và 2025. 58 trong 165 lượt đến từ riêng đợt 2022.
- Mua rải: nhóm từ 50% có trung vị cao nhất. Các lượt gối lên nhau, phần lớn trong vài đợt dài.
- Điều giữ nguyên ở cả hai cách: **rơi càng sâu thì càng hay mất thêm từ 30%.** Lời hơn hay không tùy cách mua, nên chưa kết luận được.

## Hành vi
1. **Thống kê lịch sử, tab "Mua lúc này", sau "VN-Index ở đáy 1 năm":** khối "Mã đã rơi sâu thì sau đó ra sao". Câu kết luận ở trên; bảng hai cách mua, tính lại từ kho; bảng từng đợt thu gọn.
2. **Trang mã, một dòng:** mã đang thấp hơn đỉnh 1 năm bao nhiêu, thuộc nhóm nào, và tỷ lệ lượt của nhóm đó có lúc mất thêm từ 30% (cách mua một lần). Chỉ nêu tỷ lệ khi VN-Index cũng đang thấp hơn đỉnh từ 15%; ngoài vùng đó chỉ nêu mức rơi, vì chưa đo.
3. Nếu số tính lại không còn cho thấy nhóm sâu hơn hay mất thêm nhiều hơn ở cả hai cách mua, câu kết luận đổi thành "chưa thấy khác biệt".
4. Chú thích: thiếu mã đã hủy niêm yết nên nhóm từ 50% thực tế có thể còn xấu hơn; chưa trừ phí, thuế.

`domain/deep_stocks.py` (thuần), `/internal/history-stats/deep-stocks`, `deep-stocks.tsx`. Chỉ dùng kho có sẵn.

## Các cách đã cân nhắc
- **A. Hiện cả hai cách mua (đề xuất).** Hai cách cho kết luận trái nhau về lời; chỉ hiện một cách là chọn số.
- B. Chỉ mua một lần: gọn hơn nhưng che mất kết quả ngược.
- C. Lọc theo chất lượng doanh nghiệp (ROE, nợ): hợp ý bài hơn (bài nói mã tốt cũng bị bán). Kho có lợi nhuận và vốn chủ theo quý của cả sàn, chưa có nợ vay, nên đã đo sau khi làm xong, xem dưới.

## ROE và nợ vay (đo một lần 01/01/2027, chủ sở hữu chọn)
Mã đã giảm từ 30%, cùng các lượt mua ở trên. ROE: lợi nhuận bốn quý của công ty mẹ trên vốn chủ, quý coi là đã biết sau 45 ngày. Nợ vay: ngắn và dài hạn trên vốn chủ, doanh nghiệp phi tài chính, tải từ VNDirect cho lần đo.

| | Một lần: lượt | Có lúc mất thêm từ 30% | Trung vị | Mua rải: lượt | Có lúc mất thêm từ 30% | Trung vị |
|---|---|---|---|---|---|---|
| ROE từ 15% | 205 | 38% | +10% | 1.611 | 29% | +15% |
| còn lại | 688 | 31% | +6% | 4.182 | 28% | +9% |
| Nợ vay dưới 0,5 lần vốn chủ | 428 | 35% | +6% | 2.700 | 28% | +10% |
| còn lại | 377 | 31% | +6% | 2.459 | 28% | +8% |
| Cả hai điều kiện | 108 | 31% | +16% | 729 | 21% | +17% |
| còn lại | 697 | 33% | +5% | 4.430 | 29% | +8% |

Xét từng đợt mua một lần, ít mất thêm hơn: ROE cao 4/9, ít nợ 2/9, cả hai 4/9. Cả hai điều kiện trông khá hơn khi mua rải, nhưng chỉ ở 22/40 lần mua, nên chưa kết luận được. Khối chỉ thêm một câu kèm ngày đo; không có bộ lọc và không lưu nợ vay cả sàn.

## Không làm
Không danh sách mã nên mua, không nhắc mua, không Telegram, không cộng vào "5 quy tắc xấu riêng".

## Tôi tự quyết, chủ sở hữu có thể đổi
Ba nhóm 30% và 50%; ngưỡng 15% của VN-Index; giữ 250 phiên.
