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
