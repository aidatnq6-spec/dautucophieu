# Khối lượng theo mức chịu lỗ (27/12/2026)

Bước 1 của Bài 06 (DHE, Phân tích kỹ thuật trung cấp), chủ sở hữu chọn làm cả bốn bước ngày 27/12/2026. Trả lời câu "mua bao nhiêu" từ số tiền chấp nhận mất, không từ niềm tin.

- Nằm trong Kiểm tra trước khi mua, dưới Điểm dừng lỗ. Mức dừng: đáy cũ (mặc định), đáy nến, hoặc mức khác tự gõ (nghìn đồng).
- Lỗ mỗi cổ phiếu = giá nhập − mức dừng. Số cổ phiếu tối đa = số tiền chịu lỗ ÷ lỗ mỗi cổ phiếu, làm tròn xuống lô 100; dưới một lô thì nêu số cổ phiếu lẻ.
- Lệnh đang nhập vượt thì báo và nêu phần vượt; không chặn lệnh. Mức dừng không thấp hơn giá nhập thì nói không tính được.
- Tính trong trình duyệt (`lib/trade-risk.ts`, `components/risk-size.tsx`); số tiền chịu lỗ lưu ở `buy-max-loss` của trình duyệt, không gửi lên máy chủ, không gửi AI.
- Phần mềm không gợi ý số tiền chịu lỗ và không khuyên mua hay bán. Chưa gồm phí, thuế, khoảng trống giá và hai phiên chờ T+2; giao diện ghi rõ.
