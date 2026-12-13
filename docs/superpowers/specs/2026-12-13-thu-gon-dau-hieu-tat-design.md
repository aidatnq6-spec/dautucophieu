# Thu gọn dấu hiệu tắt (Chất lượng báo cáo)

Ngày: 13/12/2026. Chủ sở hữu chọn cùng ngày, sau khi rà lại Chất lượng báo cáo.

## Vì sao

Mỗi mã phi tài chính có khoảng 34 dấu hiệu. Mỗi dòng in đủ chi tiết và cả quy tắc, kể cả khi dấu hiệu tắt. Trên 56 mã đang theo dõi (13/12/2026), một mã thường chỉ bật 0–2 dấu hiệu: 19 mã không bật dấu hiệu nào, mã nhiều nhất bật 9. Người đọc phải đi qua khoảng 30 dòng "tắt" mới tới vài dòng cần xem.

## Hành vi

Áp dụng ở mọi chỗ hiện danh sách Chất lượng báo cáo (Định giá tham khảo, trang mã):

- Trong mỗi bước của quy trình điều tra, dấu hiệu **bật** và dấu hiệu **không đánh giá được** hiện đầy đủ như trước, theo thứ tự backend trả về. Dòng không đánh giá được vẫn hiện, vì nó nói thiếu gì (quy tắc không đoán số).
- Dấu hiệu **tắt** gom vào một dòng có thể mở: "N dấu hiệu tắt". Mở ra thì thấy đủ nhãn, chi tiết của từng dấu hiệu.
- **Quy tắc** của mỗi dấu hiệu không in liền sau chi tiết nữa mà nằm sau nút "Quy tắc" của dòng đó, bấm để mở.
- Số đếm của bước ("x dấu hiệu bật / y đánh giá được") giữ nguyên.
- Kết quả đã lưu từ trước khi có các bước (danh sách phẳng) cũng tách như vậy: dấu hiệu bật và không đánh giá được trước, dấu hiệu tắt gom lại.

Không đổi dữ liệu hay backend; MCP `chat_luong_bao_cao` vẫn trả đủ mọi dấu hiệu kèm quy tắc.
