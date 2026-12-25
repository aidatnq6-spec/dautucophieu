# EBIT chia cho ai và Sức chịu đựng trả lãi (chủ sở hữu chọn, 25/12/2026)

Bài: phần 2, IV.3 "Cấu trúc vốn của doanh nghiệp – Đòn bẩy tài chính". Phần lớn bài đã có (spec 2026-12-23-cau-truc-von-hpg, nhãn Khả năng
trả lãi thấp mốc 4 lần, Cấu trúc vốn tối ưu). Bài nói ở mức 4 lần EBIT chia bốn phần bằng nhau; tính lại thì với thuế 20% là lãi vay 1, thuế 0,6, còn
2,4 cho cổ tức và giữ lại. Ứng dụng hiện tỷ lệ thật, không so với 25% mỗi phần.

## Bước 1. EBIT chia cho ai (Bảng số tài chính)
- Nhóm Phân bổ EBIT (14/12/2026) đã có lãi vay, thuế, LNST ÷ EBIT. Thêm hai dòng tách LNST: cổ tức tiền đã trả ÷ EBIT và phần giữ lại ÷ EBIT
  (LNST − cổ tức tiền), theo năm và 4 quý. Thiếu dòng cổ tức thì hai dòng này trống, ba dòng cũ vẫn hiện. Giữ lại âm là chia nhiều hơn LNST.
- Bảng theo năm thêm nhóm "Phân bổ EBIT cộng 3 năm" ngay sau Cổ tức tiền: bốn phần trên tổng EBIT của năm đó và hai năm liền trước, vì cổ tức trả
  trong năm thường là của năm trước. Thiếu năm hoặc thiếu dòng, hoặc tổng EBIT không dương thì trống.
- Cổ tức tiền gồm cả phần công ty con trả cổ đông không kiểm soát, như LNST trong nhóm này. Cổ tức bằng cổ phiếu không tính.

## Bước 2. Sức chịu đựng trả lãi (trang mã, sau Nợ vay ròng)
- EBIT (LNTT + lãi vay) và lãi vay 4 quý gần nhất, nợ vay cuối quý gần nhất (vay ngắn + dài hạn). Nêu số lần trả lãi hiện tại, EBIT giảm bao nhiêu %
  thì còn 4 lần (mốc của bài và của nhãn Khả năng trả lãi thấp) và 1 lần (vừa đủ trả lãi).
- Bảng giả định: EBIT giữ nguyên, giảm 20%, 30%, 50% × lãi suất tăng 0, 1, 2, 3 điểm % trên toàn bộ nợ vay cuối quý, cả năm. Đây là phép thử, không phải
  dự báo; nợ vay lãi suất cố định chưa bị ảnh hưởng ngay, nên cột lãi suất là trường hợp xấu.
- Thiếu một trong bốn quý, hoặc thiếu nợ vay: nêu quý thiếu, không tính. Không vay, có vay mà không có chi phí lãi vay, EBIT không dương: nêu bằng lời.
  Lãi vay dưới 2% nợ vay: nhắc lãi có thể đã được vốn hóa nên số lần đang cao hơn thực tế.
- Không áp dụng cho ngân hàng, chứng khoán, bảo hiểm. Không phải dấu hiệu trong Chất lượng báo cáo.
- Đếm khi đề xuất (40 mã có lãi vay, số năm gần nhất): dưới 4 lần 6; lãi suất tăng 2 điểm 15; EBIT giảm 30% 15; cả hai 23.


## Bước 3. Cho Claude
- `bao_cao_tai_chinh` (ky nam, nam_tai_chinh, doanh nghiệp thường) thêm chia_ebit từng năm (kèm ba_nam) và suc_chiu_dung_tra_lai của 4 quý gần nhất
  (số lần, mức giảm EBIT còn 4 lần và 1 lần, bảng giả định, ly_do khi thiếu). /dautu-ma đọc trong nhóm Nợ và đòn bẩy. Plugin 0.101.0.
