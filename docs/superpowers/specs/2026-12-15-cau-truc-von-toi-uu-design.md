# Cấu trúc vốn tối ưu trên trang Định giá

Ngày: 15/12/2026. Nguồn: CGBA buổi 4, phần V (Khung cấu trúc vốn tối ưu). Các ngưỡng do chủ sở hữu chọn ngày 15/12/2026.

## Đo lường gì

- **Tỷ lệ nợ** = vay ÷ (vay + vốn chủ). Tính từ chỉ số vay/vốn chủ của VNDirect (`DEBT_TO_EQUITY_AQ`), ở quý mới nhất của mã.
- **Mốc so sánh**: trung vị tỷ lệ nợ của các mã cùng nhóm ngành (nhóm của So sánh ngành), cùng quý, không tính mã đang xem. Cần ít nhất 3 mã cùng ngành có số.
- **Vì sao lấy trung vị ngành làm mốc**: mức tối ưu thật phụ thuộc chi phí vốn (WACC) và rủi ro kinh doanh. Hai số này không có nguồn công khai.

## Xếp nhóm

| Điều kiện | Nhóm | Câu nhắc theo bài | Cảnh báo |
| :-- | :-- | :-- | :-- |
| Tỷ lệ nợ ≤ nửa trung vị | Còn dư địa đòn bẩy | Có thể vay thêm cho dự án mở rộng (HPG 2017–2018) | không |
| Tỷ lệ nợ < trung vị + 15 điểm % | Gần mức của ngành | – | không |
| Vay quá mức, khả năng trả lãi 4 quý dưới 1,5 lần hoặc âm (EBIT âm) | Vay quá mức, có nguy cơ phá sản | Bán bớt tài sản, hoán đổi nợ thành cổ phần, thương lượng với chủ nợ (HAG, HNG); chia cổ tức tiền mặt thì nêu thêm | có |
| Vay quá mức, không có nguy cơ, có chia cổ tức tiền mặt trong 4 quý | Vay quá mức, không có nguy cơ phá sản | Nên giữ lại lợi nhuận: có dự án tốt thì phát hành thêm cổ phần, không có thì trả bớt nợ gốc | có |
| Vay quá mức, không có nguy cơ, không chia cổ tức tiền mặt | Vay quá mức, không có nguy cơ phá sản | Đúng hướng của bài | không |
| Vay quá mức, chưa có số khả năng trả lãi | Vay quá mức | Chưa xét được nguy cơ | không |

"Vay quá mức" nghĩa là tỷ lệ nợ cao hơn trung vị ngành từ 15 điểm % trở lên.

## Khi thiếu số

Không xếp nhóm, và ghi rõ lý do, trong các trường hợp:

- mã chưa có chỉ số vay/vốn chủ;
- vốn chủ âm;
- dưới 3 mã cùng ngành có số.

## Phạm vi

- Chỉ áp dụng cho doanh nghiệp thường.
- Chỉ hiện trên Định giá, ngay dưới dòng Ma trận BCG.
- Từ ngày 15/12/2026, theo yêu cầu của chủ sở hữu, công cụ MCP `so_sanh_nganh` cũng trả về phần này (trường `cau_truc_von`).

## Đếm ngày 15/12/2026

| Nhóm | Toàn sàn | Mã đang theo dõi |
| :-- | --: | --: |
| Còn dư địa đòn bẩy | 102 | 8 |
| Gần mức của ngành | 140 | 23 |
| Vay quá mức, có nguy cơ phá sản | 47 | 1 |
| Vay quá mức, không có nguy cơ, vẫn chia cổ tức tiền mặt | 31 | 5 |
| Vay quá mức, không có nguy cơ, không chia cổ tức tiền mặt | 29 | 5 |
| Vay quá mức, chưa có số khả năng trả lãi | 2 | 0 |
| Thiếu số | 12 | 0 |
