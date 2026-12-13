# Quy trình điều tra 5 bước — thiết kế

Ngày: 13/12/2026. Đề xuất 5 của kaizen từ bài "Behind the Numbers" buổi 2 (Long Phan, kế toán điều tra): người đọc báo cáo đi theo 5 bước
— động cơ, khoanh vùng, dồn tích, biến đổi tài sản, chất lượng lợi nhuận — thay vì đọc một danh sách dấu hiệu rời. Chủ sở hữu chọn ngày
13/12/2026: xếp danh sách dấu hiệu của Chất lượng báo cáo theo 5 bước, mỗi bước có tên, câu hỏi và số dấu hiệu bật; bước 5 tổng hợp;
công cụ MCP `chat_luong_bao_cao` trả thêm `quy_trinh`.

## Thiết kế

- **Bước và câu hỏi** (`STEPS` trong `valuation/quality.py`), mỗi dấu hiệu thuộc đúng một bước:
  1. **Động cơ** — ban điều hành có lý do để thổi lãi hay dìm lãi không: lỗ nhiều năm liền, lỗ lũy kế, ý kiến kiểm toán, sắp phát hành
     (trái phiếu chuyển đổi), khả năng trả lãi vay thấp.
  2. **Khoanh vùng** — nghi thổi lãi thì soi tài sản (bước 3–4), nghi dìm lãi thì soi nợ phải trả, dự phòng, nợ tiềm tàng: vấn đề pháp lý,
     nợ tiềm tàng tăng nhanh hơn vay.
  3. **Dồn tích** — lợi nhuận có tiền về không: lãi không có tiền, dồn tích cao, thu nhập trên giấy, lãi tài chính, phải thu tăng nhanh hơn
     doanh thu, doanh thu dồn quý 4, quý 4 cứu cả năm, phải thu theo tiến độ HĐXD, biên gộp đổi chiều, thuế suất thấp, M-Score, F-Score Dechow.
  4. **Biến đổi tài sản** — phải thu có bị chuyển thành khoản khác: phải thu khác, trả trước người bán, chi phí trả trước, lợi thế thương
     mại, xây dựng dở dang (tăng, chuyển), tiền mặt tại quỹ, tiền nhàn rỗi, vốn chủ tăng ngoài lợi nhuận. Dấu hiệu chưa xếp bước (dấu hiệu
     mới quên xếp) vào bước 4; có test buộc mọi id phải được xếp.
  5. **Chất lượng lợi nhuận** — không có dấu hiệu riêng: cộng số dấu hiệu bật và số đánh giá được của bốn bước, đọc cùng F-Score.
- **Kết quả** `report_quality(...)["steps"]`: mỗi bước `step`, `title`, `question`, `ids` (id dấu hiệu theo thứ tự danh sách), `flagged`,
  `evaluated`. Ngân hàng, chứng khoán, bảo hiểm cũng có `steps` (dấu hiệu của họ ít nên nhiều bước trống).
- **Nhãn mới `loss_streak` "Lỗ nhiều năm liền"** (bước 1, mọi ngành; ngân hàng, chứng khoán, bảo hiểm từ 13/12/2026 vì điểm e áp dụng cho mọi tổ chức niêm yết, chỉ khi kho có lợi nhuận năm): lợi nhuận sau thuế năm âm từ 2 năm liền đến năm gần
  nhất — năm sau có động cơ báo lãi, vì lỗ 3 năm liên tục là trường hợp hủy niêm yết bắt buộc (Nghị định 155/2020/NĐ-CP Điều 120 khoản 1
  điểm e, sửa đổi bởi Nghị định 245/2025/NĐ-CP, đọc bản ký số; xem `docs/decisions/market-rules.md`). Một năm lỗ: không báo, ghi lãi lỗ
  hai năm. Thiếu lợi nhuận năm trước: chưa đánh giá. Lỗ từ 3 năm liền (chủ sở hữu, 13/12/2026): chi tiết ghi thêm “Trường hợp hủy
  niêm yết bắt buộc nếu đúng trên BCTC năm đã kiểm toán và năm … là năm gần nhất”, vì lợi nhuận đọc từ VNDirect chưa đối chiếu với
  BCTC đã kiểm toán và năm mới nhất trong kho có thể chưa phải năm gần nhất.
- **Trang Định giá:** khối Chất lượng báo cáo hiện "Dấu hiệu theo quy trình điều tra 5 bước", mỗi bước một mục "Bước n. Tên · x dấu hiệu
  bật / y đánh giá được" (không có gì đánh giá được: nói rõ), câu hỏi, rồi các dấu hiệu. Kết quả lưu trước khi có `steps` hiện danh sách
  phẳng như cũ.

## Chạy thử (13/12/2026, trong bộ nhớ, không ghi `data/`)

56 mã có dữ liệu cơ bản: 42 phi tài chính có nhãn Lỗ nhiều năm liền, không mã nào bật. Số mã có ít nhất một dấu hiệu bật theo bước: bước 1:
5, bước 2: 3, bước 3: 28, bước 4: 21; bước 5 (tổng): 35.

## Không làm

- Không chấm điểm tổng hay kết luận gian lận; bước 5 chỉ cộng số. Không đổi quy tắc của các dấu hiệu đã có.
- Không thêm nhãn "sắp phát hành" mới: dấu hiệu trái phiếu chuyển đổi đã có; kế hoạch phát hành trong nghị quyết chưa đọc tự động.
