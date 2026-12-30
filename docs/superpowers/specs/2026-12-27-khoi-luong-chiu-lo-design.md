# Khối lượng theo mức chịu lỗ (27/12/2026)

Bước 1 của Bài 06 (DHE, Phân tích kỹ thuật trung cấp), chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Trả lời câu "mua bao nhiêu" từ số tiền chấp nhận mất, không từ niềm tin.

- Nằm trong Kiểm tra trước khi mua, dưới Điểm dừng lỗ. Mức dừng: đáy cũ (mặc định), đáy nến, hoặc mức khác tự gõ (nghìn đồng).
- Lỗ mỗi cổ phiếu = giá nhập − mức dừng. Số cổ phiếu tối đa = số tiền chịu lỗ ÷ lỗ mỗi cổ phiếu, làm tròn xuống lô 100; dưới một lô thì nêu số cổ phiếu lẻ.
- Lệnh đang nhập vượt thì báo và nêu phần vượt; không chặn lệnh. Mức dừng không thấp hơn giá nhập thì nói không tính được.
- Tính trong trình duyệt (`lib/trade-risk.ts`, `components/risk-size.tsx`); số tiền chịu lỗ lưu ở `buy-max-loss` của trình duyệt, không gửi lên máy chủ, không gửi AI.
- Phần mềm không gợi ý số tiền chịu lỗ và không khuyên mua hay bán. Chưa gồm phí, thuế, khoảng trống giá và hai phiên chờ T+2; giao diện ghi rõ.

## Chia lệnh hai phần (Elliott, Bài 20; chủ sở hữu chọn 30/12/2026)
- Khối gập **Chia lệnh thành hai phần**: phần 1 ở giá đang nhập, phần 2 ở giá tự gõ, chung mức dừng lỗ và số tiền chịu lỗ. Phần 1 mặc định 50% số cổ phiếu, sửa được từ 1% đến 99%.
- Số cổ phiếu = số tiền chịu lỗ ÷ lỗ trung bình mỗi cổ phiếu theo tỷ lệ chia; mỗi phần làm tròn xuống lô 100 nên tổng lỗ không vượt mức. Phần nào dưới một lô thì nói không đủ chia.
- Nêu giá vốn trung bình, lỗ khi mua đủ hai phần và khi mới mua phần 1; lệnh đang nhập nhiều hơn phần 1 thì nêu, không chặn. Không gợi ý giá phần 2, không nhắc mua phần 2, không lưu phần 2.
- Đã đo 30/12/2026 (VN100 hiện nay từ 2016, 1.427 nhịp flat, zigzag, đảo chiều 5%): phần 1 khi đóng cửa trên đường giữa kênh, phần 2 khi trên B, dừng khi đóng cửa từ đáy C trở xuống, giữ tối đa 60 phiên, trừ VN-Index, tiền chưa mua tính 0. 72% tới lượt phần 2.

| Cách mua | Trung bình | 5% xấu nhất từ |
|---|---|---|
| Mua hết ở đường giữa | +3,5% | −15,3% |
| Nửa trước, nửa khi trên B | +3,0% | −14,1% |
| Chỉ mua khi trên B | +2,4% | −14,1% |

  Chênh lệch nhỏ, chưa kiểm định; các mức lời chưa so với ngày thường nên không nói mẫu này có lợi thế.
