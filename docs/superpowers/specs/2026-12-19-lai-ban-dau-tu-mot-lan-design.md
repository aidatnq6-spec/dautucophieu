# Lãi bán khoản đầu tư một lần lớn (Chất lượng báo cáo)

Ngày: 19/12/2026. Chủ sở hữu chọn làm dấu hiệu mới cùng việc sửa "Thu nhập tài chính chưa thu được tiền", ngưỡng 30% (AskUserQuestion, cùng ngày).

## Vì sao

Doanh thu tài chính năm 2025 của VCG là 3.766,3 tỷ, trong đó 3.227,8 tỷ là "Lãi chuyển nhượng các khoản đầu tư tài chính" (thuyết minh 32.2, BCTC hợp nhất 2025 đã kiểm toán, tr.63). Gần như toàn bộ đến từ việc bán toàn bộ 107.100.000 cổ phần Vinaconex ITC ngày 01/08/2025: giá chuyển nhượng 5.312,4 tỷ, lãi 3.220,2 tỷ (thuyết minh 4, tr.32), bằng khoảng 66% lợi nhuận trước thuế 4.876,3 tỷ. EPS 2025 vì thế không lặp lại được, nhưng không dấu hiệu nào nói điều đó:

- "Lợi nhuận phụ thuộc thu nhập tài chính" bật, nhưng gộp lãi tiền gửi (lặp lại) với lãi bán vốn (một lần).
- "Lãi đầu tư không về tiền" xét 4 quý gần nhất, còn khoản lãi nằm ở Q3/2025, ngoài cửa sổ; tiền cũng đã về.
- Vietcap xếp khoản này vào "doanh thu tài chính khác" chứ không vào "lãi thanh lý đầu tư" (cả quý lẫn năm), nên không dùng được dòng tách sẵn của Vietcap.

## Nguồn

- VNDirect, lưu chuyển tiền tệ gián tiếp: `invest_gain` "Lãi, lỗ từ hoạt động đầu tư" (số âm là lãi được trừ khỏi lợi nhuận); kết quả kinh doanh: `associates` "Lợi nhuận hoặc lỗ trong công ty liên kết", `pbt`. Hai dòng đầu nay vào bản ghi năm (`market/fundamentals_vndirect.py`, `ANNUAL`).
- Vietcap, thuyết minh doanh thu tài chính năm: `fin_interest` (lãi tiền gửi, cho vay), `fin_dividends` (cổ tức, lợi nhuận được chia), `fin_bond_interest` (lãi trái phiếu, kỳ phiếu), vào bản ghi năm cùng chỗ với `ppe_cost_add`, `cash_on_hand`.

## Quy tắc

- id `one_off_investment_gain`, nhãn "Lãi bán khoản đầu tư một lần lớn", bước 3 "Dồn tích", đứng sau `divest_gain_no_cash`; nằm trong các dấu hiệu năm, ngay sau "Lợi nhuận phụ thuộc thu nhập tài chính".
- Phần lãi một lần = −`invest_gain` − `associates` − (`fin_interest` + `fin_dividends` + `fin_bond_interest`). Phần còn lại chủ yếu là lãi bán khoản đầu tư, thoái vốn công ty con và thanh lý tài sản.
- **Bật** khi phần đó từ **30%** lợi nhuận trước thuế của năm gần nhất.
- Lỗ trước thuế: không đánh giá được. Thiếu `invest_gain` hay `pbt`: "có sau lần cập nhật báo cáo tới". Thiếu thuyết minh Vietcap của năm: không đánh giá được, ghi rõ.
- Chi tiết ghi từng thành phần và tỷ lệ; 4 năm liền trước năm nào cũng từ 30% thì ghi tên năm và tỷ lệ, để thấy một mã bán công ty con hằng năm như cách kinh doanh (VIC).

## Số mã bật

Trên 205 cặp mã–năm phi tài chính đang theo dõi (2021–2025, số ngày 19/12/2026): 31 cặp ở ngưỡng 20%, **24 cặp ở 30%**, 15 cặp ở 50%. Ở 30%: BSR 2024 (53%), CTD 2021–2022, DPR 2022, DXG 2022–2023, GMD 2023, GVR 2023, KDC 2023 và 2025, NKG 2025, NLG 2025, NVL 2022 và 2025, VCG 2021, 2022, 2025 (66%), VHM 2024–2025, VIC 2021–2025.

## Ngoài phạm vi

Không đọc tên thương vụ trong thuyết minh (nguồn số không có). Không sửa EPS hay P/E của trang Định giá: dấu hiệu chỉ nói năm nào không bền.

## Sửa "Thu nhập tài chính chưa thu được tiền" (cách C, cùng ngày)

Dấu hiệu `paper_income` so tiền thu lãi, cổ tức và lợi nhuận được chia với doanh thu tài chính. Lãi bán khoản đầu tư nằm trong doanh thu tài chính nhưng tiền của nó về ở dòng "thu hồi góp vốn", nên dấu hiệu bật sai khi năm có thương vụ lớn (VCG 2025: 347,1 tỷ tiền lãi nhận trên 3.766,3 tỷ doanh thu tài chính, 9,2%).

- Trước khi so, trừ khỏi doanh thu tài chính phần lãi một lần của dấu hiệu trên, chặn ở mức doanh thu tài chính (lãi đầu tư trên lưu chuyển tiền tệ còn gồm lãi thanh lý tài sản ghi ở thu nhập khác). Phần còn lại dùng cho cả hai điều kiện: tỷ lệ tiền nhận dưới 50% và mức trọng yếu từ 10% lợi nhuận trước thuế.
- Phần còn lại không dương: không bật, ghi "toàn bộ là lãi bán khoản đầu tư".
- Không tính được phần lãi một lần (thiếu dòng hay thuyết minh): giữ cách so cũ.
- Chi tiết ghi "không kể … lãi bán khoản đầu tư còn …" khi có trừ. VCG 2025: còn 544 tỷ, tiền nhận 63,9%, không bật.
- Cách B (cộng toàn bộ tiền thu hồi góp vốn vào tiền đã nhận) bị loại vì tính cả tiền gốc nhận lại.

Số đo ngày 19/12/2026: dấu hiệu bật ở 55 trên 205 cặp mã–năm; cách C tắt 16 cặp (DXG 2021–2022, GMD 2023, GVR 2023–2024, KDC 2022 và 2025, NKG 2025, NLG 2021 và 2025, VCG 2022 và 2025, VHM 2021–2023, VIC 2022).

## Thuyết minh doanh thu tài chính từ kho toàn văn BCTC (23/12/2026)

Từ "Kiểm thuyết minh năm", một năm có tám phần doanh thu tài chính của Vietcap cộng lệch doanh thu tài chính VNDirect thì không dùng lãi tiền gửi, cho vay, cổ tức của Vietcap, nên dấu hiệu này "chưa đánh giá". Một mã bật trước đó (2025, lãi giao lại quyền sử dụng đất thuê 94,3 tỷ và lãi thanh lý TSCĐ 5,9 tỷ, khoảng 41,6% lợi nhuận trước thuế) chuyển sang chưa đánh giá chỉ vì Vietcap thiếu dòng "Tiền lãi thanh toán chậm" 9,7 tỷ. Chủ sở hữu chọn đọc thuyết minh của chính BCTC năm đã kiểm toán (AskUserQuestion, cùng ngày: "Nhận cả hai cách").

- Nguồn: kho toàn văn BCTC (`data/bctc-text`), bảng "Doanh thu hoạt động tài chính" của thuyết minh (`market/fin_income_notes.py`). BCTC năm gần nhất cho năm của nó (cột năm nay) và năm trước (cột năm trước).
- Chỉ nhận khi dòng tổng của bảng bằng doanh thu tài chính VNDirect của năm, và một trong hai:
  - các dòng của bảng cộng đúng dòng tổng ("cong");
  - các dòng không cộng khớp (OCR đọc sai một dòng khác) nhưng phần lãi tiền gửi, cho vay, trái phiếu và cổ tức, lợi nhuận được chia bằng đúng tổng ba dòng tương ứng của Vietcap ("vietcap").
- Lấy: các dòng lãi tiền gửi, cho vay, trái phiếu, kỳ phiếu, tín phiếu và cổ tức, lợi nhuận được chia; không lấy lãi bán hàng trả chậm, tiền lãi thanh toán chậm, chênh lệch tỷ giá, lãi bán hay chuyển nhượng. Ghi vào bản ghi năm là `fin_received_bctc`, nguồn ở `notes_years_bctc` (năm của tệp, trang, cách khớp). Lượt sau không tìm thấy thì bỏ.
- Chỉ mã có năm kết thúc 31/12 (năm VNDirect là năm dương lịch).
- Chi tiết dấu hiệu ghi "(thuyết minh doanh thu tài chính, BCTC năm N đã kiểm toán, trang P)", thêm "; bằng số Vietcap" với cách thứ hai. "Thu nhập tài chính chưa thu được tiền" dùng cùng phần lãi một lần.
- Số đo ngày 23/12/2026: 58 năm bị loại; kho chỉ giữ BCTC năm gần nhất nên chỉ 16 năm 2024–2025 trong tầm; lấy lại được 6 (4 cộng khớp, 2 bằng số Vietcap); 10 năm còn lại chưa đọc được bảng (OCR nhiễu, chưa có tệp, năm tài chính khác).

### Sửa bộ đọc bảng (23/12/2026)

- Dòng "Tổng"/"Cộng" vẫn là dòng tổng khi vết OCR dòng trên bị ghép vào trước nó; số mất một dấu chấm ở giữa ("100.478352.693") vẫn đọc đủ chữ số.
- Bảng dừng ở dòng "Trong đó" hoặc tiêu đề Chi phí tài chính kế tiếp, không đọc tràn sang bảng sau. Bảng OCR mất dòng tổng thì chỉ nhận khi các dòng cộng đúng doanh thu tài chính VNDirect ("cong").
- Số đo sau khi đọc thêm các năm cũ và sửa bộ đọc: 23/58 năm lấy lại được (20 "cong", 3 "vietcap"). Còn lại: 10 năm tài chính khác 31/12, 12 bảng có tổng khác VNDirect (OCR tách hay đọc sai số tổng), 8 bảng có tổng khớp nhưng OCR đọc sai một dòng và phần lãi, cổ tức khác Vietcap, 3 chưa tìm thấy bảng, 2 tệp chưa đọc.

### Sửa lớp chữ của bảng (25/12/2026)

- Dòng "Cộng" có vết OCR một, hai chữ phía sau ("Cộng mm") vẫn là dòng tổng; tiêu đề kế tiếp viết dính ("06.Chiphítàichính") vẫn kết thúc bảng.
- Dấu chấm đọc thành khoảng trắng ("870.409 052.535") được nối lại, số 1 đọc thành "]" hay "]1" ("604.67]1") được sửa, chỉ khi có đúng một cách đọc hợp lệ; có hai cách thì giữ như bản quét.
- Điều kiện nhận không đổi: tổng của bảng phải bằng VNDirect (bảng mất dòng tổng thì các dòng phải cộng đúng).
- Số đo: 29/58 năm lấy lại được (26 "cong", 3 "vietcap"), trước khi sửa 24. Còn lại: 10 năm tài chính khác 31/12, 19 năm chưa đọc được.

### 19 năm còn lại (25/12/2026, chủ sở hữu chọn A + B + D)

- A, sửa bộ đọc (4 năm): dòng chỉ có dấu "-" không phải dòng tổng; dòng chỉ có một số thì số đó thuộc năm nay hoặc năm trước, nhận cách làm các
  dòng cộng đúng VNDirect, nhiều cách ra phần lãi và cổ tức khác nhau thì bỏ; dòng số không nhãn bằng đúng VNDirect là dòng tổng dù trên nó có vết OCR.
- B, cách nhận mới (4 năm, ghi "vietcap"): tổng bằng VNDirect, và tổng trừ các dòng khác bằng đúng lãi cộng cổ tức của Vietcap (OCR sai chính dòng
  cần lấy); bảng phải có dòng lãi hoặc cổ tức.
- D, cách nhận mới (2 năm, ghi "cong"): các dòng cộng đúng VNDirect thì nhận, dù số tổng in trên bảng đọc ra khác.
- "Lãi bán cổ phiếu ưu đãi cổ tức" không phải cổ tức.
- C, không chọn (3 năm): lãi và cổ tức bằng Vietcap nhưng cả tổng lẫn các dòng đều không bằng VNDirect thì vẫn bỏ.
- Số đo: 39/58 năm (32 "cong", 7 "vietcap"). Còn lại: 10 năm tài chính khác 31/12, 3 năm nhóm C, 6 năm chưa có cách đọc chắc chắn (hai năm vì tệp
  trong kho chỉ có 7 trang).

### Chặn phần trừ theo thuyết minh; năm tài chính không kết thúc 31/12 (25/12/2026, chủ sở hữu chọn)

- "Thu nhập tài chính chưa thu được tiền": phần lãi một lần trừ khỏi doanh thu tài chính không vượt quá lãi bán khoản đầu tư cộng doanh thu tài chính
  khác trên thuyết minh Vietcap (`fin_sale_cap`, lấy cả khi thuyết minh năm đó không khớp VNDirect vì chỉ dùng làm mức chặn). Lãi ghi ở thu nhập khác
  không còn bị trừ: NKG 2025 có 100,24 tỷ gồm 94,32 tỷ giao lại quyền thuê đất và 5,92 tỷ thanh lý tài sản. Không có thuyết minh thì trừ như cũ. Dấu
  hiệu "Lãi bán khoản đầu tư một lần lớn" không đổi. Mục cách C ở trên từng tắt NKG 2025; nay bật lại.
- Mã có năm tài chính kết thúc cuối quý khác 31/12: năm nào thuyết minh 4 quý không khớp đủ thì đọc bảng doanh thu tài chính của BCTC đã kiểm toán, đối
  chiếu với tổng 4 quý VNDirect của đúng năm tài chính đó, cùng điều kiện nhận (`notes_fiscal_bctc`, 5 năm gần nhất). Năm còn thiếu
  (`notes_fiscal_off`) được lượt 08:30 đọc thêm BCTC. CafeF ghi năm này dưới năm kết thúc (CTD, HSG) hoặc năm trước đó (SBT, CMG): thử cả hai, chỉ cột
  đúng mới bằng tổng 4 quý; tên cần tìm suy từ ngày kết thúc ghi trong tệp gần nhất.

## Tệp BCTC quá ngắn (chủ sở hữu, 25/12/2026)

- Rà 84 tệp trong kho toàn văn: chỉ DGW 2023 thiếu trang (7 trang, ba bảng chính, không có ý kiến kiểm toán và thuyết minh); tệp ngắn kế tiếp là MSH 2018, 31 trang, đủ thuyết minh.
- Tệp trong kho dưới 20 trang không được tính là đã có năm của nó và năm trước: năm đó đọc từ cột năm trước của BCTC năm sau, năm trước đó đọc từ BCTC của chính nó. Tệp ngắn không đọc lại, trừ khi nguồn đổi.
- BCTC hợp nhất 2023 đầy đủ của DGW không có riêng trên CafeF, trang nhà đầu tư của công ty hay tin VNDirect, nhưng được in trọn trong Báo cáo thường niên 2023 (CafeF, trang 90–138 của tệp; lớp chữ mã hóa phông nên phải OCR). Bản này được đưa vào kho một lần bằng tay, kèm nguồn và số trang của tệp; lợi nhuận sau thuế trên đó trùng VNDirect.

## Nhãn dòng OCR sai dấu (25/12/2026)

- Lỗi: "Lãi tiên gửi ngân hàng" (OCR mất dấu) không được nhận là lãi tiền gửi, nên phần lãi, cổ tức bị thiếu dòng này mà tổng bảng vẫn khớp VNDirect. Phát hiện khi cột năm trước của BCTC DGW 2023 khác BCTC DGW 2022. Các năm bị sai: DGW 2019, 2020, 2021; KDC 2022.
- Nhãn được so sau khi bỏ dấu. So trên toàn kho (349 dòng), chỉ thêm các dòng lãi tiền gửi sai dấu; lãi chuyển nhượng chứng khoán, trái phiếu không còn bị nhận nhầm là lãi (HDG 2025).

## Dòng không nhận ra là khoản gì (25/12/2026)

- Tổng các dòng bằng VNDirect dù bộ đọc hiểu sai một dòng, nên một dòng lãi OCR hỏng nặng sẽ bị bỏ mà không báo. Cách "cong" nay chỉ nhận khi mọi dòng có số đều thuộc loại đã biết (lãi, cổ tức, hoặc các loại doanh thu tài chính khác đã gặp trong kho); còn dòng lạ thì chỉ nhận khi số Vietcap xác nhận.
- Chủ sở hữu chọn so hai tệp liền năm, nhưng kho không có cặp nào (mỗi tệp được chọn để phủ hai năm). So với Vietcap ở 42 năm Vietcap khớp VNDirect: trùng 38; 4 năm lệch (GAS 2019, HAH 2024, PAN 2020, VSC 2024) là doanh nghiệp phân loại lại cột năm trước, không phải đọc sai. Vì vậy hai tệp lệch nhau cũng không đủ để kết luận đọc sai.
- Đếm: 76 bảng cộng khớp, sau khi khai báo lãi hợp đồng hợp tác kinh doanh thì không số nào đang dùng bị đổi (39/58 năm).
