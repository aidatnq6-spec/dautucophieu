# Mã theo dõi theo các quy tắc có kết quả rõ (27/12/2026)

Chủ sở hữu chọn ngày 27/12/2026: một bảng cho biết mỗi mã theo dõi đang khớp quy tắc nào trong số quy tắc đã đo có kết quả rõ, thay vì mở từng khối.

## Cách tính (`market/clear_rules.py`, `/internal/trend/clear-rules`, trang Xu hướng)
- Quy tắc lấy từ `data/rule-checks.json` lúc xem: quy tắc cổ phiếu có kết luận "Có" hoặc "Ngược lại" ở 20 hoặc 60 phiên. Tốt hay xấu theo dấu của chênh lệch đo được, không theo lời bài. Quy tắc rõ hai chiều ngược nhau ở hai mốc thì bỏ.
- Mã đang khớp hay không do chính đoạn code đo hằng tháng trả lời (`domain/rule_checks.matches_now` gọi `_moments` tại phiên cuối), nên hai nơi không thể hiểu quy tắc khác nhau. Có test cắt dữ liệu ở nhiều phiên và so với phép đo.
- Trạng thái (giá dưới MA50, tuần giảm…) phải đang có ở phiên cuối; sự kiện (cắt, vượt, thủng) tính trong số phiên mà kết quả còn rõ, kèm ngày.
- Nhóm quy tắc phải so với cả nhóm VN100 (`COMPARED`) không xét được cho từng mã; bảng nêu tên chúng.
- Giá đóng cửa từ kho dài hạn; cao, thấp, khối lượng từ nến ngày của biểu đồ, phiên mới từ kho giá, quy theo tỷ lệ với giá đóng cửa cùng ngày. Thiếu nến trong 300 phiên gần nhất thì chỉ xét quy tắc theo giá đóng cửa và nêu tên mã.
- Quy tắc mà từ nửa số mã trở lên cùng khớp (khi có từ 10 mã) là quy tắc chung: liệt kê một lần ở đầu, trong bảng chỉ đếm.
- Kết quả được giữ 10 phút trong bộ nhớ vì phép tính mất vài giây.

## Thay đổi so với phiên trước (chủ sở hữu chọn ngày 27/12/2026)
- Lượt 20:00, sau kho giá dài hạn (`clear-rules-save`), lưu quy tắc từng mã theo dõi đang khớp vào `data/clear-rules/<phiên>.json`, giữ 250 phiên; nhật ký chỉ ghi số đếm.
- Khối so với bảng gần nhất trước phiên đang xem: trạng thái mới có hoặc đã hết, sự kiện xảy ra sau phiên đó. Sự kiện chỉ cũ dần đi thì không gọi là hết.
- Không so mã hoặc quy tắc chỉ có ở một bên (mã mới theo dõi, quy tắc đổi khi sang tháng), và quy tắc cần nến khi một bên thiếu nến.

## Không làm
- Không có điểm tổng, không xếp hạng mua bán: các quy tắc trùng nhau nhiều, chênh lệch nhỏ, và so nhiều quy tắc cùng lúc thì vài kết quả rõ là do may rủi.
