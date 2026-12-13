# Doanh thu dồn vào quý 4 và Quý 4 cứu cả năm — thiết kế

Ngày: 13/12/2026. Đề xuất 3 của kaizen từ bài "Behind the Numbers" buổi 2 (Long Phan, kế toán điều tra): ca Công ty X (hóa đơn 100 tỷ
xuất đúng ngày 31/12, doanh thu cả năm từ 30 lên 130 tỷ) và ca YEG 2021 (360 tỷ doanh thu tài chính trong quý 4 cứu năm thứ ba khỏi lỗ).
Chủ sở hữu chọn làm ngày 13/12/2026.

## Đối chiếu bài giảng (VNDirect, báo cáo quý YEG 2021)

- Quý 4/2021: doanh thu tài chính 360,4 tỷ; phải thu ngắn hạn khác 753,2 tỷ (bài: "vọt từ 484 lên 753 tỷ"; cuối quý 1/2021 là 473,8 tỷ).
- Lợi nhuận sau thuế: quý 1 −52,5, quý 2 −144,2, quý 3 −56,8, quý 4 281,3 tỷ; cả năm 27,8 tỷ. Bài ghi "LNTT cả năm 27 tỷ"; số đó là
  lợi nhuận sau thuế (LNTT cả năm 91,4 tỷ).
- Doanh thu quý 4 của YEG chỉ 22% cả năm: ca này do nhãn "Quý 4 cứu cả năm" bắt, không phải nhãn tỷ trọng doanh thu.

## Thiết kế

Hai nhãn trong Chất lượng báo cáo, chỉ công ty phi tài chính, từ báo cáo quý VNDirect đã lưu (`data/statements/<MÃ>.json`). Năm xét là
năm gần nhất có đủ 4 quý.

- **`q4_revenue` "Doanh thu dồn vào quý 4":** tỷ trọng doanh thu thuần quý 4 trong cả năm, so với trung vị tỷ trọng đó của chính mã trong 5
  năm trước (cần ít nhất 3 năm đủ 4 quý; quý nào doanh thu không dương thì năm đó không tính). **Báo khi cao hơn trung vị từ 10 điểm %**
  (chủ sở hữu chọn; mã có mùa vụ quý 4 sẵn không bị đánh dấu). Chi tiết ghi doanh thu quý 4, cả năm, tỷ trọng từng năm trước, và phải thu
  khách hàng cuối năm so với cuối quý 3 (doanh thu ghi cuối năm chưa thu tiền thì nằm ở đây).
- **`q4_rescue` "Quý 4 cứu cả năm":** **báo khi tổng lợi nhuận sau thuế ba quý đầu âm mà cả năm dương** (chủ sở hữu chọn: mọi trường hợp).
  Chi tiết ghi lỗ 9 tháng, lãi quý 4, cả năm; thu nhập tài chính, lợi nhuận khác và LNTT quý 4; phải thu khác cuối năm so với cuối quý 3.
- Thiếu số thì không đánh giá, nói rõ thiếu gì. Có trên bảng Định giá và công cụ MCP `chat_luong_bao_cao`.

## Đếm trên các mã theo dõi (13/12/2026, năm 2025, 42 mã phi tài chính; chỉ đếm)

- Tỷ trọng quý 4 so với chính mã: +5 điểm 7 mã, **+10 điểm 4 mã**, +15 điểm 3 mã. Tỷ trọng tuyệt đối: ≥35% 5 mã, ≥40% 2 mã, ≥50% 1 mã.
- Quý 4 cứu cả năm: **1 mã** năm 2025 (0 mã nếu chỉ tính khi lãi quý 4 đến từ thu nhập tài chính và lợi nhuận khác); 5 trường hợp trong
  2016–2025.

## Không làm

- Không kết luận doanh thu khống; chỉ là điểm cần đọc thuyết minh và báo cáo quý 4.
- Không xét công ty có năm tài chính không trùng năm dương lịch khác đi (quý theo cách VNDirect ghi).
