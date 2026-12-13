# Hộp bánh dự phòng (Cookie Jar Reserve)

Ngày: 13/12/2026. Chủ sở hữu chọn ngưỡng và chiều cùng ngày. Đây là một dấu hiệu trong Chất lượng báo cáo, ở bước 2 (Khoanh vùng), chỉ cho ngân hàng.

## Vì sao

Behind the Numbers buổi 4, mục 2: *Cookie Jar Reserve* là trích dự phòng quá mức cần thiết trong năm thuận lợi (hoặc năm có lý do để dìm lãi), tạo một "hộp bánh" để những năm khó khăn hoàn nhập, hay trích ít đi, làm đẹp lợi nhuận.

Ví dụ trong bài là VCB năm 2021: thay Chủ tịch, đại dịch, áp lực "chi phí chính trị". Số VNDirect (dự phòng, dư nợ) và thuyết minh Vietcap (nợ theo nhóm) khớp bài:

| VCB | Bài | Nguồn |
|---|---|---|
| Cho vay khách hàng 2020 → 2021 | 839.000 → 960.000 tỷ | 839.788 → 960.750 tỷ |
| Nợ xấu nhóm 3–5 | 5.228 → 6.119 tỷ | 5.230 → 6.121 tỷ |
| Dự phòng rủi ro cho vay | 19.242 → 25.975 tỷ | 19.243 → 25.740 tỷ |
| Bao phủ nợ xấu | 424% | 421% |

Dự phòng của bài cao hơn VNDirect 235 tỷ; bài không ghi rõ lấy dòng nào, dấu hiệu dùng dòng VNDirect 412200.

## Cách đo

Phần đệm = dự phòng rủi ro cho vay khách hàng (VNDirect 412200, số dương) − nợ xấu nhóm 3–5.

- Phần đệm dương là phần dự phòng vượt nợ xấu: hộp bánh.
- Xóa nợ bằng dự phòng làm cả dự phòng lẫn nợ xấu giảm cùng một lượng, nên phần đệm không đổi: phép đo không bị việc xóa nợ làm nhiễu.
- Thay đổi phần đệm trong 4 quý là phần lợi nhuận đã cất vào hộp (dương) hoặc lấy ra khỏi hộp (âm).

Số VCB, so với lợi nhuận trước thuế cả năm: 2020 +41%, 2021 +20%, 2022 −7%, 2025 −4%.

## Nguồn

- Dự phòng (`loan_reserve`) và lợi nhuận trước thuế (`pbt`) theo quý: VNDirect đã lưu (`data/statements-financial`).
- Nợ xấu nhóm 3–5: thuyết minh Vietcap (`data/bank-notes`), chỉ khi nợ nhóm 1–5 cộng đúng bằng tổng dư nợ Vietcap ghi; quý chủ sở hữu đã nhập tay (Số liệu ngân hàng, tỷ đồng) thì dùng số nhập tay. `bank_ratio_rows` thêm khóa `bad_loans` (đồng, kèm nguồn).
- Công cụ MCP `chat_luong_bao_cao` chỉ dùng số Vietcap, không đọc số nhập tay.

## Cách tính

Quý gần nhất có cả dự phòng và nợ xấu, so với cùng quý năm trước.

- Δ = phần đệm quý đó − phần đệm cùng quý năm trước.
- Lợi nhuận trước thuế 4 quý, kết thúc ở quý đó.
- Bật khi |Δ| ≥ 20% lợi nhuận trước thuế 4 quý (chủ sở hữu chọn), theo cả hai chiều (chủ sở hữu chọn):
  - nạp hộp: Δ dương và phần đệm cuối kỳ dương;
  - rút hộp: Δ âm và phần đệm đầu kỳ dương (đã có hộp để rút).
- Phần đệm giảm khi đầu kỳ chưa có hộp (dự phòng dưới nợ xấu) không phải rút hộp: dấu hiệu tắt, chi tiết ghi rõ. Đó là dự phòng mỏng, việc của các chỉ báo chất lượng tài sản.
- Chi tiết nêu: dự phòng, nợ xấu (kèm nguồn), bao phủ, phần đệm hai kỳ, Δ và tỷ lệ so với lợi nhuận, chiều.

Không đánh giá được (không bật, không tắt), ghi rõ thiếu gì:

- Chưa có quý nào có cả dự phòng và nợ xấu nhóm 3–5.
- Thiếu dự phòng hoặc nợ xấu của cùng quý năm trước.
- Thiếu lợi nhuận trước thuế của một trong 4 quý, hoặc tổng 4 quý không dương.

## Số đếm ngày 13/12/2026

Trên 9 ngân hàng đang theo dõi có thuyết minh Vietcap, chỉ đếm:

- 4 quý gần nhất (Q3/2026 so với Q3/2025): 0 ngân hàng bật ở ngưỡng 10%, 20% hay 30%.
- Cuối năm 2019–2025 (63 năm-ngân hàng): ngưỡng 20% có 8 lần nạp, 4 lần rút; 10% có 12 và 6; 30% có 4 và 1.
