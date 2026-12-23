# Cấu trúc vốn và tỷ lệ trả cổ tức (23/12/2026)

Bài: phần 2, IV.3 "Cấu trúc vốn của doanh nghiệp – Đòn bẩy tài chính" và IV.4 "Chỉ số cấu trúc vốn HPG". Chủ sở hữu chọn làm nhóm
Nợ và đòn bẩy rồi nhóm Cổ tức và thị trường; nhãn đòn bẩy ở mốc "nợ vay ròng ÷ vốn chủ tăng 3 năm liền và còn dương", nhãn cổ tức ở mốc
"cổ tức tiền 3 năm vượt LNST công ty mẹ 3 năm".

## Đối chiếu HPG 2021 với VNDirect
- Khớp: vay ngắn hạn 43.748 (bài 43.747), vay dài hạn 13.465 (13.464), tiền 22.471, đầu tư tài chính ngắn hạn 18.236, vốn chủ 90.781
  (90.780), EBIT 39.583 (39.580), EBITDA 45.659 (45.657), chi phí lãi vay 2.526 tỷ. Nợ vay ròng ÷ EBITDA 0,36 và EBIT ÷ lãi vay 15,67 như bài.
- Bài ghi D/E 0,49 và nợ vay ròng ÷ vốn chủ 0,38, nhưng chính phép tính của bài cho 57.211 ÷ 90.780 = 0,63 (VNDirect DEBT_TO_EQUITY_AQ
  0,6302) và 16.504 ÷ 90.780 = 0,18. Số 0,49 bằng tổng nợ phải trả ÷ tổng tài sản (87.456 ÷ 178.236). Ứng dụng tính theo công thức.
- Đã có trước, không làm lại: vay ngắn hạn, dài hạn, tỷ trọng vay ngắn hạn, khả năng trả lãi (EBIT ÷ lãi vay), nợ ròng, vay ÷ vốn chủ
  (Quy mô và định giá), VNDirect DEBT_TO_EQUITY_AQ, DEBT_EBITDA, INTEREST_COVERAGE_TR, DIVIDEND_PAYOUT_TR; nhãn khả năng trả lãi thấp,
  nợ vay đến hạn lớn, vốn ngắn hạn tài trợ tài sản dài hạn, Altman; khung cấu trúc vốn tối ưu so với ngành (Định giá).
- Đếm 42 mã, năm gần nhất (chỉ đếm): D/E dưới 0,5: 23, 0,5–1: 14, 1–2: 4, từ 2: 1; nợ vay ròng ÷ vốn chủ âm (tiền ròng) 20, 0–0,5: 16,
  0,5–1: 4, từ 1: 2; nợ vay ròng ÷ EBITDA từ 3: 5, từ 4: 2; D/E tăng 3 năm liền 5; nợ vay ròng ÷ vốn chủ tăng 3 năm liền và dương 3.
  Cổ tức tiền ÷ LNST công ty mẹ: dưới 30% 19, 30–60% 12, 60–100% 7, từ 100% 2, không trả tiền 2; 3 năm cổ tức vượt LNST 3 năm 1;
  cổ tức vượt CFO 11, vượt CFO − capex khi vay tăng 19 (quá phổ biến).

## Bước 1. Cấu trúc vốn trong Bảng số tài chính
- Nhóm "Cấu trúc vốn (nợ chịu lãi)" ngay sau nhóm Nợ vay, cả năm và quý (số dư cuối kỳ): nợ chịu lãi ÷ vốn chủ (D/E), nợ vay ròng ÷
  vốn chủ, vay dài hạn ÷ vốn chủ, vay dài hạn ÷ tổng tài sản, nợ vay ròng ÷ EBITDA (quý: EBITDA 4 quý). Nợ chịu lãi như Quy mô và định
  giá: vay ngắn hạn + dài hạn + trái phiếu chuyển đổi + cổ phiếu ưu đãi phải mua lại; nợ vay ròng trừ tiền và đầu tư tài chính ngắn hạn,
  âm là tiền nhiều hơn nợ vay. Vốn chủ là tổng vốn chủ (gồm cổ đông không kiểm soát), như bài; vốn chủ hoặc EBITDA không dương thì để trống.

## Bước 2. Đòn bẩy ròng tăng 3 năm liền (Chất lượng báo cáo)
- Nhãn `leverage_rising`, bước 1 (Động cơ): nợ vay ròng ÷ vốn chủ cuối năm tăng cả 3 năm gần nhất (4 năm số liệu) và năm gần nhất còn
  dương. Thiếu vay, tiền, đầu tư ngắn hạn hay vốn chủ không dương năm nào thì không đánh giá. Chi tiết nêu chuỗi 4 năm và D/E năm gần nhất.

## Bước 3. Cấu trúc vốn cho Claude
- `bao_cao_tai_chinh` (ky nam) thêm cau_truc_von từng năm: d_e, no_rong_von_chu, vay_dai_han_von_chu, vay_dai_han_tong_tai_san,
  no_rong_ebitda, tra_lai (EBIT ÷ lãi vay); /dautu-ma trình bày cấu trúc vốn theo năm.

## Bước 4. Tỷ lệ trả cổ tức trong Bảng số tài chính
- Nhóm "Cổ tức tiền" sau Vốn chủ sở hữu, theo năm và 4 quý: cổ tức tiền đã trả (lưu chuyển tiền tệ), tỷ lệ trả cổ tức tiền (cổ tức đã
  trả ÷ LNST công ty mẹ), tỷ lệ lợi nhuận giữ lại (1 − tỷ lệ trả). LNST không dương thì để trống. Cổ tức đã trả trong năm thường là cổ tức
  của năm trước nên tỷ lệ một năm có thể lệch; cổ tức bằng cổ phiếu không có trong dòng này.

## Bước 5. Chia cổ tức vượt lợi nhuận 3 năm (Chất lượng báo cáo)
- Nhãn `dividends_over_profit`, bước 1 (Động cơ): tổng cổ tức tiền đã trả 3 năm gần nhất vượt tổng LNST công ty mẹ 3 năm đó (LNST công ty
  mẹ = LNST − cổ đông không kiểm soát). Thiếu dòng năm nào thì không đánh giá; không trả cổ tức tiền thì không bật.

## Bước 6. Cổ tức cho Claude
- `bao_cao_tai_chinh` (ky nam) thêm co_tuc từng năm: co_tuc_tien_da_tra, ty_le_tra, ty_le_giu_lai; /dautu-ma trình bày tỷ lệ trả cổ tức.

## Theo sau: Nợ vay ròng ÷ EBITDA cao (chủ sở hữu chọn nhãn riêng, mốc 3 lần, 23/12/2026)
- Nhãn `net_debt_ebitda_high`, bước 1 (Động cơ): nợ vay ròng ÷ EBITDA năm gần nhất (LNTT + lãi vay + khấu hao) từ 3 lần, hoặc còn vay ròng
  mà EBITDA không dương. Tiền và đầu tư ngắn hạn nhiều hơn nợ vay thì không bật. Đếm 42 mã: 5 (từ 4 lần: 2); không mã nào trùng 3 mã
  của Đòn bẩy ròng tăng 3 năm liền.

## Theo sau: các mã cổ tức "thiếu" (23/12/2026)
- Ba mã thiếu cổ tức đã trả và phần cổ đông không kiểm soát là công ty chứng khoán (mẫu TT334): Chất lượng báo cáo không áp nhãn doanh
  nghiệp thường cho ngành tài chính, nên không có gì để bổ sung (lần đếm đầu truyền ngành giả nên tính cả chúng).
- Một doanh nghiệp thường có năm 2023 trống vì VNDirect có hai báo cáo năm cùng năm (chốt 30/06/2023 và 31/12/2023, mỗi bản đủ dòng):
  quy tắc mâu thuẫn không chọn số. Ngày tạo của VNDirect không dùng để chọn được (nhiều kỳ thật của 2 mã ghi ngày tạo trước ngày chốt).
  Chủ sở hữu chọn giữ nguyên và ghi lý do trong chi tiết nhãn.

## Theo sau: Bảng 5 nhóm chỉ số trong /dautu-ma (chủ sở hữu chọn, 23/12/2026)
- Một bảng 5 năm thay cho năm bảng rời (sinh lợi, khả năng thanh toán, cấu trúc vốn, cổ tức tiền, chu kỳ tiền), dòng xếp theo 5 nhóm của
  bài: Khả năng thanh toán (thanh_khoan), Hoạt động (chu_ky_tien), Nợ và đòn bẩy (cau_truc_von), Sinh lợi (sinh_loi, ROA và ROE của dupont),
  Cổ tức và thị trường (co_tuc, EPS của eps_co_tuc; P/E, P/B hiện tại ghi một lần dưới bảng). Dưới bảng mỗi nhóm một câu xu hướng và các
  dấu hiệu đang bật. Chuỗi tăng trưởng và Phân rã ROE giữ mục riêng. Ngành tài chính không có các trường này: bỏ bảng. Plugin 0.96.0.

## Theo sau: Vay để chia cổ tức (chủ sở hữu chọn, 23/12/2026)
- Nhãn `borrowed_dividends`, bước 1 (Động cơ), đọc kho BCTC (data/statements, có capex): 3 năm gần nhất cổ tức tiền đã trả vượt dòng tiền
  tự do (CFO − capex), nợ vay (ngắn + dài hạn) tăng từ cuối năm trước đó ít nhất bằng phần thiếu, và cổ tức từ 30% LNST công ty mẹ 3 năm.
- Đếm 41 mã đủ dòng: cách cũ (một năm, cổ tức vượt FCF khi vay tăng) 18; cộng 3 năm 22; phần thiếu do vay bù 11; thêm tỷ lệ trả từ 30%: 3
  (từ 50%: 2), không mã nào trùng Chia cổ tức tiền vượt lợi nhuận 3 năm. Năm mâu thuẫn được nêu như các nhãn nhiều năm khác.
