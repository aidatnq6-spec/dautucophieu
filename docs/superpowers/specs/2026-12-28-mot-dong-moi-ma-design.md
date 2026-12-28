# Một dòng mỗi mã ở tab Đã đo được (chủ sở hữu duyệt ngày 28/12/2026)

## Đã đo (phiên 25/12/2026, dữ liệu thật, tên mã thay bằng ký hiệu)
- Số màn hình phải cuộn, máy tính cao 900 và điện thoại cao 800 điểm ảnh: Quy tắc có kết quả rõ 4,0 và 12,2; Phá đỉnh, thủng đáy 3,0 và 13,0; Mã đang đi ngang 1,3 và 4,4; Thử lại đáy 0,8 và 2,9; Phân kỳ MACD tuần 0,6 và 1,2.
- Phá đỉnh, thủng đáy có 33 dòng: 25 đóng cửa dưới đáy cũ (8 đã quá 5 phiên), 8 chỉ là râu nến.

## Bố cục
- Phá đỉnh, thủng đáy: hiện sẵn các lần đóng cửa qua mức cũ trong 5 phiên gần nhất; lần cũ hơn và hai nhóm râu nến thu vào dòng bấm có số đếm. Mốc 5 phiên chọn cho gọn, không phải số đã đo.
- Màn hình hẹp (từ 1050 điểm ảnh trở xuống, chỗ bảng vẫn chuyển thành thẻ): Quy tắc có kết quả rõ, Phá đỉnh thủng đáy, Mã đang đi ngang hiện mỗi mã một dòng, bấm mở đủ các cột (`row-list.tsx`). Nhãn đáy đôi, khối lượng lớn, RSI từ 70 ở ngay trên dòng. Màn hình rộng giữ bảng.
- Dòng hẹp của Quy tắc có kết quả rõ đếm gộp mọi quy tắc xấu; quy tắc không tính vào mức 5 được ghi khi mở ra.
- Cách tính, thứ tự, con số, Thử lại đáy và Phân kỳ MACD tuần giữ nguyên.
