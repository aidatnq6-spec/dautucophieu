# Phân tích DuPont: hai nhân tố, so với ngành, cho Claude

Kaizen từ bài "Phân tích DuPont và mô hình DuPont" (Đọc BCTC, Phần II-I, Long Phan). Chủ sở hữu chọn cả ba bước và gắn nhãn vàng khi ROE
cao hơn ngành chủ yếu nhờ đòn bẩy (22/12/2026).

## Vì sao
- Bài: ROE = ROA × đòn bẩy (2 nhân tố) = biên ròng × vòng quay tài sản × đòn bẩy (3 nhân tố); đòn bẩy bằng 1 thì ROE bằng ROA, lớn hơn 1
  thì đòn bẩy "bẩy" ROE lên; DuPont là khung nối các bộ chỉ số sinh lời, hoạt động, cấu trúc vốn và thanh khoản.
- Đã có trước (CGBA buổi 1, 14/12/2026): nhóm Phân rã ROE (DuPont) của Bảng số tài chính với ba nhân tố trên số bình quân và nhân tố đổi
  nhiều nhất so với một năm trước.
- Bài không có số doanh nghiệp để khớp. Kiểm 22/12/2026: tích ba nhân tố bằng ROE của bảng ở mọi mã có đủ số (5 năm gần nhất); với số
  VNDirect của các mã cùng ngành, biên ròng 4 quý × vòng quay 4 quý ÷ vốn chủ trên tổng tài sản khớp ROAE trong 2 điểm % ở 35/42 mã.

## Bước 1: DuPont 2 nhân tố
- Nhóm Phân rã ROE thêm ba dòng sau đòn bẩy: ROA (LNST công ty mẹ ÷ tổng tài sản bình quân = biên ròng × vòng quay), ROE = ROA × đòn bẩy, và
  phần ROE do đòn bẩy thêm vào (ROE − ROA, điểm %). Tính từ các nhân tố chưa làm tròn; thiếu một nhân tố thì để trống; quý tính trên 4 quý.

## Bước 2: DuPont so với ngành
- `sector_compare.dupont_vs_sector` (doanh nghiệp thường, khối `dupont` của `so_sanh_nganh` và phần so ngành trang Định giá): biên ròng 4 quý,
  vòng quay tổng tài sản 4 quý, đòn bẩy = 1 ÷ vốn chủ trên tổng tài sản (VNDirect) của mã cạnh trung vị các mã cùng nhóm ngành có đủ ba
  nhân tố ở cùng quý (ít nhất 3). Nhân tố chính: log(mã ÷ trung vị) lớn nhất theo chiều ROE lệch trung vị. Cao hơn trung vị chủ yếu nhờ
  đòn bẩy thì gắn nhãn vàng (chủ sở hữu chọn), chỉ là nhãn, không vào điểm. Mã hoặc trung vị lỗ thì không tách, ghi lý do.
- Số thật 22/12/2026 (42 mã): cao hơn trung vị 30 (biên 21, vòng quay 6, đòn bẩy 3 có nhãn vàng), thấp hơn 12 (vòng quay 6, biên 3,
  đòn bẩy 3).

## Bước 3: DuPont cho Claude
- `bao_cao_tai_chinh` ky nam (doanh nghiệp thường) thêm `dupont` {năm: bien_rong, vong_quay, don_bay, roa, roe, don_bay_them, nhan_to_doi},
  cùng hàm với Bảng số tài chính. /dautu-ma: bảng Phân rã ROE 5 năm và câu DuPont so với ngành từ `so_sanh_nganh` (plugin 0.86.0).

## Tiếp theo 1: vay chịu lãi trong nợ phải trả
- Chủ sở hữu đồng ý (22/12/2026): ba mã có nhãn vàng không vượt ngưỡng nợ vay ÷ EBITDA hay trả lãi, và chỉ 46–64% nợ phải trả của chúng là
  vay chịu lãi. Khối `dupont` thêm `vay_tren_no` và trung vị ngành: nợ vay ÷ vốn chủ chia (tổng tài sản ÷ vốn chủ − 1), số VNDirect, khớp số
  tính thẳng từ BCTC trong 2 điểm % ở 41/42 mã. Khi nhân tố chính là đòn bẩy, câu nối thêm "vay chịu lãi chiếm X% nợ phải trả (ngành Y%),
  phần còn lại là nợ không chịu lãi như người mua trả trước, phải trả người bán"; thiếu nợ vay ÷ vốn chủ thì ghi chưa tách được.

## Tiếp theo 2: nhãn vàng khi đòn bẩy nghiêng về nợ không chịu lãi
- Chủ sở hữu chọn (22/12/2026): ROE cao hơn ngành chủ yếu nhờ đòn bẩy mà vay chịu lãi trên nợ phải trả thấp hơn trung vị ngành thì nhãn vẫn
  vàng nhưng ghi "ROE nhờ đòn bẩy, nghiêng về nợ không chịu lãi (người mua trả trước, phải trả người bán): đọc thuyết minh hai khoản này và
  doanh thu chưa thực hiện"; thiếu tỷ trọng thì giữ nhãn cũ. Số thật: 1 trong 3 mã nhãn vàng.
