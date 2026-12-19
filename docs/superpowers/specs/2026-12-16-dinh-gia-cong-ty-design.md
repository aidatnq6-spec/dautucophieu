# Định giá công ty: cùng ngành toàn sàn, EV/EBITDA lịch sử, DCF ngược

Ngày: 16/12/2026. Nguồn: CGBA, Module 4, bài 4.1:

- 4.1.2: Định giá theo DCF.
- 4.1.3: Phương pháp so sánh EBITDA Multiples, P/E, P/B.

Các lựa chọn do chủ sở hữu đưa ra ngày 16/12/2026.

## 1. P/E, P/B cùng ngành so với toàn sàn

Thay đổi hành vi của Định giá tham khảo. Chủ sở hữu đã duyệt.

**Trước đây**
- P/E, P/B cùng ngành lấy trung vị của các mã *đang theo dõi* cùng ngành cấp 2.
- Không bỏ outlier.
- Hệ quả: 15/37 mã dùng phương pháp này có dưới 3 mã so sánh, nên phương pháp bị bỏ.

**Nay** (theo bài: chọn tập công ty cùng ngành, lấy trung vị, loại outlier)
- Nhóm so sánh là nhóm của So sánh ngành, gồm mọi mã HOSE cùng nhóm, không tính mã đang xem:
  - doanh nghiệp thường: ICB cấp 4, nếu không đủ thì cấp 3, nếu không đủ thì cấp 2;
  - ngân hàng: các ngân hàng HOSE;
  - công ty chứng khoán: nhóm Dịch vụ đầu tư (ICB cấp 4);
  - bảo hiểm: các mã bảo hiểm HOSE.
- P/E, P/B là số mới nhất VNDirect công bố. Lượt `beta-sync` lấy số này cho mọi mã niêm yết HOSE và lưu trong `data/beta.json`, mục `multiples`. Chỉ dùng số dương.
- **Outlier**: số nằm ngoài rào Tukey, tức thấp hơn Q1 − 1,5 × (Q3 − Q1) hoặc cao hơn Q3 + 1,5 × (Q3 − Q1). Bài lấy ví dụ loại Vietcombank khỏi tập ngân hàng. Khi có dưới 4 số thì không loại số nào.
- Vẫn cần ít nhất 3 mã còn lại. Giá = EPS 4 quý (hoặc giá trị sổ sách mỗi cổ phiếu) × trung vị.
- Phần chi tiết của phương pháp ghi thêm nhóm so sánh và số outlier đã bỏ.

**Đếm ngày 16/12/2026** (56 mã đang theo dõi, cài đặt mặc định, chạy trong bộ nhớ):

| | Trước | Sau |
| :-- | --: | --: |
| Số phương pháp cùng ngành ra được giá | 22 | 37 |
| Rẻ | 23 | 22 |
| Hợp lý | 14 | 20 |
| Đắt | 16 | 14 |
| Chưa đủ dữ liệu | 3 | 0 |

- 13 mã đổi kết luận.
- Tổng cộng 47 outlier bị loại.

## 2. EV/EBITDA lịch sử

Phương pháp mới trong Định giá tham khảo, được tính vào giá hợp lý. Chủ sở hữu đã duyệt.

- **Áp dụng cho**: mọi ngành trừ ngân hàng, chứng khoán và bảo hiểm.
- **Vì sao so với quá khứ của chính mã**: VNDirect không có EV/EBITDA đáng tin của các mã cùng ngành. Bài 4.1.3 cũng có cách này (ví dụ 1: so với chính doanh nghiệp trong quá khứ).
- **EV/EBITDA của mỗi quý** lấy từ Bảng số tài chính:
  - EV = vốn hóa (giá cuối quý × vốn điều lệ ÷ 10.000) + nợ ròng + cổ đông không kiểm soát;
  - EBITDA = LNTT + lãi vay + khấu hao, cộng 4 quý.
- **Trung vị** của 20 quý trước quý mới nhất (5 năm). Cần ít nhất 12 quý.
- **Giá** = (trung vị × EBITDA 4 quý gần nhất − nợ ròng − cổ đông không kiểm soát) ÷ số cổ phiếu của Định giá tham khảo.
- **Khi không tính được thì ghi lý do**:
  - dưới 12 quý;
  - EBITDA 4 quý không dương;
  - thiếu số để tính nợ ròng;
  - nợ ròng lớn hơn EV theo trung vị.
- **Đếm ngày 16/12/2026**:
  - 41/42 mã thường ra giá; 1 mã có EBITDA 4 quý không dương.
  - So với sau bước 1, có 13 mã đổi kết luận.
  - Kết luận sau cả hai bước: 24 rẻ, 22 hợp lý, 10 đắt.

## 3. DCF ngược và bảng độ nhạy

Hiện trên trang mã, dưới dòng ROIC so với WACC. **Không** tính vào giá hợp lý. Chủ sở hữu đã duyệt.

**Vì sao không dùng DCF làm giá hợp lý**
- Bài 4.1.2 cảnh báo: lãi suất chiết khấu có độ nhạy rất cao, và việc dự phóng mang nhiều yếu tố chủ quan.
- Dò ngày 16/12/2026 với FCFF bình quân 3 năm, WACC và tăng trưởng 5%: giá trị DCF chia vốn hóa có trung vị 1,84 lần, phân vị 75% là 3,86 lần. 17/42 mã có FCFF bình quân không dương.

**Các số dùng**
- **FCFF** = bình quân 3 năm gần nhất của dòng FCFF trong Bảng số tài chính (CFO + lãi vay × (1 − thuế/LNTT) + capex). Cần đủ 3 năm.
- **EV theo giá** = vốn hóa mới nhất VNDirect (lấy trong `beta-sync`) + nợ ròng + cổ đông không kiểm soát của quý mới nhất.
- **Tăng trưởng ngầm định** g = (EV × WACC − FCFF) ÷ (EV + FCFF). Đây là mức FCFF phải tăng đều mãi mãi để giá hôm nay đúng bằng giá trị DCF (mô hình Gordon).
- **Bảng độ nhạy**: giá trị vốn chủ theo DCF chia vốn hóa hiện tại.
  - Hàng: WACC − 1 điểm, WACC, WACC + 1 điểm. Cột: tăng trưởng − 1 điểm, tăng trưởng, tăng trưởng + 1 điểm.
  - Tăng trưởng gốc lấy từ Cài đặt (tăng trưởng dài hạn). MCP dùng 5%.
  - Ô có WACC không lớn hơn tăng trưởng thì để trống.

**Khi không tính được thì ghi lý do**
- thiếu FCFF của 3 năm;
- FCFF bình quân không dương;
- chưa có WACC;
- chưa có vốn hóa;
- thiếu số để tính nợ ròng.

**Đếm ngày 16/12/2026** (ERP Damodaran, 56 mã đang theo dõi)

| Kết quả | Số mã |
| :-- | --: |
| Tính được | 22 |
| FCFF bình quân 3 năm không dương | 17 |
| Thiếu FCFF đủ 3 năm (14 ngân hàng, chứng khoán, bảo hiểm và 2 mã thường) | 16 |
| Chưa có WACC | 1 |

Với 22 mã tính được: tăng trưởng ngầm định trung vị 1,9%; 6 mã âm; 6 mã trên 5%.

**Thiếu FCFF: lý do ghi theo từng năm** (bổ sung 16/12/2026)
- Thiếu năm: lý do nêu đang có báo cáo của mấy năm.
- Năm không có FCFF: lý do nêu năm đó và một trong ba nguyên nhân:
  - báo cáo năm thiếu dòng nào (lưu chuyển tiền HĐKD, tiền chi mua sắm TSCĐ, chi phí lãi vay, thuế TNDN, LNTT);
  - năm đó lỗ trước thuế, nên không có thuế suất;
  - thuế TNDN ÷ LNTT nằm ngoài khoảng 0–100%.
- Không tự cộng 4 quý để thay cho báo cáo năm bị thiếu, và không tự đặt thuế suất cho năm lỗ.
- Hai doanh nghiệp thường thuộc trường hợp này (đếm ngày 16/12/2026):
  - một mã lỗ trước thuế năm 2024;
  - một mã có báo cáo năm 2023 trên VNDirect chỉ gồm 12 dòng phụ, dù 4 quý của năm 2023 vẫn đủ số.

**Năm lỗ tính thuế suất 0%** (chủ sở hữu, 16/12/2026)
- FCFF của kỳ có LNTT ≤ 0 lấy thuế suất 0%: lỗ thì không nộp thuế, lãi vay không có lá chắn thuế, nên cộng lại toàn bộ lãi vay.
- Áp dụng ở mọi nơi dùng FCFF:
  - dòng FCFF và lợi suất FCFF trong Bảng số tài chính, theo năm và theo quý;
  - DCF ngược (`nam_lo` nêu các năm lỗ, câu trên trang ghi "năm lỗ … tính thuế suất 0%");
  - MCP.
- Kỳ có lãi mà thuế ÷ LNTT nằm ngoài 0–100% thì vẫn để trống.
- Mã lỗ trước thuế năm 2024 (mục trên) nay có FCFF đủ 3 năm.

## 4. Bội số lệch ngành

Chủ sở hữu duyệt ngày 16/12/2026.

**Cách gắn cờ**
- Lấy P/E và P/B VNDirect của chính mã (lưu trong `beta-sync`, cùng nguồn và cùng ngày với các mã cùng nhóm).
- Đặt cạnh rào Tukey của nhóm So sánh ngành trên HOSE: từ Q1 − 1,5·IQR đến Q3 + 1,5·IQR. Rào dựng trên mọi bội số dương của nhóm, kể cả outlier, đúng như lúc bỏ outlier.
- Phân loại:
  - **cao bất thường**: nằm trên rào trên;
  - **thấp bất thường**: nằm dưới rào dưới;
  - **trong khoảng ngành**: còn lại.
- Áp dụng cho cả P/E và P/B.

**Không gắn cờ khi** (trang ghi lý do)
- chưa có bội số VNDirect của mã;
- bội số của mã không dương;
- nhóm có dưới 4 mã có bội số dương;
- mã không có nhóm ngành.

**Cờ hiện ở đâu**
- **Trang mã, Định giá tham khảo**: mỗi bội số một câu dưới danh sách phương án, có nhãn cảnh báo khi cao hoặc thấp bất thường.
- **Bộ lọc**: hai tiêu chí "P/E so với ngành" và "P/B so với ngành", mỗi tiêu chí có ba mức cao bất thường, trong khoảng ngành, thấp bất thường.
- **MCP**: trường `lech_nganh` trong bội số tham chiếu của `dinh_gia_ma`.

**Lưu ý**: lệch xa ngành có thể do mô hình kinh doanh khác hoặc lợi nhuận bất thường. Cờ chỉ là lời nhắc xem lại, tự nó không kết luận mã rẻ hay đắt.

**Năm thiếu dòng trong báo cáo năm: cộng 4 quý** (chủ sở hữu, 16/12/2026)
- Khi báo cáo năm trên VNDirect thiếu một trong năm dòng của FCFF (lưu chuyển tiền HĐKD, capex, lãi vay, thuế TNDN, LNTT), DCF ngược lấy tổng 4 quý của năm đó cho cả năm dòng.
- Chỉ làm vậy khi cả 4 quý đều có đủ năm dòng. Đây là phép cộng số đã công bố, không ước lượng.
- Năm cộng quý được nêu trong `nam_cong_quy`; trên trang ghi "năm … cộng 4 quý vì báo cáo năm thiếu dòng". Số quý chưa kiểm toán.
- Thiếu dù chỉ một dòng ở một quý thì vẫn ghi lý do thiếu như trước.
- Chỉ áp dụng cho DCF ngược. Bảng số tài chính vẫn để trống năm đó.
- Đếm ngày 16/12/2026: 1 mã (năm 2023) nay tính được DCF ngược, nâng số mã tính được từ 22 lên 23.

**Ngân hàng, chứng khoán, bảo hiểm** (16/12/2026)
- Mã có báo cáo ở `statements-financial` và không có báo cáo doanh nghiệp thường thì DCF ngược ghi: "DCF ngược theo FCFF không áp dụng cho ngân hàng, chứng khoán, bảo hiểm: vay và giữ tiền của khách là hoạt động kinh doanh".
- Câu này thay cho lý do "mới có báo cáo của 0 năm", vốn dễ hiểu nhầm là thiếu dữ liệu.
- Áp dụng cho 14 mã. Cùng lý do hiện ở Bộ lọc (Tăng trưởng ngầm định) và MCP.

**P/B cao vì ROE cao** (chủ sở hữu, 16/12/2026)
- Rà 10 mã có P/B cao bất thường: 9 mã có P/E vẫn trong khoảng ngành. Vì P/B ≈ P/E × ROE, P/B cao của các mã này là do ROE cao hơn ngành.
- Quy tắc mới:
  - P/B trên rào, P/E trong khoảng hoặc thấp, và ROE ngầm định (P/B ÷ P/E) cao hơn trung vị ROE ngầm định của nhóm (các mã có cả hai bội số dương) → mức `high_roe`, nhãn "Cao vì ROE cao hơn ngành".
  - Mức này không tô đỏ ở Ma trận tín hiệu và không có nhãn cảnh báo trên trang mã.
  - Bộ lọc có thêm giá trị này cho tiêu chí "P/B so với ngành".
  - MCP trả thêm `roe_ngam_dinh` và `roe_trung_vi_nhom`.
- P/E cũng cao bất thường, hoặc ROE ngầm định không cao hơn nhóm → vẫn là cao bất thường.
- Đếm ngày 16/12/2026: P/B cao bất thường giảm từ 10 xuống 1 mã (mã đó có P/E cũng cao bất thường); 9 mã thành "cao vì ROE cao".
- Lưu ý: một mã có P/B gấp 4,6 lần rào trên vẫn được xếp "cao vì ROE cao", vì nhóm của nó có 52 mã với P/E phân tán rộng nên P/E 43 vẫn nằm trong rào.

**Rào Tukey trên thang log** (chủ sở hữu, 16/12/2026; áp dụng cả khi bỏ outlier lẫn khi gắn cờ lệch ngành)
- Rào = exp(Q1 − 1,5·IQR) đến exp(Q3 + 1,5·IQR), tính trên logarit của các bội số dương, làm tròn 4 chữ số.
- Lý do: bội số định giá luôn dương và xiên phải. Rào tuyến tính trước đây có rào dưới âm ở nhiều nhóm và cắt đuôi phải quá tay.
- Đếm ngày 16/12/2026 (56 mã):

| | Trước | Sau |
| :-- | --: | --: |
| Outlier bị bỏ (P/E + P/B) | 210 | 98 |
| P/E cao bất thường | 4 | 3 |
| P/E thấp bất thường | 1 | 2 |
| P/B cao bất thường | 1 | 1 |
| P/B cao vì ROE cao | 9 | 4 |
| P/B thấp bất thường | 0 | 1 |

- Trung vị cùng ngành dịch lên khi giữ lại thêm mã. 3/4 số trường hợp dịch dưới 5%; 8/112 trường hợp dịch trên 10%, cao nhất 33%. Giá hợp lý theo P/E, P/B cùng ngành tăng theo.
- Một nhóm 52 mã có P/E phân tán rất rộng (rào trên trên thang log là 195), nên mã có P/B 9,7 và P/E 43 trong nhóm đó vẫn được xếp "cao vì ROE cao".

**Nhóm phân tán rộng** (chủ sở hữu, 16/12/2026)
- Độ phân tán = Q3 ÷ Q1 của các bội số dương trong nhóm (cần ít nhất 4 mã).
- Trên 3 lần thì cờ lệch ngành của bội số đó không xếp mức. Trang ghi "nhóm phân tán rộng (Q3/Q1 = … lần, trên 3), so sánh kém tin cậy". Bộ lọc và Ma trận tín hiệu đếm mã đó là thiếu, kèm lý do.
- Phương án P/E (P/B) cùng ngành vẫn tính vào giá hợp lý, kèm nhãn "Nhóm phân tán rộng, Q3/Q1".
- P/B cao bất thường mà P/E mang nhãn phân tán thì không giải thích bằng ROE được, nên vẫn là cao bất thường.
- MCP trả thêm `q3_q1` và `phan_tan_rong`.
- Đếm ngày 16/12/2026 (21 nhóm, 56 mã):
  - 6 nhóm phân tán theo P/E và 2 nhóm theo P/B;
  - số mã mang nhãn: P/E 20, P/B 9;
  - còn xếp mức theo P/E: cao 3, thấp 2, trong khoảng 28;
  - còn xếp mức theo P/B: cao 2, cao vì ROE 3, thấp 1, trong khoảng 38.

**Kết luận rẻ/đắt sau khi chuyển rào sang thang log** (đếm ngày 16/12/2026)
- Đếm theo Cài đặt định giá của chủ sở hữu, trên 56 mã. Chỉ đếm, không in tên mã.

| Kết luận | Rào tuyến tính | Rào log |
| :-- | --: | --: |
| Rẻ | 14 | 16 |
| Hợp lý | 32 | 30 |
| Đắt | 10 | 10 |

- 2 mã đổi từ Hợp lý sang Rẻ, vì trung vị P/E, P/B cùng ngành dịch lên khi giữ lại thêm mã ở đuôi phải. Không mã nào chuyển sang Đắt.

**Rà nhóm phân tán** (16/12/2026; chủ sở hữu giữ ngưỡng 3)
- Năm nhóm phân tán theo P/E (7, 8, 14, 29 và 52 mã) đều đã ở ICB cấp 4, nên không thu hẹp được. Q3/Q1 của các nhóm này từ 3,54 đến 4,75.
- Nhóm phân tán theo P/B duy nhất ở ICB cấp 3 (16 mã), Q3/Q1 3,47.
- Ngưỡng 3,5 chỉ bỏ nhãn của nhóm P/B này; nhãn P/E vẫn ở 17 mã.
- Ngưỡng 4 trả nhóm 52 mã về xếp mức cao/thấp, tức đúng trường hợp so sánh kém tin cậy mà nhãn này nhằm tránh.

**P/E cao vì lợi nhuận 4 quý giảm mạnh** (chủ sở hữu, 16/12/2026)
- Rà 4 mã có cờ cao bất thường: không mã nào bị gắn cờ vì giá. Hai ngân hàng có P/E 147 và 86 vì quý 4/2025 lỗ làm lợi nhuận 4 quý tụt.
- Quy tắc mới:
  - P/E trên rào, và LNST công ty mẹ 4 quý liên tiếp gần nhất dưới 50% bình quân 3 năm gần nhất → mức `high_drop`, nhãn "Cao vì lợi nhuận 4 quý giảm mạnh".
  - Số lấy từ báo cáo đã lưu: `statements`, hoặc `statements-financial` với ngân hàng, chứng khoán, bảo hiểm. Thiếu quý, hoặc bình quân không dương, thì không xét.
  - Mức này không tô đỏ ở Ma trận tín hiệu và không có nhãn cảnh báo trên trang mã.
  - Bộ lọc có thêm giá trị này cho tiêu chí "P/E so với ngành".
  - MCP trả thêm `loi_nhuan_4_quy_so_binh_quan_3_nam`.
- Cờ P/B xét riêng, không phụ thuộc lợi nhuận. Điều kiện "P/B trong khoảng" đã nêu khi hỏi được bỏ, vì lợi nhuận tụt chỉ làm méo P/E.
- Đếm ngày 16/12/2026: P/E cao bất thường từ 3 xuống 1 mã (mã còn lại có lợi nhuận 4 quý bằng 95% bình quân, nên P/E cao là thật); 2 ngân hàng thành `high_drop`.
- Hai điểm dữ liệu đã đối chiếu với báo cáo tài chính hợp nhất gốc (20/12/2026): số trong kho đúng, không sửa gì.
  - STB, lợi nhuận sau thuế quý 2/2026 là 1.346.691 triệu đồng, quý 3/2026 là 1.346.682 triệu đồng: gần bằng nhau nhưng không trùng. Trước thuế khác nhau (2.029.891 và 1.757.323), thuế cũng khác (683.200 và 410.641).
  - VIC, lợi nhuận sau thuế của công ty mẹ quý 3/2026 là 22.354.112 triệu đồng, gấp 1,97 lần cả năm 2025 (11.349.934). Lợi nhuận gộp quý 3/2026 là 49.447.377, cùng kỳ lỗ gộp 5.506.283.
  - BSR cũng vậy: quý 3/2026 là 8.968,0 tỷ, gấp 1,72 lần cả năm 2025 (5.213,6 tỷ), khớp báo cáo gốc.
