# Lãi đánh giá lại của công ty chứng khoán

Ngày: 14/12/2026. Chủ sở hữu chọn ngưỡng cùng ngày. Gồm một nhóm dòng mới trên Bảng số tài chính của công ty chứng khoán và hai dấu hiệu trong Chất lượng báo cáo, ở bước 3 (Dồn tích), chỉ cho công ty chứng khoán.

## Vì sao

Behind the Numbers buổi 4, mục 9: theo IFRS 9 (công ty chứng khoán đã áp dụng theo Thông tư 334), biến động giá trị tài sản FVTPL đi thẳng vào lợi nhuận (trên đường), còn biến động của tài sản AFS nằm ở thu nhập toàn diện khác (dưới đường), không vào EPS, cổ tức hay ESOP. Hai rủi ro:

1. Lợi nhuận phần lớn là lãi đánh giá lại chưa thực hiện: chưa bán, chưa có tiền, đảo chiều khi giá xuống.
2. *Cherry picking*: mã đang lên xếp vào FVTPL để lãi vào lợi nhuận, mã đang lỗ xếp vào AFS để lỗ nằm dưới đường.

## Nguồn

Báo cáo VNDirect của công ty chứng khoán (`data/statements-financial`, mẫu 89–91), năm dòng mới của mẫu 90, tên kiểm trong `v4/financial_models` ngày 14/12/2026:

| Mã dòng | Tên VNDirect | Khóa |
|---|---|---|
| 700039 | Lãi từ các tài sản tài chính ghi nhận thông qua lãi/lỗ (FVTPL) | `fvtpl_gain` |
| 700041 | Chênh lệch tăng đánh giá lại các TSTC thông qua lãi/lỗ | `fvtpl_reval_up` |
| 700046 | Lỗ các tài sản tài chính ghi nhận thông qua lãi lỗ (FVTPL) | `fvtpl_loss` |
| 700048 | Chênh lệch giảm đánh giá lại các TSTC thông qua lãi/lỗ | `fvtpl_reval_down` |
| 700076 | Lãi/(Lỗ) từ đánh giá lại các tài sản tài chính sẵn sàng để bán | `afs_oci` |

`FIN_LINES_VERSION` lên 5; ngân hàng, công ty chứng khoán và bảo hiểm đang theo dõi lấy lại lịch sử một lần ở lượt 20:00 kế tiếp.

### Dấu của hai dòng đánh giá lại

Đo trên 21 công ty chứng khoán HOSE, các quý từ 2024: dòng giảm (700048) dương 216 lần, âm 42 lần; dòng tăng (700041) cũng có lúc âm. Có hai trường hợp:

- Cả khối ghi số âm (tổng lỗ 700046 cũng âm): chỉ là cách ghi dấu.
- Tổng khối dương mà dòng âm: phần đã ghi nhận trước đó được hoàn lại (thường khi bán), làm giảm khối đó.

Vì vậy mỗi dòng được đọc theo dấu tổng khối của nó: tổng khối âm thì đổi dấu dòng, không thì giữ nguyên. **Lãi đánh giá lại FVTPL ròng** = tăng (đã đọc dấu) − giảm (đã đọc dấu). Thiếu một trong bốn dòng thì không tính.

## Bảng số tài chính

Công ty chứng khoán, sau "Vốn hoá / Doanh thu hoạt động", nhóm mới **Lãi đánh giá lại (FVTPL, AFS)**:

- **Lãi đánh giá lại FVTPL ròng (chưa thực hiện)**: số của kỳ; chế độ Quý cộng 4 quý.
- **Lãi đánh giá lại FVTPL ròng ÷ LNTT**: cùng kỳ; lợi nhuận trước thuế không dương thì để trống.
- **Đánh giá lại AFS (thu nhập toàn diện khác)**: số của kỳ; chế độ Quý cộng 4 quý.

## Dấu hiệu "Lãi đánh giá lại chiếm phần lớn lợi nhuận"

Cửa sổ là 4 năm, kết thúc ở năm gần nhất có dòng tăng đánh giá lại.

- Chỉ xét năm có lợi nhuận trước thuế dương.
- Một năm bật khi lãi đánh giá lại FVTPL ròng từ 50% lợi nhuận trước thuế (chủ sở hữu chọn; 3 trong 21 công ty chứng khoán HOSE ở năm 2025, 4 ít nhất một năm 2022–2025).
- Chi tiết khi bật, lấy năm tỷ lệ cao nhất: lãi ròng (tăng, giảm), tỷ lệ, lợi nhuận trước thuế; các năm bật khác.
- Chi tiết khi tắt: năm tỷ lệ cao nhất và tỷ lệ, hoặc "không năm nào lợi nhuận trước thuế dương".

## Dấu hiệu "Lãi FVTPL, lỗ nằm ở AFS"

Cùng cửa sổ.

- Một năm bật khi lãi đánh giá lại FVTPL ròng dương, đánh giá lại AFS âm, và phần lỗ AFS từ 10% lợi nhuận trước thuế dương (chủ sở hữu chọn; 4 trong 21 công ty ít nhất một năm 2022–2025).
- Chi tiết khi bật, lấy năm lỗ AFS lớn nhất (theo tỷ lệ): lãi FVTPL ròng vào lợi nhuận, lỗ AFS vào thu nhập toàn diện khác, tỷ lệ so với lợi nhuận trước thuế; các năm bật khác.
- Chi tiết khi tắt: "không năm nào vừa lãi đánh giá lại FVTPL vừa lỗ AFS từ 10% lợi nhuận trước thuế".

Không đánh giá (cả hai): bản lưu trước `FIN_LINES_VERSION` 5 ("Chưa đồng bộ…"), chưa năm nào có dòng tăng đánh giá lại, năm trong cửa sổ thiếu dòng cần dùng (ghi "Thiếu …").

## Không làm

- Không xét ngân hàng, bảo hiểm (mẫu báo cáo khác).
- Không đọc thuyết minh phân loại từng mã FVTPL/AFS: nguồn số không có.
