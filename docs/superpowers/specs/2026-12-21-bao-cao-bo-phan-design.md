# Báo cáo bộ phận và kho toàn văn BCTC

Chủ sở hữu duyệt ngày 21/12/2026, từ bài Đọc BCTC IV.2 "Báo cáo bộ phận (FPT, thuyết minh 34)".

## Vì sao
Số hợp nhất không cho thấy mảng nào tạo lãi, mảng nào ngốn vốn. Báo cáo bộ phận (VAS 28) cho doanh thu, LNTT, tài sản, nợ phải trả theo lĩnh vực
hoặc khu vực, có cột loại trừ hợp nhất và năm trước.

## Nguồn có gì, thiếu gì (thử 21/12/2026)
- VNDirect không có dòng nào theo bộ phận (v4/financial_models của FPT: 696 dòng, mọi nhóm).
- Chỉ có thuyết minh trong BCTC trên CafeF. 8/8 bản thử là bản scan (52–134 trang), OCR trọn mất 35–123 giây một bản.
- OCR trọn 3 bản: 2 bản chỉ có một bộ phận (chỉ đoạn chữ), 1 bản có bảng tài sản, nợ theo lĩnh vực và doanh thu, giá vốn theo khu vực; OCR lệch chữ
  số trong bảng (một mảng đọc ra lớn hơn cột Tổng), nên chỉ nhận dòng cộng khớp.

## Các bước (chủ sở hữu chọn cả bốn)
1. **Kho toàn văn BCTC** (`market/statement_text.py`, `data/bctc-text/<MÃ>/<năm>.json.gz`): BCTC năm gần nhất đã kiểm toán của mỗi mã đang theo
   dõi (tệp của Ý kiến kiểm toán), OCR trọn một lần, giữ chữ từng trang nguyên văn. Chạy riêng ban ngày, cuối lượt 08:30 (chủ sở hữu chọn), tối đa
   30 phút, mỗi bản tối đa 5 phút, lỗi thì thử lại 3 ngày, hết giờ giữa chừng thì lượt sau đọc tiếp từ trang dở (27/12/2026); tệp nguồn đổi thì đọc lại. Đọc trọn trình bày lại (lượt 20:00) dùng kho khi đã có bản đó.
2. **Thuyết minh Báo cáo bộ phận** trên trang mã và công cụ MCP: nguyên văn mục; "chỉ một bộ phận" khi công ty nói vậy; có bảng thì doanh thu, LNTT,
   tài sản, nợ theo mảng chỉ khi các mảng (cùng loại trừ) cộng đúng cột Tổng; tỷ trọng, tài sản thuần, LNTT/tài sản thuần, so năm trước.
3. **Dấu hiệu mảng ngốn vốn** (Chất lượng báo cáo): ngưỡng chủ sở hữu chọn sau khi kho đọc xong, theo số đếm thật. **Đã dừng 25/12/2026** (xem Bước 3).
4. **Gợi ý nhập Số liệu vận hành**: từ bảng đã đọc, gợi ý nhóm "Doanh thu theo mảng"; chủ sở hữu xác nhận từng số trước khi lưu.

## Bước 2 đã làm (21/12/2026)
- `market/segments.py` đọc kho lúc xem. Mục thuyết minh tìm theo tiêu đề chữ hoa có số (như Thuyết minh gián tiếp, kể cả khi OCR thêm một chữ
  lề trước số: "l 38 …"); đoạn chính sách "3.24 Thông tin theo bộ phận" tới mục chính sách kế tiếp. `mot_bo_phan`: câu công ty nói chỉ một bộ
  phận, chỉ một lĩnh vực, lĩnh vực duy nhất hoặc không trình bày thông tin bộ phận, nguyên văn.
- Bảng: dòng tiêu đề cột kết thúc bằng Tổng (Cộng, Hợp nhất), không phải tiêu đề chữ hoa; tên cột tách theo chữ hoa đầu từ, không tách được
  thì đánh số và hiện tiêu đề nguyên văn. Dòng nhận khi số cột đúng và các cột trước (kể cả loại trừ) cộng đúng cột cuối; không thì vào
  `khong_khop`, không có số. Dòng chỉ ghi kỳ ("Năm nay Năm trước") đóng bảng: bảng hai cột theo khu vực không có cột Tổng chưa đọc.
- Kỳ `nay`/`truoc` theo chữ trên hoặc ngay trên tiêu đề (cuối năm, năm nay, năm của báo cáo / đầu năm, năm trước). Tài sản thuần = tài sản
  bộ phận − nợ phải trả bộ phận cùng bảng; `ty_suat` = LNTT (không có thì lợi nhuận bộ phận) năm nay trên tài sản thuần cuối năm, ghép cột
  theo tên; `so_sanh` = % đổi của cùng dòng giữa hai kỳ cùng cột, không tính cho cột loại trừ.
- Sửa sau khi đếm trên kho (9 bản, 21/12/2026): đơn vị in liền ("TriệuVND") vẫn là dòng đơn vị, số cột lấy từ dòng đơn vị hoặc dòng đầu
  tiên cộng khớp (tên cột ngân hàng hay tách sang dòng trên), dòng chỉ có gạch không phải dòng số, nhãn dài sang dòng sau được nối, nhãn
  ngân hàng "III. Tài sản", "IV. Nợ phải trả", "Tổng tài sản tại ngày cuối năm" được nhận. Kết quả: 7/9 có mục, 1 nói một bộ phận, 5 có
  bảng, 2 có tài sản thuần theo mảng, 0 tính được LNTT trên tài sản thuần (dòng lợi nhuận theo mảng OCR lệch hoặc kỳ không rõ).
- Thử 3 bản OCR thật: 2 bản một bộ phận nhận đúng câu; bản có bảng nhận 4 bảng cộng khớp, 4 dòng OCR lệch bị loại (một dòng lệch 20 đồng).

## Bảng hai cột theo khu vực (chủ sở hữu yêu cầu, 21/12/2026)
- Trong mục thuyết minh, dòng "Năm nay Năm trước" (có cả hai kỳ) mở bảng hai cột không có cột Tổng: mỗi khối là một dòng tiêu đề ("Doanh thu vận
  tải"), các dòng hai số và một dòng tổng không nhãn (hoặc "Tổng …"). Mỗi năm nhận số riêng khi các dòng cộng đúng dòng tổng của năm đó, không thì
  năm đó để trống và vào `khong_khop`. Ô OCR hỏng (chữ số lẫn chữ, "S.124.8901.371") trước một số làm ô năm nay trống. Kết quả `bang_hai_ky`: tỷ trọng
  từng dòng, % thay đổi khi cả hai năm khớp. Bảng dừng ở tiêu đề cột có Tổng, dòng kỳ khác hoặc hết mục.
- Thử: bản mẫu có bảng khu vực ra 4 khối (1 khối chỉ năm trước vì ô năm nay OCR hỏng); 17 bản trong kho chưa bản nào có dạng này, bộ đọc thêm 2 dòng
  không khớp trên cả kho.

## Bước 3 (21/12/2026)
Chủ sở hữu chọn "Chờ kho đọc xong": trên 9 bản chưa bản nào tính được LNTT trên tài sản thuần, nên đếm lại khi kho đã đọc hết các mã rồi mới chọn ngưỡng.

Đếm lại 22/12/2026 (38 bản, còn 21 chờ đọc): 29 có mục, 8 nói một bộ phận, 13 có bảng, 4 có tài sản thuần theo mảng, 0 tính được. Hai bản không
rõ kỳ, hai bản OCR lệch dòng lợi nhuận. Chủ sở hữu chọn "Sửa nhận kỳ rồi đếm": bảng không có dòng kỳ ở trên lấy kỳ mà chính các dòng tài sản, nợ
phải trả ghi ("Tổng tài sản tại ngày cuối năm", "… tại ngày 31 tháng 12 năm 2025"), chỉ khi mọi dòng đó cùng ghi một kỳ; không dòng nào ghi kỳ
thì vẫn để trống (một bản chỉ có ngày trong chú thích cuối trang, không nhận), chữ OCR hỏng ("Năm202s") không sửa thành năm. Sau sửa: 1 bản tính
được (2 mảng). Ngưỡng chọn khi kho đọc xong.

Đếm lại 25/12/2026 (kho đọc đủ 59 mã, BCTC năm gần nhất): 39 có mục, 11 nói một bộ phận, 20 có bảng cộng khớp, 6 có tài sản thuần theo mảng,
1 tính được (2 mảng). 5 mã có tài sản thuần mà không tính được: 3 bộ đọc không thấy dòng lợi nhuận theo mảng, 1 dòng lợi nhuận OCR lệch, 1 lệch kỳ
hoặc cột. 3 mã khác có lợi nhuận theo mảng nhưng không thấy dòng tài sản, nợ; chưa mở từng bản để biết công ty không trình bày hay bộ đọc bỏ sót.

**Chủ sở hữu quyết định dừng bước 3 (25/12/2026).** Một mã không đủ để chọn hay kiểm tra ngưỡng; sửa được cả hai mã lệch thì cũng chỉ 3/59. Không
có dấu hiệu nào trong Chất lượng báo cáo; bảng theo mảng, công cụ `bao_cao_bo_phan` và gợi ý Số liệu vận hành giữ nguyên. Có thể đếm lại khi kho có
BCTC năm 2026.

## Bước 4 đã làm (21/12/2026)
- `operating_suggestions` (`market/segments.py`), trả trong `GET /internal/segments/{mã}` là `goi_y_van_hanh` (không có trong công cụ MCP): mỗi bảng năm
  nay đã đọc được tên cột có dòng doanh thu cộng khớp thành nhóm "Doanh thu theo mảng" (theo năm, cột chồng, đơn vị của bảng), mỗi cột trừ Tổng là
  một dòng, kể cả cột loại trừ để tổng của nhóm đúng bằng cột Tổng; năm trước lấy từ bảng cùng tên cột. Nguồn: "BCTC năm …, thuyết minh Báo cáo bộ
  phận, trang …" kèm link. Tối đa 2 gợi ý; tên cột quá 40 ký tự, trùng hoặc hơn 12 dòng thì không gợi ý.
- Lợi nhuận theo mảng (chủ sở hữu yêu cầu, 21/12/2026): cùng bảng có dòng lợi nhuận cộng khớp thì gợi ý thêm một nhóm đặt tên theo loại dòng:
  "LNTT theo mảng", không có thì "Lợi nhuận bộ phận theo mảng", không có nữa thì "Lợi nhuận gộp theo mảng"; năm trước chỉ lấy dòng cùng loại, để một
  nhóm không trộn hai loại lợi nhuận. Tối đa 2 gợi ý cho mỗi loại (doanh thu, lợi nhuận).
- Cột chưa tách được tên (chủ sở hữu yêu cầu, 21/12/2026; trên 17 bản đã đọc, cả 4 bảng có dòng doanh thu hay lợi nhuận khớp đều thế): vẫn gợi ý,
  các dòng đánh số "Cột 1…" kèm tiêu đề cột nguyên văn (`can_dat_ten`, `tieu_de_cot`); chủ sở hữu đặt tên từng cột (ô nhập cạnh số năm gần nhất của cột)
  mới tạo được nhóm, số điền theo thứ tự cột. Năm trước của bảng không tên chỉ ghép khi cùng số cột và cùng tiêu đề cột (bỏ chữ ghi kỳ).
- Gợi ý từ bảng khu vực (chủ sở hữu yêu cầu, 21/12/2026): khối doanh thu hay lợi nhuận của `bang_hai_ky` (không gợi ý khối giá vốn) thành một nhóm
  tên là tiêu đề khối nguyên văn ("Doanh thu vận tải"; khối không tiêu đề lấy tên theo loại dòng như trên, trùng tên thì thêm ", trang …"), mỗi
  dòng của khối là một dòng của nhóm (tên đã đọc được nên không phải đặt), tổng của nhóm là dòng tổng; chỉ đưa năm nào cộng khớp, năm trước ghi
  "(năm trước)" trong nguồn. Cùng giới hạn tên dòng 40 ký tự, không trùng, tối đa 12 dòng và 2 gợi ý mỗi loại. Trên 17 bản trong kho: 0 gợi ý (chưa
  bản nào có dạng bảng này).
- Trang mã, Số liệu vận hành: khung gợi ý với nút Tạo nhóm; trong nhóm, nút "Điền năm … từ Báo cáo bộ phận" cho năm chưa lưu điền Kỳ, số và Nguồn vào
  biểu mẫu kèm lời nhắc so với bản gốc. Không lưu gì cho tới khi chủ sở hữu bấm Lưu kỳ.

## Kho toàn văn năm cũ (chủ sở hữu chọn, 23/12/2026)

Kho chỉ giữ BCTC năm gần nhất nên "Thuyết minh doanh thu tài chính từ kho toàn văn BCTC" (spec [2026-12-19-lai-ban-dau-tu-mot-lan-design.md](2026-12-19-lai-ban-dau-tu-mot-lan-design.md)) chỉ lấy lại được năm 2024–2025. Nay lượt 08:30 đọc thêm:

- Năm cần: các năm có thuyết minh doanh thu tài chính Vietcap bị loại (`notes_years_off`, khối `fin`) của mã đang theo dõi có năm kết thúc 31/12 (`market/fin_income_notes.wanted_years`).
- Mỗi tệp cho năm của nó và, qua cột năm trước, năm liền trước: chọn BCTC năm đó, không có thì BCTC năm sau; năm đã có trong kho (kể cả qua cột năm trước) không đọc lại.
- Nguồn tệp: kho Ý kiến kiểm toán (3 năm gần nhất), không có thì danh sách BCTC năm đã kiểm toán của mã trên CafeF (hợp nhất trước), hỏi lại sau 30 ngày.
- Đọc sau tệp năm gần nhất của mọi mã, cùng ngân sách 30 phút một ngày; lỗi thử ba ngày như tệp năm gần nhất. Tệp năm gần nhất vẫn là tệp đọc khi không nêu năm (Báo cáo bộ phận, ngày kết thúc năm).
- Số đo ngày 23/12/2026: 58 năm bị loại, 19 năm đã có trong kho; 8 năm lấy được tệp từ kho Ý kiến kiểm toán; 31 năm (chủ yếu 2018–2021) phải tìm trên danh sách CafeF.

## Không làm
Không suy ra bộ phận khi BCTC không trình bày, không sửa số OCR, không phân bổ phần "không phân bổ".

## Bổ sung 27/12/2026: mã đang nắm giữ đọc trước

- Chủ sở hữu duyệt 27/12/2026: Kho toàn văn BCTC đọc tệp năm gần nhất của mã đang nắm trước, rồi của các mã khác, sau đó mới tới các năm cũ (cũng mã đang
  nắm trước). Cách đọc sổ và ghi `held_first` như [Ý kiến kiểm toán](2026-12-13-y-kien-kiem-toan-design.md).
