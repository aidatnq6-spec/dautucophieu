# Số lượng giao dịch nội bộ đọc từ văn bản HOSE

Chủ sở hữu duyệt ngày 26/11/2026 (cách B). Nhiều báo cáo giao dịch nội bộ trên VNDirect không có chiều mua bán và số lượng; số đó nằm trong văn bản PDF đính kèm tin HOSE. Ứng dụng tải văn bản, đọc chữ trên máy và chỉ nhận số khi phép cộng trừ trong chính văn bản khớp.

## Nguồn

- Tin HOSE: `doc_url` của báo cáo (`https://www.hsx.vn/vi/tin-tuc/<tên>/<mã tin>`), lấy từ v4/news của VNDirect như hiện nay. Chỉ hsx.vn; tin HNX không đọc.
- Danh sách tệp đính kèm: `https://api.hsx.vn/m/api/v1/1/mediafiles/1/<mã tin>?pageIndex=1&pageSize=100&year=0` (API mà trang hsx.vn tự gọi). Tệp: `https://staticfile.hsx.vn/<filePath bỏ "~/">`. robots.txt của hsx.vn cho phép mọi user agent.
- Văn bản thường là bản quét: chữ đọc bằng Tesseract trên máy (`insights/ocr.py`, tiếng Việt, 300 dpi). Không gửi gì cho AI hay dịch vụ ngoài.

## Văn bản nào được đọc

- Chỉ báo cáo đã thực hiện: tiêu đề bắt đầu bằng "Báo cáo" (kết quả giao dịch, thay đổi sở hữu của cổ đông lớn). "Thông báo giao dịch" là đăng ký, tức ý định, không đọc. Báo cáo công ty mua lại cổ phiếu (cổ phiếu quỹ, ESOP) không phải giao dịch cổ phiếu của người nội bộ, nên cũng không đọc (26/11/2026). Báo cáo giao dịch quyền mua cổ phiếu được đọc từ bộ đọc 9 (31/12/2026).
- Chỉ báo cáo mà VNDirect thiếu chiều hoặc số lượng, của các mã đang theo dõi, đã có trong `data/insider/<MÃ>.json`.
- Mỗi tin một tệp `data/insider-docs/<mã tin>.json`, đọc một lần (văn bản đã công bố không đổi). Lỗi tải thì lần sau đọc lại; đọc được mà không nhận số thì giữ kết quả, không đọc lại, trừ khi bộ đọc có phiên bản mới (`reader` trong tệp): mọi tin bộ đọc cũ đã đọc được đọc lại một lần, kể cả tin đã nhận số (phiên bản 3 tách chuyển nhượng, nên một tin bộ đọc cũ ghi là mua được sửa); lỗi tải thì giữ kết quả cũ.

## Khi nào nhận số (chủ sở hữu chọn: chỉ khi cộng trừ khớp)

- Mỗi tệp PDF phải có đủ ba số: nắm giữ trước giao dịch, số đã giao dịch, nắm giữ sau giao dịch (của người hay nhóm thực hiện giao dịch, không phải tổng gồm người có liên quan), và trước ± đã giao dịch = sau, đúng từng cổ phiếu.
- Số đã giao dịch nằm ở "Số lượng cổ phiếu đã giao dịch" (người nội bộ), "Số lượng cổ phiếu đã Mua/đã Bán" (tổ chức) hoặc "Số lượng cổ phiếu đã mua/bán" (nhóm cổ đông lớn). Số là số in kiểu Việt Nam có dấu chấm ngăn nghìn (hoặc dấu phẩy ngăn nghìn như một số văn bản in), hoặc 0; số có dấu % là tỷ lệ, không phải số cổ phiếu. Mẫu đầy đủ (Phụ lục XV, bổ sung 26/11/2026 sau lượt đọc đầu tiên): nhãn có thể ngắt xuống dòng, nhãn số đã giao dịch có thêm "/chứng chỉ quỹ/chứng quyền có bảo đảm" hoặc thiếu chữ "đã"; OCR đọc "giữ" thành "g1u" vẫn nhận; số tìm trong mục của nhãn, dừng ở nhãn "Số lượng…" kế tiếp, và không lấy dòng tổng gồm người có liên quan khi dòng của người thực hiện giao dịch để trống.
- Chiều: lấy loại đã nêu ("Loại giao dịch đã thực hiện" hay "đã Mua/đã Bán") và chiều đó phải khớp với trước → sau; không đọc được dòng loại thì lấy chiều từ trước → sau (phép cộng trừ vẫn phải khớp). Báo cáo cổ đông lớn lấy chiều từ trước → sau.
- Cho tặng (bổ sung 26/11/2026 sau khi đọc thử văn bản KDH): loại "Cho/tặng", "Được cho/tặng", "Tặng", "Được tặng" hoặc phương thức "do cho/tặng" ghi `Cho tặng` hay `Nhận tặng`; không cộng vào mua bán, chỉ đếm số báo cáo (`gift_reports`), nên điều kiện luận điểm "người nội bộ bán" không tính.
- Chuyển nhượng thỏa thuận (chủ sở hữu chọn 26/11/2026): loại đã thực hiện "Nhận chuyển nhượng" hoặc "Chuyển nhượng" (thỏa thuận giữa hai bên, chuyển quyền sở hữu qua VSDC) ghi `Nhận chuyển nhượng` hay `Chuyển nhượng`, chiều vẫn phải khớp với trước → sau; như cho tặng, không cộng vào mua bán, chỉ đếm số báo cáo (`transfer_reports`). Góp vốn bằng cổ phiếu vào công ty khác ("chuyển quyền sở hữu", "nhận chuyển quyền sở hữu") cũng ghi `Chuyển nhượng` hay `Nhận chuyển nhượng` (chủ sở hữu chọn 21/12/2026).
- Bảng của nhóm nhà đầu tư nước ngoài (bổ sung 26/11/2026): khi văn bản không có các mục trước, sau theo mẫu, đọc dòng "Tổng cả nhóm" trên dòng đó hoặc hai dòng sau (số có thể in liền không dấu ngăn nghìn, số giảm có dấu trừ); phải có đúng ba số (trước, sau, đã giao dịch, số giảm trong ngoặc) và cộng trừ khớp; ghi `rong`.
- Đã giao dịch 0 cổ phiếu (đăng ký mà không mua bán): để thiếu, lý do "không giao dịch cổ phiếu nào".
- Nhóm cổ đông lớn vừa mua vừa bán trong một văn bản (chủ sở hữu chọn): ghi số ròng của cả nhóm, kiểm trên tổng nhóm, đánh dấu `rong`.
- ESOP (chủ sở hữu chọn): báo cáo có "ESOP" trong tiêu đề hoặc phương thức "mua trực tiếp từ tổ chức phát hành" có loại `ESOP`; không cộng vào số mua 12 tháng mà đếm riêng.
- Một tin có nhiều tệp (mỗi người một tệp): mọi tệp phải nhận được; số lượng là tổng các tệp cùng loại (khác loại: xem mục Tin có nhiều loại giao dịch). Một tệp không nhận được thì cả tin vẫn thiếu.
- Không nhận thì ghi lý do: "không có tệp đính kèm", "không đọc được chữ", "thiếu số trước, đã giao dịch hoặc sau", "cộng trừ không khớp", "chiều không khớp". (Lý do "các tệp khác loại" bỏ từ 28/12/2026, xem mục Tin có nhiều loại giao dịch.)

## Dùng ở đâu

- `insider_deals` điền `kind` và `shares` cho báo cáo VNDirect thiếu, từ các văn bản đã nhận, kèm `tu_van_ban` = {trước, sau, số tệp, ròng hay không, lúc đọc}; số VNDirect có sẵn không bao giờ bị thay. Trang mã, cảnh báo giao dịch nội bộ (nhận diện theo ngày và tiêu đề nên không gửi lại tin cũ), điều kiện luận điểm "Người nội bộ hoặc cổ đông lớn bán", bản tin tuần và `giao_dich_noi_bo` cùng thấy số đó.
- Tổng 12 tháng thêm `esop`, `esop_reports`, `gift_reports` và `transfer_reports`. Báo cáo cùng ngày, cùng loại và đúng cùng số cổ phiếu chỉ tính một lần (một giao dịch có trong cả báo cáo cổ đông lớn và báo cáo nhóm; chủ sở hữu chọn 26/11/2026), đếm ở `merged_reports`; bảng vẫn hiện đủ từng báo cáo.
- Trang mã: loại "ESOP", số đọc từ văn bản có ghi chú "đọc từ văn bản HOSE, đã kiểm trước ± giao dịch = sau".
- `giao_dich_noi_bo`: báo cáo còn thiếu vẫn có `thieu_so_luong` và `van_ban`; báo cáo đã điền có `tu_van_ban`.

## Lịch

- Lượt 20:00 chạy `insider-docs-sync`: tối đa 30 tin mỗi tối, mới trước; nghỉ 1 giây giữa các lần gọi; tệp trên 15 MB hoặc tin trên 8 tệp thì bỏ, ghi lý do.

## Cách đọc thứ hai (bộ đọc 6, chủ sở hữu yêu cầu 28/12/2026)

- Rà 78 văn bản bộ đọc 5 không nhận: 25 văn bản đăng ký mà không giao dịch cổ phiếu nào (bỏ qua là đúng); phần lớn số còn lại do OCR làm hỏng nhãn tiếng Việt hoặc tách
  số ("327 708"), trong khi nửa tiếng Anh của cùng mục còn đọc được.
- Chỉ chạy khi cách đọc đầu thiếu số hoặc cộng trừ lệch. Gom mọi số ở các mục trước, đã giao dịch, sau của cả hai thứ tiếng, và chỉ nhận khi **đúng một** bộ ba khớp từng
  cổ phiếu; nhiều bộ cùng khớp thì loại ("nhiều bộ số cùng khớp").
- Số đăng ký không bao giờ được dùng thay số đã giao dịch. Tổng gồm người có liên quan không được dùng, dù người giao dịch để trống số của mình.
- Mẫu có hỏi loại giao dịch thì phải đọc được loại (tiếng Việt hoặc tiếng Anh) và khớp chiều; không đọc được thì loại ("không đọc được loại giao dịch"). Mẫu cổ đông lớn
  không hỏi loại: lấy chiều từ trước → sau như cũ.
- Tin bộ đọc 5 đã nhận hoặc đã ghi "không giao dịch cổ phiếu nào" giữ nguyên, không đọc lại; tin còn lại đọc lại một lần.

## Tin có nhiều loại giao dịch (chủ sở hữu chọn 28/12/2026)

- Một tin có người mua, người bán (hoặc ESOP, cho tặng, chuyển nhượng) được tách mỗi loại một dòng, cùng ngày và tiêu đề; các tệp cùng loại cộng lại. Tổng 12 tháng, cảnh báo
  Telegram và điều kiện luận điểm tính từng dòng như một báo cáo.
- Mọi tệp vẫn phải tự khớp số; một tệp không nhận được thì cả tin vẫn thiếu. VNDirect đã ghi loại thì giữ nguyên dòng của VNDirect, không tách.
- Lưu ở `result.parts` của `data/insider-docs/<mã tin>.json`; `tu_van_ban` của dòng tách có `tach`. Tin từng bị loại vì "các tệp khác loại" được đọc lại một lần.

## Bộ đọc 7 (chủ sở hữu duyệt 31/12/2026)

- Rà 62 tin bộ đọc 6 trở về trước không lấy được số: 2 tin không có tệp, 11 tin bộ đọc 6 tự nhận được khi đọc lại, 49 tin còn lỗi. Bộ đọc 7 xử lý 13 tin: 10 tin có đủ
  ba số cộng khớp nhưng nhãn viết khác mẫu hoặc OCR sai ("cổ phiếu giữ sau khi", "giaon-dịch", "đo giao dịch"), 3 tin không giao dịch.
- Loại giao dịch bị ngắt dòng ("Nhận chuyển / nhượng") vẫn được đọc, không còn bị lấy theo chiều thành "Mua". Văn bản mất hết chữ tiếng Việt thì đọc loại ở nửa tiếng Anh
  ("to be transferred"); có hỏi loại mà không đọc được thì vẫn loại.
- "Không giao dịch cổ phiếu nào" chỉ ghi khi số trước bằng số sau (hoặc không đọc được số sau mà số đã giao dịch là 0), kể cả khi văn bản ghi bằng chữ ("Không", "Không phát
  sinh"). Số 0 mà số trước khác số sau thì là "cộng trừ không khớp", trừ khi dòng loại cũng ghi "Không thực hiện" (số nắm giữ tăng vì cổ tức bằng cổ phiếu).
- Tin nhiều tệp: tệp của người không giao dịch được bỏ qua, đếm ở `untraded`; số của những người còn lại vẫn được nhận. Cả tin chỉ ghi "không giao dịch cổ phiếu nào" khi mọi
  tệp đều vậy (trước đây chỉ cần tệp đầu tiên).
- Mọi tin bị loại, kể cả tin "không giao dịch cổ phiếu nào", được đọc lại một lần; tin bộ đọc 5 trở lên đã nhận giữ nguyên.
- Chưa làm: bảng nhiều người hoặc nhóm quỹ (10 tin). Vẫn loại: người giao dịch để trống số của mình (4 tin, dù tổng có người liên
  quan khớp), chỉ ghi tỷ lệ, số lệch vì cổ tức, OCR sai chữ số (17 tin).

## Quyền mua cổ phiếu và ESOP (bộ đọc 8, chủ sở hữu duyệt 31/12/2026)

- Mẫu "kết quả giao dịch quyền mua cổ phiếu" (5 tin SHB, NLG): số trước, số quyền đã thực hiện và số sau có nhãn riêng. Khối lượng là số cổ phiếu mua được: mẫu của cổ đông
  hiện hữu lấy "được mua N cổ phiếu mới" (kể cả phần quyền nhận chuyển nhượng), không lấy số quyền. Chỉ nhận khi số trước + số mua = số sau.
- Báo cáo ESOP ghi số cổ phiếu "dự kiến nắm giữ" sau khi mua. Số đó chỉ dùng để thử phép cộng (chắc rằng chữ số đọc đúng), không coi là số nắm giữ: `sau` để trống,
  `du_kien: true`, `sau_du_kien` giữ số dự kiến. Khi văn bản nói số dự kiến "bao gồm" các lần mua khác thì phải cộng đủ mọi lần được nêu mới nhận.
- Loại mới "Thực hiện quyền mua" đếm riêng trong tổng 12 tháng (`rights`, `rights_reports`), không cộng vào mua, như ESOP; cảnh báo Telegram và điều kiện luận điểm không đổi.
- Quy tắc tính một lần (cùng ngày, cùng loại, cùng số) không áp dụng cho hai tin ESOP hay Thực hiện quyền mua có số nắm giữ trước khác nhau: đó là hai người (SHB
  07/05/2026, mỗi người 15.000). Không biết số trước thì vẫn tính một lần; mua, bán giữ như cũ.

## Tin có tiêu đề quyền mua và bán quyền mua (bộ đọc 9, chủ sở hữu duyệt 31/12/2026)

- Loại mới "Bán quyền mua" (gồm chuyển nhượng quyền): người bán vẫn giữ nguyên số cổ phiếu, khối lượng là **số quyền**. Đếm riêng ở `rights_sold`, `rights_sold_reports`;
  không cộng vào "đã bán", không làm gãy điều kiện luận điểm "nội bộ bán", không tính vào Bán ra quanh đợt ESOP. Telegram và bản tin tuần vẫn nhắc, ghi "quyền" thay "cp".
- VNDirect ghi "Bán", "Đăng kí bán" cho cả bán quyền mua (đã đọc 4 bản gốc: SHB 29/04/2026, HCM 22/08/2025 và 08/09/2025). Dưới tiêu đề có "quyền mua", hai loại đó được hiểu là
  "Bán quyền mua", "Đăng kí bán quyền mua" lúc đọc; tệp `data/insider/` giữ nguyên như nguồn. "Chứng quyền mua" không thuộc loại này.
- "Mua" của VNDirect dưới tiêu đề quyền mua là "Thực hiện quyền mua" (hoặc "ESOP" khi tiêu đề có ESOP), đếm riêng, không cộng vào "đã mua" (chủ sở hữu duyệt 31/12/2026);
  "Đăng kí mua" giữ nguyên. Đã đọc 32 trong 42 bản gốc: 31 tin VNDirect ghi đúng số cổ phiếu, 1 tin ghi số quyền (IJC 28/03/2024: 125.318.283 quyền, 62.659.141 cổ phiếu);
  số của VNDirect vẫn không bị thay. Telegram và bản tin tuần ghi loại "Thực hiện quyền mua", "Mua ESOP" kèm số cổ phiếu, kể cả tin đọc từ văn bản.
- Báo cáo có tiêu đề quyền mua (39 tin MBB, SSI, SHB, HCM, NLG) được đọc theo cách ghi của từng công ty:
  - Thực hiện quyền mua: khối lượng là số cổ phiếu mới văn bản nêu ("tương đương ... cổ phiếu", "được mua ... cổ phiếu mới"); văn bản chỉ ghi số quyền thì tính bằng chính tỷ lệ
    ghi trong văn bản (100 quyền được mua 10 cổ phiếu mới), bỏ phần lẻ. Chỉ nhận khi số trước + số mới (và các lần mua khác được nêu) = số sau, đúng từng cổ phiếu.
  - Bán quyền mua: phải đọc được loại là bán hoặc chuyển nhượng, số cổ phiếu trước và sau không đổi, và số quyền bán bằng số quyền đang có (hoặc trừ ra đúng số quyền còn lại).
  - Số sau có chữ "dự kiến" hoặc "expected" chỉ là số dự kiến, như mục trên.
  - Người vừa thực hiện vừa chuyển nhượng quyền trong một văn bản: ghi phần thực hiện; phần quyền chuyển nhượng xem ở văn bản.
- Lớp chữ trong PDF mất dấu tiếng Việt (dưới 5% chữ cái có dấu) mà không lấy được số thì nhận dạng lại từ ảnh trang, trên máy; vẫn chỉ nhận khi cộng khớp.

## Đăng ký nhưng không giao dịch (chủ sở hữu duyệt 31/12/2026)

- Báo cáo mà VNDirect không ghi loại lẫn số, còn văn bản (bộ đọc 7 trở lên) ghi không giao dịch cổ phiếu nào, có `khong_giao_dich: true`; `kind` và `shares` vẫn trống.
  Kết quả của bộ đọc cũ chưa được dùng vì chỉ xét tệp đầu tiên của tin và có khi nhặt một số 0 lạc do OCR (đối chiếu 283 tin ngày 31/12/2026: 3 tin sai, trong đó
  tin SBT 05/05/2026 thật ra bán 28.127.158 cổ phiếu; 242 tin đã nhận đều ra đúng như cũ); tin đó hiện đúng sau khi được đọc lại. VNDirect có ghi loại thì để nguyên như thiếu số.
- Trang mã ghi loại "Đăng ký, không giao dịch". Tổng 12 tháng đếm ở `untraded_reports`, không còn nằm trong `without_volume`.
- `giao_dich_noi_bo` trả `khong_giao_dich` kèm `van_ban`, không có `thieu_so_luong`. Cảnh báo Telegram và điều kiện luận điểm không đổi.

## ESOP do VNDirect ghi "Mua" (chủ sở hữu duyệt 31/12/2026)

- Tin VNDirect ghi "Mua" có "ESOP" trong tiêu đề ("giao dịch cổ phiếu ESOP", "giao dịch mua ESOP") có loại `ESOP`, đếm riêng, không cộng vào "đã mua"; hiểu lúc đọc, tệp
  `data/insider/` giữ nguyên. "Mua lại cổ phiếu ESOP" là công ty mua lại từ nhân viên nên không thuộc loại này. "Bán", "Đăng kí mua" giữ nguyên.
- 59 mã ngày 31/12/2026: tổng "đã mua" 12 tháng giảm ở SHB (6.128.900 còn 4.000.000), HCM (4.800.000 còn 1.600.000), REE (302.000 còn 267.000), KDH (35.349.900 còn 35.313.900);
  phần giảm chuyển đúng sang ESOP.

## Công ty mua lại cổ phiếu; hai người cùng số (chủ sở hữu duyệt 31/12/2026)

- Tin VNDirect ghi "Mua" có "mua lại cổ phiếu" trong tiêu đề và không nêu người nội bộ (cổ phiếu quỹ, ESOP của nhân viên nghỉ việc) có loại "Công ty mua lại", đếm riêng ở `buyback`,
  `buyback_reports`, không cộng vào "đã mua". 12 tháng đến 31/12/2026: KDC 13.461.016, CMG 9.000.
- Hai tin ESOP, Thực hiện quyền mua hoặc Bán quyền mua cùng ngày, cùng số là hai người khi số nắm giữ trước khác nhau **hoặc tên người nội bộ trong tiêu đề khác nhau** (so không dấu); không biết
  cả hai thì vẫn tính một lần. Mua, bán giữ quy tắc tính một lần như cũ. REE 19/08/2026: hai người, mỗi người 30.000.
