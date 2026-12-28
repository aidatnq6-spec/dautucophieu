# Nhịp giảm từ đỉnh, đáy đôi và các mô hình của Bài 05 (chủ sở hữu duyệt 28/12/2026)

Kaizen từ DHE Phân tích kỹ thuật cao cấp, Bài 05 (mô hình tiếp diễn và đảo chiều). Không làm: đếm sóng Elliott, WXY, luật luân phiên (không có định nghĩa duy nhất), khung 4H và 1H (chỉ có khoảng một năm nến giờ), cảnh báo bán theo
hai đỉnh, phân kỳ ba lần hay xác nhận sớm (số đo không ủng hộ). Mỗi bước một nhánh.

## Bước 1: Nhịp giảm từ đỉnh
- Đỉnh là của `domain/swings.py` (đảo chiều từ 10%), biết từ phiên đầu tiên giá đóng cửa thấp hơn đỉnh từ 10%. Nêu đỉnh gần nhất khi chưa có giá đóng cửa vượt lại và chưa quá 250 phiên kể từ lúc biết.
- RSI tháng quanh đỉnh: RSI(14) cao hơn trong hai tháng đã xong gần nhất trước đỉnh, làm tròn số nguyên; nhóm dưới 60, 60 đến 70, 70 đến 80, từ 80. Chưa đủ 15 tháng giá thì không nêu gì.
- Hiện ở biểu đồ ngày của cổ phiếu (Xu hướng, Tra một mã; không cho chỉ số) và ở Kiểm tra trước khi mua, trên Điểm dừng lỗ; không phải cảnh báo nên không đổi màu ô. Giá từ kho giá dài hạn.
- Đã đo (VN100 hiện nay từ 2016, bằng chính `tops`, giảm thêm so với giá đóng cửa của phiên biết đỉnh, trong 250 phiên sau):

| RSI tháng | Đỉnh | Giảm thêm, trung vị | Từ 20% | Từ 30% | Có lúc vượt lại đỉnh | Từ 20%, trước và từ 7/2021 |
|---|---|---|---|---|---|---|
| Dưới 60 | 1.069 | −16% | 42% | 24% | 80% | 41%, 42% |
| 60 đến 70 | 501 | −21% | 52% | 34% | 68% | 36%, 59% |
| 70 đến 80 | 333 | −28% | 60% | 46% | 66% | 46%, 69% |
| Từ 80 | 276 | −30% | 70% | 50% | 64% | 64%, 74% |

- Từ 80 so với 60 đến 70, phần giảm thêm từ 20%, khoảng 95% khi lấy mẫu lại theo quý: +7 đến +28 điểm % (rõ); trước 7/2021 +13 đến +41 (rõ); từ 7/2021 −0 đến +29 (sát ranh giới). Trong cùng một quý: +14 (12 quý). 70 đến 80 so với
  60 đến 70: −1 đến +16, chưa rõ.
- Lợi suất trừ VN-Index sau 20 và 60 phiên không nhóm nào khác ngày thường rõ, nên khối chỉ nói độ sâu. RSI tuần từ 80 không cho thấy điều tương tự.

`domain/top_depth.py`, `GET /internal/trend/top/{mã}`, `components/top-depth.tsx`.

## Bước 2: nhãn "đáy đôi" trong bảng Phá đỉnh, thủng đáy
- Hai đáy liền nhau lệch nhau tối đa 3%, đáy sau đã biết; phiên đầu tiên giá đóng cửa dưới cả hai, trong 120 phiên và trước khi đóng cửa trên đỉnh ở giữa. Nhãn kèm ngày của hai đáy, chỉ ở nhóm Đóng cửa dưới đáy cũ.
- Đã đo bằng chính `doubles` (VN100 hiện nay từ 2016, đã trừ VN-Index, so với ngày thường, điểm %, dời mốc cắt đợt 5 cách):

| | Số lần | 20 phiên | Rõ | 60 phiên | Rõ | Từ 7/2021: 20 và 60 phiên |
|---|---|---|---|---|---|---|
| Thủng đáy đôi | 128 | −2,6 đến −3,6 | 5/5 | −3,8 đến −4,4 | 5/5 | −2,4 và −4,0, không rõ |
| Các lần thủng đáy khác | 1.362 | −0,6 đến −0,9 | 0/5 | −0,6 đến +1,0 | 0/5 | +0,4 và +2,2, không rõ |
| So thẳng | | −1,4 đến −2,4 | 2/5 | −3,4 đến −4,3 | 4/5 | |

`domain/lesson_patterns.py` (`doubles`), `market/old_levels.py`, `components/old-levels.tsx`.

## Bước 3: mười một quy tắc "Cao cấp, Bài 05" trong Kiểm chứng quy tắc kỹ thuật

| Quy tắc | Bài nói | Lần | 20 phiên | 60 phiên | Kết luận |
|---|---|---|---|---|---|
| Hai đỉnh, thủng đáy giữa | kém | 251 | −1,1 | −2,3 | Không thấy |
| Hai đỉnh, vượt cả hai | hơn | 112 | +2,1 rõ | +2,4 | Có |
| Hai đáy, thủng cả hai | kém | 128 | −2,7 rõ | −4,4 rõ | Có |
| Hai đáy, vượt đỉnh giữa | hơn | 224 | +0,7 | −1,5 | Không thấy |
| Vai đầu vai, thủng đường cổ | kém | 153 | −2,3 rõ | −3,6 | Có |
| Vai đầu vai ngược, vượt đường cổ | hơn | 108 | +1,2 | +0,2 | Không thấy |
| Tam giác, phá xuống | kém | 369 | −1,3 | −1,5 | Không thấy |
| Tam giác, phá lên | hơn | 266 | +0,9 | +1,6 | Không thấy |
| Phân kỳ RSI ba lần | kém | 47 | −0,4 | −2,6 | Không thấy |
| Xác nhận sớm, thủng đáy nhỏ | kém | 283 | +1,0 | −0,7 | Không thấy |
| Nhịp lùi 0,5 đến 0,618, chờ sóng 3 | hơn | 59 | −0,4 | +6,0 | Không thấy |

- Chênh lệch là điểm % so với ngày thường, đã trừ VN-Index. Từ 7/2021 không quy tắc nào trong ba quy tắc "Có" còn rõ (vai đầu vai gần bằng 0). Không quy tắc cũ nào đổi kết luận. Chỉ dùng giá đóng cửa; mọi quy tắc là sự kiện,
  tính ở phiên đầu tiên biết được. Không quy tắc nào tính vào mức 5 quy tắc xấu riêng.

`domain/lesson_patterns.py`.
