# Cấu trúc danh mục (My Portfolio buổi 4)

Nguồn: bài "Lựa chọn cổ phiếu và cấu trúc danh mục". Chủ sở hữu chọn cả bốn phần, ngưỡng tương quan 0,60 (26/12/2026). Mọi phép tính chạy trên máy, danh mục không gửi đi đâu; ứng dụng mô tả, không khuyến nghị, không đặt lệnh.

## 1. Các mã có trùng nhau không (`domain/portfolio_links.py`, trang Danh mục)
- Giá đã điều chỉnh, tối đa 250 phiên gần nhất, thay đổi từng phiên. Hai mã cần ít nhất 120 phiên chung; thiếu thì nêu tên mã và số phiên, không ước lượng.
- Cặp từ 0,60 trở lên là "đi sát nhau", ghi rõ cùng ngành hay khác ngành.
- Số mã: dưới 4 chưa đủ, 5 đến 8 là mức của bài, trên 8 dễ pha loãng. "Mã đều nhau" = 1 / tổng bình phương tỷ trọng.
- Phần dao động bớt được = dao động nếu mọi mã đi cùng nhau trừ dao động thật của danh mục, theo tỷ trọng hôm nay.
- Kiểm tra trước khi mua thêm dòng báo (không chặn) khi mã mua đi sát với mã đang giữ.

## 2. Beta danh mục và thử thay đổi
- Beta từng mã từ VNDirect; không có thì tự đo và ghi "(tự đo)". Beta chung là trung bình theo tỷ trọng trong phần cổ phiếu; thiếu beta của một mã thì không ra số chung.
- Thử thay đổi (`/portfolio-links/whatif/{từ}/{sang}/{số tiền}`): bán, mua hoặc đổi, so trước và sau về số mã, beta, dao động, cặp đi sát nhau, ngành, nhóm. Không ghi sổ, chưa trừ phí và thuế.
- Alpha, Sharpe, Sortino của sổ chỉ hiện từ 250 phiên; trước đó ghi số phiên đang có. Lãi suất so sánh là tiền gửi 12 tháng.

## 3. Cổ tức so với tiền gửi, nhóm 3 và nhóm 6 (trang Theo dõi)
- `domain/dividend_deposit.py`: cổ tức tiền mặt có ngày không hưởng quyền trong 12 tháng, chia lại theo cổ phiếu thưởng sau đó, trừ thuế, chia giá gần nhất, trừ lãi tiền gửi 12 tháng. Số năm có trả đếm từ 2022, năm đầu kho có ngày chốt quyền; không dùng dòng tiền "cổ tức đã trả" vì gồm cả phần trả cổ đông thiểu số của công ty con.
- Sáu nhóm cổ phiếu: nhóm hiệu quả nhận thêm mã có ROA cao hơn 3 năm trước và từ 8%. Thêm nhóm "Cơ hội phục hồi": lợi nhuận từng rơi dưới nửa đỉnh, năm gần nhất hơn đáy từ 30% nhưng chưa về đỉnh, bốn quý gần nhất vẫn tăng.

## 4. Hai câu hỏi trước khi mua, và khi giá chạm định giá (`services/buy_context.py`)
- Trước khi mua: VN-Index so với đỉnh một năm, P/E so với lịch sử, chiều lãi suất, tỷ giá; giá của mã so với định giá của ứng dụng và trung vị 5 năm của chính mã. Không kết luận.
- Danh mục liệt kê mã đang nắm đã chạm mức định giá, kèm tỷ trọng, beta, cổ tức, mã đi sát, vì bài không coi chạm định giá là đủ để bán.
- Mốc và chất xúc tác có thể gắn một trong bốn yếu tố thành công: môi trường, ngành, chiến lược, vận hành. Không bắt buộc, mốc cũ giữ nguyên.

## 5. Quy mô và thanh khoản trong Bộ lọc tín hiệu (chủ sở hữu chọn 26/12/2026)
- Hai tiêu chí theo bài: vốn hóa từ 1.500 tỷ (VNDirect, cũ quá 7 ngày thì ghi thiếu) và khối lượng khớp lệnh trung bình 15 phiên từ 100.000 cổ phiếu.
- 15 phiên lấy theo ngày VN-Index giao dịch, tới phiên mới nhất của mã; hụt một phiên thì ghi thiếu phiên nào, không tính trên số phiên còn lại. Lượt lấy giá đọc lại từ phiên hụt đầu tiên trong 45 ngày, để mã mới thêm hoặc thêm lại có đủ khối lượng ngay.
- Bảng kết quả hiện cả con số cạnh nhóm. Chỉ lọc các mã đang theo dõi, như mọi tiêu chí khác.

## Không làm
Bộ lọc 68 công ty của bài.

## Số mã và rủi ro (30/12/2026, `feat/elliott-bai-15-so-ma`, chỉ web)
Bước 2 của Elliott, Bài 15, chủ sở hữu chọn làm cả ba bước. Bài đó khuyên chỉ giao dịch 3 đến 5 mã, khác mức 5 đến 8 của buổi 4. Mức so và nhãn giữ nguyên; thêm bảng gập lại dưới dòng Số mã.

Cách đo: VN100 hiện nay từ 2016, cứ 20 phiên một ngày mua, mỗi ngày 200 danh mục ngẫu nhiên cho mỗi cỡ, chia đều, giữ 250 phiên, chỉ mã có giá trị giao dịch bình quân 20 phiên từ 10 tỷ. Các kỳ chồng lên nhau, nên đây là bức tranh, không phải kiểm định.

| Số mã | Kém bình quân các mã, 5% lần xấu nhất | Tỷ lệ lỗ |
|---|---|---|
| 1 | 63 điểm % | 41% |
| 3 | 38 | 35% |
| 5 | 29 | 33% |
| 8 | 24 | 31% |
| 10 | 21 | 30% |
| 15 | 17 | 30% |
| 20 | 14 | 29% |
| 30 | 11 | 29% |
