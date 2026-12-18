# Chuỗi định giá theo tuần: P/E 4 quý gần nhất và P/B (07/11/2026)

Bước 1 của nhóm "dải phân vị định giá": nền dữ liệu cho dải phân vị P/B, P/E (bước 2), giá giả định (bước 3) và mốc giá quá khứ
(bước 4). Bước này chưa có giao diện. Chỉ dùng báo cáo tài chính công khai và giá ngày; không đọc danh mục, không gửi gì cho AI.

## Giới hạn nguồn (đã kiểm 07/11/2026)
- Vnstock 5.2 gói Cộng đồng trả **8 kỳ gần nhất** cho mỗi loại kỳ: thư viện cảnh báo "chỉ gồm 8 kỳ báo cáo gần nhất". Quý chỉ có từ
  2024-Q4; năm có từ 2018. Nguồn KBS chỉ trả 4 quý.
- Vì vậy chủ sở hữu chọn **ghép số năm với số quý**: mỗi tuần dùng số mới nhất ứng dụng có, và ghi rõ cơ sở.
- Đồng bộ báo cáo (`fundamentals-sync`) từ nay **giữ các kỳ đã lưu** khi nguồn không trả về nữa; kỳ nguồn trả lại thì thay bằng số mới.
  Dữ liệu quý sẽ dài dần theo thời gian, không cần đổi gói.

## Quy tắc "đã công bố từ ngày nào"
- Năm Y: từ 01/4 năm Y+1, như biểu đồ theo tháng đang dùng.
- Quý: 45 ngày sau ngày kết thúc quý. Đây là hạn muộn nhất theo Thông tư 96/2020/TT-BTC Điều 14: báo cáo quý 20 ngày, bản soát xét
  không quá 45 ngày. Căn cứ và mức kiểm chứng ghi ở [market-rules.md](../../decisions/market-rules.md).
- Gói Cộng đồng không có ngày công bố thật. Lấy hạn muộn nhất để tuần nào cũng chỉ dùng số đã ra.

## Chuỗi theo tuần
Mỗi tuần lấy giá đóng cửa cuối tuần (giá điều chỉnh) × số cổ phiếu hiện tại, cùng cơ sở với biểu đồ theo tháng. Giá bằng 0 thì bỏ.
- **P/E**: cơ sở "4 quý" khi đủ 4 quý liền nhau đến quý mới nhất đã công bố. Thiếu quý thì dùng báo cáo năm mới nhất đã công bố (cơ sở
  "năm") và liệt kê các quý thiếu của cửa sổ đó. Nếu quý mới nhất là quý 4 của chính năm báo cáo thì hai cách cùng 12 tháng, không ghi thiếu.
  Lỗ hoặc bằng 0 thì không có P/E, nhưng vẫn ghi mẫu số.
- **P/B**: VCSH cuối quý mới nhất đã công bố (cơ sở "quý"). Thiếu thì dùng VCSH cuối năm mới nhất đã công bố (cơ sở "năm") và ghi quý thiếu.
- Tuần không có cả hai thì không có điểm. Không nội suy, không ước lượng.
- Mỗi điểm: ngày, giá, giá trị, cơ sở, kỳ dùng, mẫu số, các quý thiếu. Kết quả có thêm danh sách tất cả quý thiếu.

## API
`GET /internal/fairvalue/weekly/{mã}`: chỉ mã trong danh sách theo dõi (mã khác trả 404). Không có báo cáo thì trả lý do "Chưa có báo cáo
tài chính"; không có giá thì trả "Chưa có lịch sử giá".

## Ngoài phạm vi
Phân vị, z, độ lệch và giao diện (bước 2); giá giả định (bước 3); mốc giá quá khứ (bước 4). Chỉ số VN-Index/VN30 đã có chuỗi ngày riêng.

## Số quý VNDirect (07/11/2026, chủ sở hữu đồng ý)
- Mã đã có báo cáo VNDirect ([Bảng số tài chính](2026-11-07-bang-so-tai-chinh-design.md)) dùng **LNST công ty mẹ và vốn chủ công ty mẹ** (vốn chủ
  − lợi ích cổ đông không kiểm soát; trước 2015 phần này nằm ngoài vốn chủ) theo quý từ 2010–2015 và theo năm của VNDirect. Mã chưa có thì vẫn
  dùng Vnstock như trên. Số cổ phiếu hiện tại vẫn lấy theo định giá tham khảo. Kết quả ghi `source` (`vndirect` hoặc `vnstock`).
- **Ngày công bố**: một kỳ tính là đã công bố từ ngày VNDirect đưa số lên (`createdDate`) khi ngày đó sau ngày hết kỳ và trong vòng 120 ngày;
  nếu không (VNDirect nạp số cũ ngày 01/12/2019) thì giữ quy tắc 45 ngày / 1-4. Ngày VNDirect muộn hơn quy tắc cũng được giữ, để báo cáo nộp
  muộn không bị dùng sớm. Số năm VNDirect thường có từ cuối tháng 1 (trước kiểm toán) và có thể được sửa sau; chấp nhận, đã ghi.
- HPG: P/E theo 4 quý thật cho 813/813 tuần từ 05/2010 (trước: 51/394 tuần từ 04/2019), không còn quý thiếu; Q3/2026 được dùng từ 29/10/2026.
- Dải phân vị, giá giả định, mốc giá quá khứ dùng chuỗi này nên đổi theo; khung "Toàn bộ" giờ dài hơn (HPG từ 2010).

## Mọi số định giá dùng chung số VNDirect (07/11/2026, chủ sở hữu đồng ý)
- **Biểu đồ P/E, P/B theo tháng** (trung vị ± độ lệch chuẩn) tính như chuỗi tuần, với giá cuối tháng: 4 quý thật (thiếu quý thì báo cáo năm), vốn
  chủ cuối kỳ, ngày công bố VNDirect; mỗi điểm ghi "4 quý đến Qn/năm", "vốn chủ cuối Qn/năm" hoặc "số liệu năm". Trước: chỉ số năm Vnstock với
  quy tắc 1/4. Dải ± độ lệch chuẩn của Định giá dự phóng lấy từ biểu đồ này nên đổi theo.
- **Định giá tham khảo** (P/E, P/B lịch sử, P/B hợp lý theo ROE, P/E bình quân…), **mức nền của Định giá dự phóng** và **Thông tin nhanh** của hồ
  sơ mã dùng `merged_fundamentals`: hồ sơ Vnstock với LNST và vốn chủ công ty mẹ theo năm, quý của VNDirect; giữ EPS Vnstock cùng năm (để suy ra số
  cổ phiếu), cổ tức, phát hành, cổ phiếu niêm yết, các dòng chất lượng báo cáo. Mã chưa có số VNDirect: Vnstock như cũ.
- HPG: P/E và P/B lịch sử theo năm có 16 năm thay 8; ROE 20,0 % (vốn chủ công ty mẹ) thay 19,8 %; EPS 4 quý không đổi.
- **Độ dài lịch sử** (chủ sở hữu quyết 07/11/2026 sau khi chạy thử dữ liệu thật): các phương án theo lịch sử (P/E, P/B lịch sử, P/E trên lợi nhuận bình
  quân) dùng **toàn bộ** các năm VNDirect có (từ 2010), không cắt 8 hay 10 năm. Hệ quả đã chấp nhận: 12/50 mã đổi nhận định so với khi chỉ có 8 năm
  Vnstock (FPT: giá hợp lý 55.334 → 34.477 vì P/E 2010–2016 chỉ 4–9x; DCM: lợi nhuận bình quân 11 năm). Năm đổi năm tài chính (SBT 2023: hai báo
  cáo "năm") bị để trống vì nguồn ghi hai số.

- **Ngân hàng theo số công ty mẹ** (chủ sở hữu duyệt 18/12/2026): ngân hàng không có Bảng số tài chính (`data/statements`) nên chuỗi tuần, biểu
  đồ dải và Giá hợp lý trước đây dùng vốn chủ gồm cả cổ đông thiểu số (MBB: P/B 1,00 ở biểu đồ, 1,17 ở bảng Định giá vốn trừ thiểu số). Nay ngân
  hàng lấy lợi nhuận công ty mẹ và vốn chủ trừ cổ đông thiểu số từ báo cáo VNDirect đã lưu (`data/statements-financial`, `kind` = `bank`), cùng
  ngày công bố như doanh nghiệp thường; báo cáo ngân hàng chưa có số năm (mới niêm yết) thì giữ kho cũ vì định giá tham khảo tính theo năm. Công
  ty chứng khoán và bảo hiểm giữ kho cũ. Đo 18/12/2026: không mã nào đổi kết luận; giá hợp lý của 3
  ngân hàng đổi −0,1%, +1,8%, +2,2%.
