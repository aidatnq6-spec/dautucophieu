# Lãi vay vốn hoá lớn (Chất lượng báo cáo)

Ngày: 14/12/2026. Chủ sở hữu chọn ngưỡng 50% (AskUserQuestion, cùng ngày).

## Vì sao

Khi chạy thử `/dautu-ma KDH` (14/12/2026), dấu hiệu "Lãi vay ghi nhận mà không trả" ([2026-12-14-lai-vay-khong-tra-design.md](2026-12-14-lai-vay-khong-tra-design.md)) cho tỷ lệ trả lãi 1.560,7%. Lý do là KDH ghi chi phí lãi vay trên kết quả kinh doanh bằng 0 trong 2023–2025, trong khi tiền lãi đã trả mỗi năm khoảng 740–818 tỷ. Chủ đầu tư bất động sản vốn hoá lãi vay vào hàng tồn kho hay XDCB dở dang (VAS 16; Behind the Numbers buổi 4 nêu "chi phí lãi vay vốn hóa" tập hợp vào XDCB dở dang). Khi đó lợi nhuận và khả năng trả lãi trông tốt hơn bản chất, và chi phí này chỉ vào giá vốn khi bàn giao, hoặc vào khấu hao khi tài sản đưa vào dùng. Dấu hiệu cũ không nhìn ra trường hợp này, nên cần một dấu hiệu chiều ngược lại.

## Quy tắc

- id `interest_capitalised`, nhãn "Lãi vay vốn hoá lớn", thuộc bước 4 "Biến đổi tài sản", đứng sau `cip_transfer`.
- Chỉ áp dụng cho doanh nghiệp phi tài chính, dùng số năm của báo cáo tài chính (`statements`, cần `lines_version` ≥ 19, là phiên bản đã có `interest_paid`).
- Xét 5 năm gần nhất, tính đến năm mới nhất có tiền lãi vay đã trả.
- Mỗi năm, phần chênh lệch = |tiền lãi vay đã trả| − chi phí lãi vay. Năm có phần chênh lệch dưới 10 tỷ thì bỏ qua.
- **Bật** khi có một năm mà phần chênh lệch từ **50%** lợi nhuận trước thuế cùng năm, hoặc năm đó lợi nhuận trước thuế không dương.
- Chi tiết của năm lớn nhất (năm lỗ đứng trước) ghi: tiền lãi đã trả, chi phí lãi vay, phần chênh lệch và tỷ lệ trên lợi nhuận trước thuế, rồi hàng tồn kho và XDCB dở dang cuối năm (nếu có), cùng các năm khác cũng bật.
- Không bật thì ghi năm có tỷ lệ lớn nhất, hoặc ghi rằng không năm nào chênh lệch từ 10 tỷ.
- Thiếu chi phí lãi vay hay lợi nhuận trước thuế ở một năm có chênh lệch đáng kể, mà không năm nào bật: không đánh giá được, ghi rõ năm thiếu.
- Đây là số ước tính từ dòng tiền: tiền trả trong năm có thể gồm lãi dồn từ năm trước. Quy tắc ghi rõ điều này và nhắc đọc thuyết minh chi phí đi vay được vốn hoá.

## Ngoài phạm vi

Không đọc số lãi vay vốn hoá trong thuyết minh (VNDirect không có dòng này). Không đổi dấu hiệu "Lãi vay ghi nhận mà không trả".
