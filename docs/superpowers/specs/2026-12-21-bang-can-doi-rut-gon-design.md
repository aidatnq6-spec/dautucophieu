# Bảng cân đối rút gọn, Nguồn và sử dụng vốn, Tài sản dài hạn tăng mà doanh thu chưa theo (21/12/2026)

Kaizen từ bài "Bảng cân đối kế toán và bản chất tài chính doanh nghiệp" (Đọc BCTC, Phần I, Long Phan). Chủ sở hữu chọn cả ba bước.

## Vì sao
Bài chia bảng cân đối thành bốn khối: tài sản ngắn hạn (vốn lưu động, phục vụ OPEX), tài sản dài hạn (công suất, kết quả của CAPEX), nợ phải
trả (D) và vốn chủ (E); bảng là ảnh chụp một thời điểm nên phải đặt cạnh đầu năm và các năm trước (cách bài soi Vinamilk). Ứng dụng đã có D/E,
cơ cấu vốn so ngành, Vốn ngắn hạn tài trợ tài sản dài hạn, XDCB dở dang, vòng quay tổng tài sản, nhưng chưa có bảng bốn khối có tỷ trọng và
biến động, chưa trả lời "tài sản tăng thêm được tài trợ bằng gì", và chưa nối CAPEX với doanh thu.

## Nguồn (thử 21/12/2026)
- Số năm VNDirect đã lưu (`data/statements/`, `years`). Thêm dòng Phải trả người bán: 13120 (ngắn hạn), 13310 (dài hạn), tên kiểm trong
  `v4/financial_models` cùng ngày; `LINES_VERSION` 22, sau khi merge chạy `statements-sync --data-dir data --all`.
- VNM 2024: tổng tài sản 55.049 tỷ = nợ phải trả 18.875 tỷ + vốn chủ 36.174 tỷ.
- Kiểm tra cân đối trên 42 mã: 2 trong 3.212 kỳ lệch, đều dưới 0,1% tổng tài sản. Không làm dấu hiệu riêng; kỳ lệch ghi số lệch.
- Ngân hàng, công ty chứng khoán, bảo hiểm có mẫu bảng riêng: trả thiếu kèm lý do.

## Bước 1: Bảng cân đối rút gọn
- `market/balance_sheet.py`, `balance_summary(record, so_nam=5)`: các năm gần nhất (tăng dần), khối tài sản ngắn hạn (tiền, đầu tư tài chính
  ngắn hạn, phải thu ngắn hạn, hàng tồn kho, khác), tài sản dài hạn = tổng tài sản − tài sản ngắn hạn (TSCĐ hữu hình + thuê tài chính + vô
  hình, XDCB dở dang, BĐS đầu tư, đầu tư tài chính dài hạn, lợi thế thương mại, khác), nợ ngắn hạn (vay, phải trả người bán, người mua trả
  trước, khác), nợ dài hạn (vay, khác), vốn chủ (vốn góp, thặng dư, LNST chưa phân phối, lợi ích cổ đông không kiểm soát, quỹ và vốn chủ khác).
- Mỗi dòng: số từng năm, tỷ trọng trên tổng tài sản, thay đổi so với năm trước (số và %). Dòng "khác" là phần còn lại của khối, chỉ tính khi
  có đủ các dòng con; thiếu dòng nào thì để trống, không đoán.
- Kỳ không cân (tổng tài sản ≠ nợ phải trả + vốn chủ + lợi ích cổ đông thiểu số ngoài vốn chủ trước 2015) ghi số lệch.
- Trang mã (khung "Bảng cân đối rút gọn") và công cụ MCP `can_doi_ke_toan`.

## Bước 2: Nguồn và sử dụng vốn
- `sources_uses(record, so_nam=3)` (cùng tệp): mỗi năm so cuối năm trước, thay đổi của từng dòng con ở bước 1. Tài sản tăng hay nợ, vốn chủ
  giảm là sử dụng; tài sản giảm hay nợ, vốn chủ tăng là nguồn; xếp từ lớn xuống, kèm % của bên đó. Tổng hai bên chỉ có khi đủ mọi dòng ở cả
  hai năm; thiếu dòng nào thì liệt kê tên dòng (`thieu`).
- `tong_hop`: thay đổi vốn lưu động (tài sản ngắn hạn), công suất (tài sản dài hạn), nợ vay (vay ngắn và dài hạn), chiếm dụng (phải trả người
  bán ngắn hạn, người mua trả trước ngắn hạn), lợi nhuận giữ lại (LNST chưa phân phối), góp vốn (vốn góp và thặng dư).
- Ghi rõ là thay đổi số dư cuối năm, không phải dòng tiền (TSCĐ sau khấu hao; cổ tức bằng cổ phiếu chỉ chuyển LNST chưa phân phối sang vốn
  góp); phải trả người bán dài hạn nằm trong Nợ dài hạn khác.
- Trang mã: dưới Bảng cân đối rút gọn, năm mới nhất trước; công cụ `can_doi_ke_toan` (tối đa 5 năm).

## Bước 3: Tài sản dài hạn tăng mà doanh thu chưa theo
- Dấu hiệu `long_assets_outpace_revenue` của Chất lượng báo cáo (bước 4 Biến đổi tài sản, cạnh XDCB dở dang): tài sản dài hạn (tổng tài sản −
  tài sản ngắn hạn) năm gần nhất gấp từ 1,5 lần năm cách đó 3 năm, và doanh thu thuần tăng chậm hơn từ 30 điểm % trở lên. Chủ sở hữu chọn
  ngưỡng này (21/12/2026; 7/42 mã bật; ×2 và 50 điểm: 6/42; ×1,3 và 20 điểm: 9/42; 2 năm, ×2: 2/41).
- Thiếu một trong hai năm, hoặc tài sản dài hạn, doanh thu năm đầu không dương: không đọc, ghi lý do.

## Ngân hàng (chủ sở hữu yêu cầu, 21/12/2026)
- Mẫu TT49 (VNDirect model 101), tên dòng kiểm trong `v4/financial_models` cùng ngày; `FIN_LINES_VERSION` 6, sau khi merge chạy
  `statements-sync --data-dir data --all`. VCB 2024: tổng tài sản 2.085.874 tỷ = nợ 1.889.664 tỷ + vốn chủ 196.209 tỷ (lệch 1 tỷ do làm tròn).
- Không chia ngắn hạn, dài hạn. Tài sản: tiền mặt, tiền gửi NHNN, tiền gửi và cho vay TCTD khác, chứng khoán (kinh doanh + đầu tư), cho vay
  khách hàng sau dự phòng, góp vốn dài hạn + TSCĐ + BĐS đầu tư, tài sản khác (phần còn lại). Nợ: Chính phủ và NHNN, tiền gửi và vay TCTD khác,
  tiền gửi khách hàng, giấy tờ có giá, nợ khác (phần còn lại). Vốn chủ: vốn góp, thặng dư, các quỹ, LNST chưa phân phối, cổ đông không
  kiểm soát, khác.
- Nguồn và sử dụng vốn cùng cách; tóm tắt: cho vay khách hàng, chứng khoán (sử dụng); tiền gửi khách hàng, NHNN và TCTD, giấy tờ có giá,
  lợi nhuận giữ lại, góp vốn (tài trợ). Nhãn tóm tắt đi kèm số (`tong_hop_nhan`). Năm chưa có tiền gửi khách hàng (trước lần đọc lại) thì báo thiếu.
- Công ty chứng khoán: mục dưới. Bảo hiểm: vẫn báo mẫu riêng, chưa dựng.

## Công ty chứng khoán (chủ sở hữu yêu cầu, 21/12/2026)
- Mẫu TT334 (VNDirect model 89), tên dòng kiểm trong `v4/financial_models` cùng ngày; `FIN_LINES_VERSION` 7, sau khi merge chạy
  `statements-sync --data-dir data --all`. SSI 2024: tổng tài sản 73.507 tỷ = nợ 46.681 tỷ + vốn chủ 26.827 tỷ.
- Dòng 11210 VNDirect đặt tên "Đầu tư ngắn hạn" là FVTPL: cùng HTM (412320), cho vay (700001), AFS (700002) và dự phòng (11290) cộng đúng
  11200 ở cả 30 năm từ 2016 của 3 công ty đang theo dõi; nhãn ghi rõ tên VNDirect. LNST chưa phân phối = đã thực hiện (700034) + chưa thực
  hiện (700035) ở cả 30 năm.
- Tài sản ngắn hạn: tiền, FVTPL, HTM, cho vay (ký quỹ, ứng trước), AFS, phải thu, khác (gồm dự phòng); tài sản dài hạn: đầu tư tài chính dài
  hạn, khác. Nợ ngắn hạn: vay, phải trả hoạt động giao dịch chứng khoán, khác; nợ dài hạn: vay, khác. Vốn chủ: vốn góp, thặng dư, LNST đã thực
  hiện, chưa thực hiện, cổ đông không kiểm soát, khác.
- Nguồn và sử dụng vốn: tài sản tài chính, cho vay (sử dụng); nợ vay, lợi nhuận giữ lại, góp vốn (tài trợ); ghi FVTPL đổi cả vì giá thị trường.
  Năm chưa có dòng cho vay (trước 2016 hay trước lần đọc lại) thì không đưa vào.

## Cổ phiếu từ vốn chủ trong Nguồn và sử dụng vốn (chủ sở hữu yêu cầu, 22/12/2026)
- Vì sao: VCB 2025 hiện "góp vốn +27.666 tỷ, lợi nhuận giữ lại −10.480 tỷ" trong khi vốn góp tăng đúng 49,5% là cổ tức bằng cổ phiếu, không có
  tiền góp mới.
- `sources_uses(record, so_nam, events)`: sự kiện doanh nghiệp VNDirect đã lưu (`data/events/<MÃ>.json`) loại phát hành có tiêu đề cổ tức bằng
  cổ phiếu, thưởng cổ phiếu, ngày không hưởng quyền trong năm. Các đợt cùng ngày tính trên cùng nền vốn góp (cộng tỷ lệ), khác ngày thì nhân
  dồn. Chỉ tách khi vốn góp cuối năm tăng đúng tỷ lệ đó (sai lệch tới 1%, cổ phiếu quỹ, cổ phiếu lẻ); số tách là phần tăng thật, chia cổ tức
  và thưởng theo phần mỗi đợt.
- Cổ tức: trừ khỏi góp vốn, cộng lại vào lợi nhuận giữ lại. Thưởng: thặng dư giảm ít nhất bằng phần thưởng thì đã tự trừ trong nhóm góp vốn
  và thặng dư, không đổi; không thì từ quỹ hoặc LNST (BCTC không tách) nên chỉ trừ khỏi góp vốn. Danh sách dùng, nguồn từng dòng giữ nguyên.
- Không khớp (cùng năm có đợt phát hành khác, đợt chưa ghi vào vốn góp) hay thiếu vốn góp: giữ nguyên số, `co_phieu_tu_von_chu.ghi_chu` nói
  vì sao. Mã chưa có tệp sự kiện, năm sự kiện không còn trong kho: không có ghi chú, số như trước.
- Thử trên kho (22/12/2026): 25 năm có sự kiện trong các mã có tệp sự kiện, 16 khớp và tách (1 năm có cả hai loại, thưởng từ quỹ 4, từ thặng
  dư 1), 9 không khớp. Trang mã hiện ghi chú dưới bảng năm đó; công cụ `can_doi_ke_toan` trả cùng trường.

## Các quỹ của ngân hàng trong lợi nhuận giữ lại (chủ sở hữu yêu cầu, 22/12/2026)
- Các quỹ (dự trữ bổ sung vốn, dự phòng tài chính, đầu tư phát triển) trích từ lợi nhuận: nhóm tóm tắt "lợi nhuận giữ lại (gồm các quỹ)" của
  ngân hàng gồm Các quỹ và LNST chưa phân phối; dòng Các quỹ trong danh sách nguồn, sử dụng mang nhóm `loi_nhuan_giu_lai`. Thưởng cổ phiếu từ
  quỹ hoặc LNST của ngân hàng thì cộng lại vào nhóm này. VCB 2025: lợi nhuận giữ lại 17.185 tỷ thành 28.354 tỷ.

## Không làm
Không sửa số nguồn, không ước lượng dòng thiếu, không chấm điểm cấu trúc vốn (đã có cơ cấu vốn tối ưu và so ngành).
