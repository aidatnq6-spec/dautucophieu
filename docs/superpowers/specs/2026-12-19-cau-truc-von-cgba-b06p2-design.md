# Cấu trúc vốn tối ưu theo CGBA buổi 6 phần 2 (19/12/2026)

Nguồn: bài CGBA buổi 6 phần 2 (CAPM, DCF, cấu trúc vốn tối ưu HPG theo mô hình Damodaran). Chủ sở hữu chọn cả bốn bước, mỗi bước một nhánh.

## Đối chiếu với bài (HPG 2020, kho VNDirect)

Khớp: khấu hao 4.775,8 tỷ, lãi vay 2.191,7, tiền 13.696,1, đầu tư ngắn hạn 8.127,0, vay ngắn hạn 36.798,5, vay dài hạn 17.343,2.
Bài ghi nhầm: "CapEx 18.495" là cả dòng tiền đầu tư (gồm 11.971 tỷ cho vay, gửi có kỳ hạn), capex là 11.915,6; "EBIT 15.356" là lợi nhuận
trước thuế, EBIT = 17.548,7 nên khả năng trả lãi 8,0 lần (bài 7,01), vẫn cùng bậc AA.

## Bước 1. Kd tổng hợp (Synthetic Rating)

Bảng Damodaran `ratings.html` (doanh nghiệp phi tài chính lớn) đọc cùng bước `erp-sync` hằng tuần vào `data/synthetic-rating.json`
(`market/synthetic_rating.py`); tra theo cận dưới của bậc như bảng tính của Damodaran. `valuation/synthetic_kd.py`: EBIT 4 quý
(LNTT + lãi vay) ÷ lãi vay 4 quý ra hạng; Kd = Rf + default spread quốc gia Damodaran (theo hạng Moody's, chủ sở hữu chọn) + spread
của hạng, đặt cạnh Kd thực tế, không thay Kd trong WACC. Không áp dụng cho ngân hàng, chứng khoán, bảo hiểm. Thẻ CAPM trang mã và
`dinh_gia_ma` của MCP. Lần đầu (19/12/2026): Kd thực tế thấp hơn Kd tổng hợp ở 34/41 mã, trung vị 1,23 điểm.

## Bước 2. Đường WACC chữ U

D/(D+E) từ 0% đến 90% mỗi nấc 10%: tái đòn bẩy beta không nợ, lãi vay giả định ra hạng và Kd tổng hợp (bước 1), WACC; điểm thấp nhất
và nhánh trái/phải của mức hiện tại; độ nhạy khi giá ±20%. Doanh nghiệp thường.

`valuation/optimal_structure.py`, khóa `cau_truc_toi_uu` của `cost_of_capital` (thẻ CAPM trang mã, MCP). Giữ V = nợ vay + vốn hóa,
beta không nợ theo nợ/vốn hóa (Hamada), lá chắn thuế giới hạn ở EBIT khi lãi vay vượt EBIT, lặp hạng đến khi ổn định (luân phiên thì
lấy Kd cao hơn). Kd ở mỗi mức (chủ sở hữu chọn cách C): Rf + (Kd thực tế − Rf − spread hạng hiện tại) + spread của hạng ở mức đó, không
thấp hơn Rf; mã không vay thì Rf + spread quốc gia + spread hạng. Đo 19/12/2026: cộng spread quốc gia 2,56% làm 38/42 mã tối ưu ở 0%
(Rf Việt Nam đã chứa rủi ro quốc gia), bỏ hẳn thì dồn về 70–90%; cách C rải 0–90%. Khoảng 1/3 mã có WACC hiện tại chênh mức thấp nhất
dưới 0,1 điểm: cờ `phang`, không kết luận. Với đầu vào của bài, Ke HPG ra 10,90% (bài 10,89%) nhưng WACC hiện tại 9,32%: con số 9,72%
của bài không theo từ chính đầu vào bài nêu (20,99% × 4,35% × 0,8 + 79,01% × 10,89% = 9,33%). Giá tăng làm mức tối ưu đứng yên hay giảm
(EBIT giữ nguyên, nợ ở cùng tỷ lệ lớn hơn), ngược với nhận xét của bài.

Sửa 19/12/2026 (chủ sở hữu chọn): khi mức tối ưu là 90% (mức cuối mô hình thử), `bien` = true và `giai_thich_bien` nói đường WACC còn đi xuống tới biên: EBIT 4 quý giữ nguyên nên hạng ở 90% vẫn cao, Kd mô hình thấp xa Ke, Kd neo theo Kd thực tế (kèm phần bù); mô hình không tính chi phí kiệt quệ tài chính ngoài spread của hạng, nên 90% là giới hạn của mô hình, không phải dư địa vay thật. Thẻ CAPM hiện nhãn (`cau-truc-bien`); MCP có cả hai trường. Ví dụ: FPT 19/12/2026, nợ 15,7%, tối ưu 90%, hạng ở 90% Baa2/BBB, Kd 5,24%.

## Bước 3. DCF ngược theo FCFE

FCFE = lưu chuyển tiền kinh doanh − capex + vay ròng mới, chiết khấu bằng Ke, cạnh DCF ngược theo FCFF.

- Module `valuation/fcfe.py`, hàm `reverse_dcf_fcfe`. FCFE từng năm = CFO + capex + tiền vay nhận được + tiền trả nợ gốc (capex và trả nợ VNDirect ghi âm); CFO theo chuẩn mực Việt Nam đã trừ lãi vay đã trả.
- Bình quân 3 năm gần nhất; năm thiếu dòng trong báo cáo năm mà đủ 4 quý thì cộng 4 quý (`nam_cong_quy`), như DCF ngược theo FCFF. Năm thiếu dòng ghi tên dòng thiếu, không lấp.
- Vốn chủ thị trường = vốn hóa VNDirect + cổ đông không kiểm soát quý mới nhất (dòng tiền hợp nhất). g = (E × Ke − FCFE) ÷ (E + FCFE).
- Độ nhạy Ke ± 1 điểm × tăng trưởng ± 1 điểm quanh tăng trưởng dài hạn của Cài đặt: (giá trị theo FCFE − cổ đông không kiểm soát) ÷ vốn hóa.
- FCFE bình quân không dương thì ghi lý do; ngân hàng, chứng khoán, bảo hiểm ghi không áp dụng.
- Hiện dưới DCF ngược theo FCFF trên thẻ CAPM (`dcf-fcfe`, kèm FCFE từng năm) và trong MCP (`dinh_gia_ma` → chi phí vốn → dcf_fcfe).
- Số thật 19/12/2026: 31/42 mã tính được, 11 mã FCFE bình quân âm (HPG: capex lớn, FCFE bình quân −3.972 tỷ).

## Bước 4. Beta âm và DLOM

Cảnh báo beta âm ở khung nào ("kiểm tra dữ liệu"). Mã có nhãn beta kém tin cậy hiện thêm Ke + 1 điểm % (DLOM) để tham khảo; Ke chính
giữ nguyên.

- `beta_profile` thêm `beta_am` (tên các khung có beta âm: 100/250/500 phiên VN-Index, 250 phiên VN30) và `canh_bao` ("Beta âm ở khung …: kiểm tra dữ liệu (giá đã điều chỉnh, phiên thiếu) trước khi dùng"); thẻ CAPM hiện nhãn cảnh báo (`beta-am`).
- Sửa 19/12/2026 (chủ sở hữu chọn): chỉ cảnh báo khi beta âm có ý nghĩa thống kê. Mỗi khung có `t` = β ÷ sai số chuẩn của β; `beta_am`/`canh_bao` chỉ gồm khung β < 0 và t ≤ −2 (hoặc khớp đúng một đường, không có nhiễu). Khung β < 0 mà |t| < 2 vào `gan_0`/`ghi_chu` ("âm nhưng không khác 0 có ý nghĩa thống kê (|t| < 2): mã gần như không đi theo thị trường trong khung này"), hiện là ghi chú thường cạnh beta theo khung. Lý do: mã duy nhất bị cảnh báo hôm đó có β 100 phiên −0,0045, R² 0,0000, dữ liệu giá sạch.
- `with_dlom(flow, ke)`: phần thanh khoản thêm `dlom` = 0,01 và `ke_dlom` = Ke + 1 điểm % chỉ khi beta kém tin cậy và có Ke; câu kém tin cậy trên thẻ CAPM nối thêm mức tham khảo. Ke, WACC và DCF không đổi.
- MCP: `dinh_gia_ma` → chi phí vốn → beta_khung.canh_bao và thanh_khoan.ke_dlom.
