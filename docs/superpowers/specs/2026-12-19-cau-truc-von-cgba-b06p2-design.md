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

## Bước 3. DCF ngược theo FCFE

FCFE = lưu chuyển tiền kinh doanh − capex + vay ròng mới, chiết khấu bằng Ke, cạnh DCF ngược theo FCFF.

## Bước 4. Beta âm và DLOM

Cảnh báo beta âm ở khung nào ("kiểm tra dữ liệu"). Mã có nhãn beta kém tin cậy hiện thêm Ke + 1 điểm % (DLOM) để tham khảo; Ke chính
giữ nguyên.
