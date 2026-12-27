# Dấu chân tiền lớn (chủ sở hữu duyệt 27/12/2026)

Kaizen bước 3/4 từ DHE Phân tích kỹ thuật trung cấp, Bài 01: "khối lượng là dấu chân của dòng tiền lớn", ví dụ TCB. Kiểm lại ví dụ bằng VNDirect: phiên 14/10/2020 TCB khớp 1.102 tỷ trên 7.602 tỷ
của HOSE (14,5%) và tăng 6,78% (bài ghi 4,54%); phiên "tương đương" 1.000 tỷ của bài chỉ là 4,4% của 22.790 tỷ. Số tiền phải đặt cạnh cả sàn mới so được.

## Hành vi (Dòng tiền & kỹ thuật, trang Theo dõi)
- Cột Giá trị khớp: giá trị khớp lệnh của phiên (tỷ đồng), tỷ trọng trong giá trị khớp lệnh HOSE, và tỷ trọng thường ngày (đứng giữa của 20 phiên trước có trong kho).
- Lọc nhanh "Giá trị khớp bất thường": tỷ trọng từ 2 lần mức thường ngày và giá trị từ 10 tỷ đồng (mốc 10 tỷ để bỏ mã rất ít giao dịch).
- Số lấy từ ảnh chụp phiên (`data/brief`, `value_mn` có từ 20/11/2026) và tổng của cùng ảnh chụp; không nhân giá với khối lượng. Không cùng ngày với giá đóng cửa mới nhất thì để trống; chưa đủ 20 phiên thì
  chỉ hiện tỷ trọng.
- Chỉ nói tiền dồn vào mã. Lệnh nào cũng có người mua và người bán, nên không suy ra tổ chức đang mua như bài viết.

Đếm ngày 21–25/12/2026: mỗi phiên 2–5 mã theo dõi, 10–16 mã cả sàn.

`domain/flow_board.py` (`matched_row`), `services/flow_board.py` (`_matched`), `flow-board.tsx`.
