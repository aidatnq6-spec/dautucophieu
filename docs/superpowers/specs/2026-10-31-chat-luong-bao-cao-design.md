# Chất lượng báo cáo: F-Score và dấu hiệu cần xem kỹ

Ngày: 31/10/2026 · Trạng thái: chủ sở hữu đã chọn làm cả ba phần (tải thêm số liệu, F-Score, dấu hiệu riêng lẻ)

## Mục tiêu

Với mỗi mã theo dõi phi tài chính, trang Định giá và hồ sơ mã cho thấy: điểm F-Score (Piotroski, 0–9) của năm tài chính gần nhất, từng tiêu chí đạt hay không, và vài dấu hiệu bất thường trong báo cáo kèm số thật. Đây là **dấu hiệu cần xem kỹ**, không phải kết luận gian lận, không phải khuyến nghị.

## Nguồn và giới hạn (kiểm tra 31/10/2026 với FPT)

- Vnstock 5.2 gói Cộng đồng: kết quả kinh doanh 20 dòng, bảng cân đối 21 dòng, lưu chuyển tiền tệ chỉ 7 dòng tổng (có lưu chuyển tiền thuần từ hoạt động kinh doanh, **không có khấu hao**), 8 năm.
- Vì thiếu khấu hao, **không tính M-Score (Beneish) 8 biến**; không dùng biến thể tự chế. Ngưỡng trung bình của nghiên cứu Beneish chưa kiểm chứng được nên không dùng.
- Sự kiện phát hành cổ phiếu có tên loại: "Cổ phiếu thưởng", "Trả Cổ tức bằng Cổ phiếu" (không huy động vốn); "Quyền mua CP cho Cổ đông hiện hữu", "Phát hành riêng lẻ", "Phát hành cho CBCNV" (huy động/pha loãng).

## Số liệu tải thêm

Mỗi mã lưu thêm theo năm (`annual`): doanh thu thuần, lãi gộp, chi phí bán hàng, chi phí quản lý, lợi nhuận sau thuế (hợp nhất), tổng tài sản, tài sản ngắn hạn, nợ ngắn hạn, nợ dài hạn, phải thu ngắn hạn, lưu chuyển tiền thuần từ hoạt động kinh doanh; và các đợt phát hành cổ phiếu theo loại. Thêm một lượt gọi lưu chuyển tiền tệ mỗi mã.

Cập nhật dày hơn trong các tháng có hạn nộp báo cáo (1, 2, 4, 5, 7, 8, 10, 11): mã quá 3 ngày thì làm mới, tối đa 17 mã mỗi tối (đủ 50 mã trong 3 ngày); các tháng khác giữ 7 ngày, 8 mã. Khi quý mới nhất của một mã đổi, ghi ngày phát hiện; trang Định giá gắn nhãn "Quý mới" trong 7 ngày.

## F-Score

Năm Y = năm tài chính gần nhất có đủ số liệu; so với Y−1 (và Y−2 cho tài sản đầu kỳ):

1. ROA > 0 (lợi nhuận Y / tổng tài sản đầu kỳ)
2. Dòng tiền kinh doanh > 0
3. ROA tăng so với năm trước
4. Dòng tiền kinh doanh > lợi nhuận
5. Nợ dài hạn / tổng tài sản giảm (nguồn chỉ có tổng nợ dài hạn, không tách vay)
6. Tài sản ngắn hạn / nợ ngắn hạn tăng
7. Không phát hành cổ phiếu huy động vốn trong năm Y (thưởng, cổ tức bằng cổ phiếu không tính; ESOP tính)
8. Biên lãi gộp tăng
9. Vòng quay tài sản (doanh thu / tài sản đầu kỳ) tăng

Thiếu số cho tiêu chí nào thì tiêu chí đó "không đánh giá được"; điểm ghi "x/n tiêu chí đánh giá được". Cần ít nhất 7 tiêu chí mới xếp mức: 8–9 mạnh, 0–2 yếu, còn lại trung bình (mốc của Piotroski).

Không áp dụng cho ngân hàng, dịch vụ tài chính, bảo hiểm (cấu trúc báo cáo khác).

## Dấu hiệu cần xem kỹ (quy tắc của ứng dụng, không phải ngưỡng nghiên cứu)

- **Lãi nhưng dòng tiền kinh doanh âm:** ít nhất 2 trong 3 năm gần nhất.
- **Phải thu tăng nhanh hơn doanh thu:** năm gần nhất, tăng trưởng phải thu cao hơn tăng trưởng doanh thu từ 20 điểm % trở lên.
- **Lợi nhuận dồn tích lớn:** tổng (lợi nhuận − dòng tiền kinh doanh) 3 năm gần nhất lớn hơn 10% tổng tài sản cuối kỳ.
- **Lợi nhuận phụ thuộc thu nhập tài chính** (chủ sở hữu đồng ý 15/11/2026): lãi tài chính ròng (doanh thu tài chính − chi phí tài chính) năm gần nhất từ 30% lợi nhuận trước thuế. Năm lỗ trước thuế thì không đánh giá.
- **Phải thu khác lớn** (chủ sở hữu đồng ý 15/11/2026): phải thu khác (ngắn hạn + dài hạn) năm gần nhất đạt một trong hai điều kiện dưới đây. Từ ngày 16/11/2026, phép tính cộng thêm phải thu về cho vay của cả hai năm đem so. Đính chính 29/12/2026: từ năm 2026, Thông tư 99 bỏ chỉ tiêu cho vay, nhưng khoản cho vay nằm trong **đầu tư nắm giữ đến ngày đáo hạn**, không phải phải thu khác (thuyết minh FPT, MWG, DXG, NVL, KBC năm 2026), và VNDirect trả 0 cho dòng cho vay. Vì vậy khi năm gần nhất từ 2026 không có dòng cho vay: chỉ so phải thu khác với phải thu khác ở cả hai năm; bật thì vẫn là bật; không bật mà năm trước có khoản cho vay, và phải thu khác cộng khoản đó đạt 10% tổng tài sản của năm trước hoặc năm này, thì **chưa đánh giá được**, không báo tắt.
  - từ 10% tổng tài sản;
  - gấp đôi năm trước, khi năm trước đã từ 1% tổng tài sản.
- **Thu nhập tài chính chưa thu được tiền**, tức "lợi nhuận giấy" (chủ sở hữu đồng ý 16/11/2026): bật khi cả hai điều kiện dưới đây cùng đúng ở năm gần nhất.
  - Tiền thu lãi cho vay, cổ tức và lợi nhuận được chia trên báo cáo lưu chuyển tiền tệ (mã dòng VNDirect 32700) dưới 50% doanh thu tài chính.
  - Doanh thu tài chính từ 10% lợi nhuận trước thuế, hoặc doanh nghiệp lỗ.

  Doanh thu tài chính còn gồm lãi tỷ giá và lãi bán khoản đầu tư, mà tiền của các khoản này nằm ở dòng khác, nên dấu hiệu nhắc đọc thuyết minh.
- **Trả trước người bán lớn** (chủ sở hữu đồng ý 16/11/2026): trả trước cho người bán ngắn hạn năm gần nhất đạt một trong hai điều kiện:
  - từ 10% tổng tài sản;
  - gấp đôi năm trước, khi năm trước đã từ 1% tổng tài sản.

  Khoản này được thu hồi bằng hàng hóa hoặc dịch vụ, không thu hồi bằng tiền.

- **XDCB dở dang phình kéo dài** và **XDCB dở dang vừa kết chuyển** (chủ sở hữu duyệt 25/11/2026): xem [Hai dấu hiệu XDCB dở dang](2026-11-25-tin-hieu-xdcb-design.md).

Mỗi dấu hiệu hiện số thật của các năm liên quan. Không gộp thành một điểm.

## Giao diện

- Bảng Định giá: cột "F-Score" (ví dụ "7/9", nhãn mạnh/trung bình/yếu, hoặc "—" kèm lý do); nhãn "Quý mới".
- Chi tiết mã (Định giá và hồ sơ mã): mục "Chất lượng báo cáo" liệt kê 9 tiêu chí với số liệu, và các dấu hiệu cần xem kỹ.

## Ngân hàng, chứng khoán, bảo hiểm: Điểm sức khỏe (bổ sung 31/10/2026)

F-Score không hợp với cấu trúc báo cáo của ba nhóm này, và báo cáo miễn phí của Vnstock thiếu nợ xấu, dự phòng, tỷ lệ kết hợp. Dùng chỉ số ngành theo quý từ API công khai của VNDirect (`v4/ratios`, robots.txt cho phép), một lượt gọi mỗi mã trong lịch chạy (`financial-ratios-sync`), lưu ở `data/financial-ratios/`.

So quý gần nhất có đủ số liệu với cùng quý năm trước (quý mới công bố dở thì dùng quý đủ gần nhất):

- Ngân hàng (7): ROAA dương; ROAA tăng; tỷ lệ nợ xấu giảm; tỷ lệ nợ quá hạn giảm; bao phủ nợ xấu tăng; NIM tăng; vốn chủ / tổng tài sản tăng.
- Chứng khoán (6): ROAA dương; ROAA tăng; biên lợi nhuận ròng tăng; vốn chủ / tổng tài sản tăng; cho vay / vốn chủ giảm; không phát hành cổ phiếu huy động vốn trong 12 tháng.
- Bảo hiểm (6): ROAA dương; ROAA tăng; tỷ lệ kết hợp giảm; biên lợi nhuận ròng tăng; vốn chủ / tổng tài sản tăng; không phát hành cổ phiếu huy động vốn trong 12 tháng.

Gọi là "Điểm sức khỏe", không phải F-Score; là bộ tiêu chí của ứng dụng. Theo yêu cầu của chủ sở hữu (31/10/2026), xếp mức bằng cách quy đổi mốc Piotroski theo số tiêu chí: cần ít nhất 7/9 số tiêu chí đánh giá được; mạnh khi trượt nhiều nhất 1 tiêu chí (6/7, 5/6); yếu khi đạt không quá 2/9 số tiêu chí (1/7, 1/6). Thiếu số thì tiêu chí "không đánh giá được". Cột trên bảng Định giá đổi tên thành "Chất lượng".

**Bổ sung 16/12/2026: Lợi nhuận quý đột biến** (`quarter_spike`, bước 3 Dồn tích; chủ sở hữu duyệt)
- Bật khi LNST công ty mẹ của quý mới nhất lớn hơn cả năm trước cộng lại (tổng 4 quý đã lưu của năm đó).
- Chi tiết ghi số lần so với năm trước, cùng thu nhập tài chính, lợi nhuận khác và LNTT của quý đó, để đối chiếu xem lãi đến từ hoạt động chính hay khoản một lần.
- Năm trước không lãi, hoặc chưa đủ 4 quý, thì không xét và ghi lý do.
- Như các dấu hiệu theo quý khác, chỉ áp dụng cho doanh nghiệp thường.
- Đếm ngày 16/12/2026: bật ở 2/42 doanh nghiệp thường (quý mới nhất bằng 1,72 và 1,97 lần cả năm trước).
- Dấu hiệu "hai quý trùng số" không làm: cặp quý ngân hàng tưởng trùng (1.346,7 tỷ) thực ra khác 9 triệu và khác 20/23 dòng; không mã nào có quý trùng thật.

**Bổ sung 18/12/2026: Nợ tài trợ chuỗi cung ứng ngoài dòng vay** (`supply_chain_debt`, bước 2 Khoanh vùng; CGBA buổi 5 mục 5.5; chủ sở hữu duyệt)
- Đọc BCTC mới nhất trong kho văn bản (`market/indirect_notes.supply_finance`, cùng lượt đọc với tranh chấp): bật khi một dòng nêu thư tín dụng (L/C) trả chậm, UPAS hay bao thanh toán và có số tiền trên cùng dòng. Câu chính sách không kèm số và chữ OCR nhiễu chỉ chứa mấy chữ cái đó (như "AUPASZ") không tính.
- Trích nguyên văn tối đa 3 dòng kèm văn bản và trang; không cộng vào D của WACC hay nợ ròng, vì số đọc bằng OCR có thể sai.
- Chưa có BCTC trong kho thì không đánh giá được; nơi không đọc văn bản (bản tin quý) thì không có dấu hiệu này.
- Đếm 18/12/2026: bật ở 3/42 doanh nghiệp thường (phải trả bao thanh toán nhà cung cấp, thư tín dụng trả chậm, hàng trăm tỷ đồng nằm ở phải trả khác).

## Theo năm tài chính (chủ sở hữu, 23/12/2026)
- Doanh nghiệp (không phải ngân hàng, chứng khoán, bảo hiểm) có năm tài chính kết thúc cuối quý khác 31/12 (đọc từ trang BCTC đã lưu,
  `fiscal_year_end`) được đánh giá trên năm tài chính của chính nó: các quý được đặt lại theo năm tài chính (SBT kết thúc 30/06: Q3/2024 là
  quý 1 của năm 2025, Q2/2025 là quý 4), năm dựng từ 4 quý như Chế độ Năm tài chính, F-Score, các dấu hiệu nhiều năm và các dấu hiệu đọc quý
  cuối năm chạy trên đó (quý cuối năm là quý chốt sổ, Q2 với SBT). Đợt phát hành xếp vào năm tài chính theo ngày.
- Lời giải thích: quý dạng Qn/năm đổi về quý dương lịch, "quý N" ghi "quý N NTC"; ghi_chu_nam_tai_chinh nói cách đọc. Ý kiến kiểm toán,
  soát xét, đối chiếu lợi nhuận và trình bày lại giữ số và năm của từng BCTC; đổi lãnh đạo, giao dịch nội bộ, ESOP, số bị sửa theo ngày như cũ.
- Dòng từ thuyết minh tự động (Vietcap: tăng TSCĐ, tiền mặt tại quỹ, lãi tiền gửi, cổ tức, lãi trái phiếu) xếp theo năm dương lịch nên không
  dùng cho năm tài chính: các dấu hiệu cần chúng để không đánh giá được.
- So 23/12/2026 trên 59 mã: chỉ 4 mã này đổi; F-Score sang năm tài chính gần nhất (2026), mỗi mã đổi 1–13 dấu hiệu.
- **Thuyết minh theo năm tài chính** (chủ sở hữu, 23/12/2026): năm của thuyết minh tự động (Vietcap) là năm dương lịch và không phải lúc nào
  cũng bằng tổng các quý của nó, nên với 4 mã này số thuyết minh dựng từ quý: số cơ bản giữ từng quý của thuyết minh khi khớp VNDirect cùng quý
  (`fundamentals_vndirect.checked_note_quarters`: tổng tiền bằng tiền và tương đương tiền thì giữ tiền mặt tại quỹ; tám phần doanh thu tài
  chính cộng đúng doanh thu tài chính thì giữ lãi tiền gửi, cho vay, cổ tức, lãi trái phiếu). Năm tài chính lấy tiền ở quý chốt sổ, lãi và cổ
  tức cộng 4 quý; thiếu một quý đã khớp thì để trống. Đếm 23/12/2026 từ 2022: tiền khớp 72/72 quý của 4 mã; doanh thu tài chính khớp 17/17,
  18/19, 13/17 và 0/19. Tiền mặt tại quỹ đánh giá lại được ở 4/4 mã, Lãi bán khoản đầu tư một lần lớn ở 2/4.
- Thiếu thì nói quý và lý do (chủ sở hữu, 23/12/2026): số cơ bản ghi thêm `notes_quarters_off` (quý thuyết minh bị bỏ, "lech" khi khác
  VNDirect cùng quý, "thieu" khi thiếu số); Tiền mặt tại quỹ và Lãi bán khoản đầu tư một lần lớn của 4 mã này ghi "không cộng được … từ thuyết
  minh (Vietcap): Q3/2025, Q4/2025 lệch doanh thu tài chính VNDirect cùng quý", các quý cùng lý do gom một cụm; quý không có trong thuyết minh
  ghi "thuyết minh chưa có quý này".
- **Kiểm thuyết minh năm** (chủ sở hữu, 23/12/2026): số năm của thuyết minh tự động chỉ được dùng khi khớp BCTC năm của VNDirect, như số quý:
  tiền mặt tại quỹ khi tổng tiền của thuyết minh bằng tiền và tương đương tiền; lãi tiền gửi, cho vay, cổ tức, lãi trái phiếu khi tám phần
  doanh thu tài chính cộng đúng doanh thu tài chính năm. Không khớp thì số cơ bản ghi hai số vào `notes_years_off`, lượt làm mới không giữ lại
  số cũ của năm đó, và Tiền mặt tại quỹ, Lãi bán khoản đầu tư một lần lớn ghi "thuyết minh (Vietcap) ghi … , BCTC năm VNDirect … (lệch …):
  không dùng thuyết minh năm này". Đo 23/12/2026 trên 38 mã kết thúc 31/12: số năm khớp VNDirect ở 293/304 năm (tiền) và 256/304 năm (doanh
  thu tài chính); số năm lệch tổng 4 quý của chính thuyết minh ở 104/216 năm lãi tiền gửi nhưng trung vị chỉ 2,6% (điều chỉnh khi kiểm toán),
  nên không dùng tổng quý để kiểm số năm. Sau khi áp dụng: Tiền mặt tại quỹ 4 mã thành chưa đánh giá; Lãi bán khoản đầu tư một lần lớn 7 mã
  (6 không bật, 1 đang bật).
