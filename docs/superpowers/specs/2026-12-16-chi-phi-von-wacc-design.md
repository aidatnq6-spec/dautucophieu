# Chi phí vốn bình quân (WACC) trên trang mã

Ngày: 16/12/2026. Nguồn: CGBA, Module 3, bài 3.2 (Chi phí vốn bình quân, Chi phí vốn vay và vốn chủ, Tính Beta). Các lựa chọn do chủ sở hữu đưa ra ngày 16/12/2026.

## Công thức

Theo bài:

- WACC = D/(D+E) × Kd × (1 − T) + E/(D+E) × Ke
- Ke = Rf + β × ERP. Đây là gợi ý CAPM đã có, dùng beta VNDirect và ERP của chủ sở hữu, nếu chưa nhập thì dùng số Damodaran.
- β không đòn bẩy (unlevered) = β ÷ (1 + (1 − T) × D/E).

Các thành phần:

- **D** là vay ngắn hạn cộng vay dài hạn, lấy theo sổ sách ở quý mới nhất của báo cáo VNDirect. **E** là vốn chủ sở hữu cùng quý. Bài cũng dùng số sổ sách: ví dụ HPG quý 2/2020 có vay 22.014 + 20.652 tỷ và vốn chủ 52.581 tỷ, khớp với bài.
- **Kd thực tế** = chi phí lãi vay 4 quý ÷ nợ vay bình quân. Nợ vay bình quân là trung bình của quý mới nhất và quý cùng kỳ năm trước.
- **Kd dùng trong WACC** là số lớn hơn giữa Kd thực tế và Rf (lợi suất TPCP 10 năm). Bài coi Rf là sàn của chi phí vay. Kd thực tế thấp hơn Rf thường do lãi vay được vốn hóa hoặc do vay rất ít. Khi phải dùng Rf thì ghi rõ.
- **T = 20%** (thuế TNDN phổ thông), như ví dụ HSG/HPG trong bài.
- Không cộng khoản điều chỉnh đặc tính thị trường (DOLM 1,5% trong Excel của bài). Chủ sở hữu muốn tính thêm khoản này thì tự nâng ERP.

## Khi thiếu số

Khi thiếu số thì không tính WACC, và ghi rõ lý do:

- chưa có báo cáo theo quý;
- quý mới nhất không có vốn chủ, hoặc vốn chủ âm;
- thiếu quý cùng kỳ năm trước, hoặc thiếu chi phí lãi vay của một trong 4 quý trong khi có vay;
- tổng lãi vay 4 quý không dương trong khi có vay;
- chưa có Ke (thiếu Rf, beta hoặc ERP).

Không vay ở cả hai quý thì WACC = Ke, và không cần Kd.

## Phạm vi

- Chỉ áp dụng cho doanh nghiệp thường. Ngân hàng, công ty chứng khoán và bảo hiểm không có tệp `data/statements/`, nên báo thiếu báo cáo.
- Hiện ngay dưới dòng "Chi phí vốn chủ theo CAPM" trên trang mã.
- Đây là gợi ý. Phần mềm không đổi lợi suất yêu cầu.

## Đếm ngày 16/12/2026 (42 mã phi tài chính đang theo dõi)

| Số | Phân vị 25% | Trung vị | Phân vị 75% |
| :-- | --: | --: | --: |
| Ke | 9,0% | 10,5% | 11,2% |
| WACC (Kd thực tế, thuế thực tế) | 7,1% | 8,6% | 9,7% |
| β không đòn bẩy | 0,39 | 0,50 | 0,63 |

Khoảng 13 mã có Kd thực tế dưới Rf (4,45%), nên khi tính WACC dùng Rf cho các mã này.

Bảng trên là số dò trước khi chốt cách tính (lúc đó dùng Kd thực tế và thuế thực tế). Với cách tính đã chốt (Kd không dưới Rf, T = 20%, ERP Damodaran 8,13%):

- 41/42 mã tính được WACC;
- WACC thấp nhất 5,38%, trung vị 8,41%, cao nhất 13,26%;
- 13 mã dùng Rf thay cho Kd thực tế;
- 1 mã thiếu số vì tổng lãi vay 4 quý không dương.

## ROIC dưới WACC

Bổ sung ngày 16/12/2026. Ngưỡng do chủ sở hữu chọn, đúng quy tắc của bài.

- Lấy ROIC 4 quý của VNDirect (`ROIC_TR_AVG4Q`) so với WACC.
- ROIC thấp hơn WACC là **hủy giá trị**: mỗi đồng vốn đầu tư thêm làm giảm giá trị doanh nghiệp. ROIC từ WACC trở lên là tạo ra giá trị.
- Chỉ so khi ROIC và WACC cùng một quý. Khác quý thì không so, và ghi rõ hai quý.
- Câu so sánh hiện dưới dòng WACC. Khi hủy giá trị thì câu nhắc có viền đỏ.
- Trên Theo dõi:
  - thêm tiêu chí "ROIC so với WACC", giá trị "ROIC dưới WACC" hoặc "ROIC từ WACC trở lên";
  - thêm cột cùng tên trong nhóm Chiến lược & vốn của Ma trận tín hiệu (chỉ để xem, ô đỏ khi dưới WACC).
- ERP dùng số chủ sở hữu nhập. Chưa nhập thì dùng số Damodaran.
- Đếm ngày 16/12/2026 với ERP Damodaran 8,13%, trên 56 mã đang theo dõi:

| Kết quả | Số mã |
| :-- | --: |
| ROIC dưới WACC | 19 |
| ROIC từ WACC trở lên | 22 |
| Chưa so được | 15 |

  15 mã chưa so được gồm 14 ngân hàng, chứng khoán, bảo hiểm và 1 mã có lãi vay 4 quý không dương.

## Beta theo ngành

Bổ sung ngày 16/12/2026. Làm theo bước 2–3 của bài 3.2.2a.

- **Cách tính**:
  1. Bỏ đòn bẩy beta của từng mã cùng nhóm ngành (nhóm của So sánh ngành): β ÷ (1 + 0,8 × D/E), với D/E là vay ÷ vốn chủ (VNDirect) ở cùng quý.
  2. Lấy bình quân theo vốn hóa của các mã đó.
  3. Tái đòn bẩy bằng D/E của mã đang xem.
  - Ví dụ của bài: HSG và HPG cho β không đòn bẩy ngành 0,8648. Tái đòn bẩy với D/E = 1 được 1,5566.
- **Dữ liệu**: lượt `beta-sync` nay lấy beta và vốn hóa mới nhất của VNDirect cho các mã đang theo dõi và mọi mã thường trên HOSE, mỗi lần gọi tối đa 100 mã. Tất cả lưu trong `data/beta.json`.
- **Loại khỏi bình quân**: mã vốn chủ âm, mã không có vốn hóa, mã không có D/E.
- **Khi thiếu số**:
  - dưới 3 mã đủ số: không tính, ghi lý do;
  - mã đang xem không có D/E: vẫn hiện β không đòn bẩy của ngành, kèm lý do không tái đòn bẩy được.
- **Phạm vi**: chỉ cho doanh nghiệp thường. Hiện dưới dòng Cấu trúc vốn trong bảng chỉ số theo quý. Chỉ để tham khảo, không thay beta trong gợi ý CAPM.
- **Đếm ngày 16/12/2026**: chạy trong bộ nhớ, không ghi `data/`. VNDirect trả 408 beta.
  - Cả 42 mã thường đang theo dõi đều tính được; số mã cùng ngành ít nhất là 3, trung vị 13.
  - 8 mã có beta theo ngành lệch beta riêng quá 0,5.

## MCP

Bổ sung ngày 16/12/2026.

- **`dinh_gia_ma`** có thêm phần `chi_phi_von` gồm:
  - Rf, beta và ERP, mỗi số kèm ngày;
  - WACC với từng thành phần;
  - ROIC so với WACC.
- MCP **chỉ dùng ERP Damodaran**, không đọc ERP chủ sở hữu nhập (đó là cài đặt cá nhân).
- **`so_sanh_nganh`** có thêm phần `beta_nganh`.
- Đã cập nhật hướng dẫn Project và skill `/dautu-ma`. Plugin lên bản 0.43.0.

**Bổ sung 16/12/2026: khoản vay mới**
- Cùng quý năm trước không có nợ vay và lãi vay 4 quý bằng 0 (vay mới trong năm): Kd lấy Rf, theo đúng quy tắc Kd = max(Kd thực tế, Rf). Kết quả có `vay_moi` và `kd_la_rf`; trang ghi "Vay mới trong năm, chưa có lãi vay đủ 4 quý nên Kd lấy Rf".
- Vay cả năm mà lãi vay 4 quý vẫn không dương thì vẫn báo thiếu như trước.
- DCF ngược và ROIC so với WACC nêu kèm lý do thiếu WACC ("Chưa có WACC: …").
- Đếm ngày 16/12/2026: 1 mã (vay ngắn hạn lần đầu ở quý 3/2026) nay có WACC.

## Bổ sung 18/12/2026: nợ chịu lãi (CGBA buổi 5 mục 5; chủ sở hữu duyệt)

- D của WACC, nợ ròng của DCF ngược và dòng Nợ vay của Bảng số tài chính (doanh nghiệp thường) gồm mọi nợ chịu lãi: vay ngắn hạn, vay dài hạn, trái phiếu chuyển đổi (13343) và cổ phiếu ưu đãi phải mua lại ghi là nợ phải trả (13346). VNDirect để hai dòng sau ngoài "Vay và nợ dài hạn" (13340): SBT năm 2020, 13330 + 13340 + 13343 + 13350 = 2.397 trong 2.403 tỷ nợ dài hạn.
- Báo cáo chưa có dòng mới (trước `LINES_VERSION` 21) tính hai dòng đó bằng 0.
- Bảng số tài chính, khối Nợ vay, thêm "Cổ phiếu ưu đãi ghi là nợ phải trả" và "Cổ phiếu ưu đãi trong vốn chủ" (14145).
- Chất lượng báo cáo thêm dấu hiệu **Cổ phiếu ưu đãi trong vốn chủ** (`preferred_equity`, bước Khoanh vùng, cạnh "Có thể bị pha loãng"): bật khi năm gần nhất có cổ phiếu ưu đãi trong vốn chủ; nhắc đọc thuyết minh vốn chủ xem có cổ tức cố định và cam kết mua lại không (như SBT – BHS trong bài), vì khi đó bản chất là nợ vay. Đếm 18/12/2026: 1/41 doanh nghiệp thường có cổ phiếu ưu đãi trong vốn chủ, 1/41 có trái phiếu chuyển đổi, 0/41 có cổ phiếu ưu đãi ghi là nợ.

## Bổ sung 18/12/2026: E theo giá thị trường (CGBA buổi 5 mục 4.2; chủ sở hữu duyệt, thay cách tính của bài 3.2)

- Tỷ trọng của WACC: E = vốn hóa VNDirect (số cổ phiếu × giá hôm nay, kho beta), D theo sổ sách vì nợ ở Việt Nam chưa có giá giao dịch. ROIC so với WACC và DCF ngược dùng WACC này.
- WACC theo vốn chủ sổ sách (`wacc_so_sach`, tỷ trọng `ty_le_no_so_sach`) vẫn tính và hiện bên cạnh để so.
- Chưa có vốn hóa thì không có WACC, lý do "Chưa có vốn hóa VNDirect để tính tỷ trọng theo giá thị trường"; WACC sổ sách vẫn hiện.
- β không đòn bẩy giữ D/E sổ sách như bài 3.2 (khớp HSG, HPG của bài).
- Đếm 18/12/2026 (Ke giả định 15%): WACC đổi từ −2,6 đến +3,2 điểm % trên 41 doanh nghiệp thường, 14 mã lệch quá 1 điểm.

## Bổ sung 18/12/2026: Kd = Rf + bù rủi ro quốc gia + spread (CGBA buổi 5 mục 6; chủ sở hữu duyệt)

- `erp-sync` lưu thêm hai cột của Việt Nam trong bảng Damodaran: default spread theo xếp hạng (`default_spread`, 2,56% với Ba2) và phần bù rủi ro quốc gia của cổ phiếu (`crp`, 3,90%). Tệp `data/erp.json` chưa có `default_spread` thì lượt sau đọc lại ngay, không chờ một tuần.
- Lãi suất nền = Rf + default spread (bài: 2,15% + 3,02% = 5,17% tháng 7/2021, mức bài gọi là phần bù quốc gia, gần với default spread); spread ngầm định = Kd thực tế − lãi suất nền, âm khi doanh nghiệp vay rẻ hơn nền (như Hòa Phát ~4% trong bài).
- Chỉ để hiển thị: sàn của Kd trong WACC vẫn là Rf. Đếm 18/12/2026 (Rf 4,45%): 13/41 doanh nghiệp có Kd thực tế dưới Rf, 33/41 dưới Rf + default spread (7,01%), 38/41 dưới Rf + CRP (8,34%); nâng sàn sẽ đẩy Kd của hầu hết các mã.

## Bổ sung 18/12/2026: Kd theo tiền lãi đã trả (chủ sở hữu duyệt)

- Kd thực tế = lớn hơn giữa chi phí lãi vay 4 quý và tiền lãi vay đã trả 4 quý (dòng tiền, số từng quý: tổng 4 quý khớp số năm ở 38/41 mã), chia nợ vay bình quân. Tiền trả cao hơn chi phí thường là lãi vay vốn hóa vào tài sản; tiền trả thấp hơn là lãi ghi nhận chưa trả, khi đó chi phí lãi vay vẫn đứng. Thiếu dòng tiền của một quý thì chỉ dùng chi phí lãi vay như trước.
- Trả về `kd_chi_phi`, `kd_tien_tra`, `kd_theo_tien_tra`, `lai_vay_da_tra_4_quy`; trang ghi khi Kd lấy theo tiền lãi đã trả. Sàn Rf giữ nguyên.
- Đếm 18/12/2026 (41 doanh nghiệp có vay): theo chi phí lãi vay 14 mã dưới Rf, 33 dưới lãi suất nền 7,01%, trung vị 5,62%; theo cách mới 9 dưới Rf, 28 dưới nền, trung vị 6,18%. Lãi vốn hóa chỉ giải thích một phần: Kd phổ biến vẫn dưới lãi suất nền.

## Bổ sung 18/12/2026: lãi suất nền là tiền gửi VND 12 tháng (chủ sở hữu duyệt, thay Rf + default spread)

- Lãi suất nền = lãi suất tiền gửi VND 12 tháng mới nhất trong kho vĩ mô (`deposit_12m`, Topi, nhóm NHTM khác; 5,64% ngày 18/12/2026), đúng công thức của bài mục 5.1: lãi suất vay = tiền gửi bình quân 12 tháng + spread. Trang ghi ngày của số.
- Kho chưa có lãi suất cho vay bằng đồng; Rf + default spread Damodaran (7,01%) cao hơn mặt bằng vay bằng đồng nên 28/41 mã vay dưới mức đó. `erp-sync` vẫn lưu `default_spread` và `crp` nhưng không còn dùng cho lãi suất nền.
- Đếm 18/12/2026 (41 doanh nghiệp có vay, Kd theo số lớn hơn giữa chi phí lãi vay và tiền lãi đã trả): 15 mã có Kd thực tế dưới 5,64%, 9 dưới Rf.

### Bổ sung 18/12/2026: tỷ trọng vay ngắn hạn cạnh lãi suất nền

- Chủ sở hữu chọn ghi tỷ trọng vay ngắn hạn (`ty_le_vay_ngan_han` = vay ngắn hạn ÷ nợ chịu lãi quý mới nhất) cạnh câu lãi suất nền: "…thấp hơn nền 1,64 điểm, nợ vay 98% ngắn hạn (…)". Chỉ hiển thị, không đổi Kd hay WACC; không có nợ vay thì không ghi.
- Căn cứ (đếm 18/12/2026, sau khi lấy Kd theo tiền lãi đã trả): 14/41 mã có Kd thực tế dưới tiền gửi 12 tháng. Lãi vay thuyết minh Vietcap khớp chi phí lãi VNDirect ở 13/14 mã (mã còn lại lệch 8%), nên không phải lỗi số. Trung vị tỷ trọng vay ngắn hạn 98% so với 46% ở 27 mã còn lại; nợ bình quân 5 quý chỉ giải thích 2 mã; 9 mã có lãi lỗ tỷ giá quá nửa chi phí lãi vay; 1 mã nợ vay 1,7% tổng nợ và vốn chủ.
- Danh sách nguyên nhân trong câu "thấp hơn nền" thêm "vay ngắn hạn" lên đầu.
- Đọc thuyết minh vay trong BCTC đã lưu (`data/filings`, bản quý và bán niên 2026) của 9 mã đó: 6 mã ghi vay ngoại tệ (USD, một mã cả EUR), lãi suất ghi trong thuyết minh như vay ngắn hạn USD 1,3–4,3%/năm, VND và USD 3,2–4%/năm, 1,8–4,8%/năm, đều dưới tiền gửi 12 tháng; 3 mã không có khoản vay nào ghi ngoại tệ (một mã nợ vay rất nhỏ, một mã vay VND 6,5–7,58%/năm). Vay ngắn hạn và vay ngoại tệ là hai nguyên nhân chính, thường đi cùng nhau.
