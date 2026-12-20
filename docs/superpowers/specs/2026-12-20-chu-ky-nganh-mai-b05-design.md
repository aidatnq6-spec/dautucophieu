# Tương quan ngành và Đồng hồ đầu tư (MAI buổi 5), 20/12/2026

Chủ sở hữu duyệt làm bước 1 rồi bước 2, với các nhãn và ngưỡng dưới đây. Bước 3 (đầu vào – sản xuất – đầu ra theo ngành): rà Chuỗi giá trị, bổ sung theo ba ví dụ của bài ở [2026-12-21-chuoi-gia-tri-mai-b05-design.md](2026-12-21-chuoi-gia-tri-mai-b05-design.md). Không gợi ý tỷ trọng theo pha. Cả hai phần dùng số đã có trong kho, không thêm nguồn và không ghi tệp mới.

## 1. Tương quan ngành với VN-Index (trang Thị trường)

- Mọi mã HOSE theo ngành ICB cấp 2, không phải chỉ các mã theo dõi. Mỗi phiên, mức đổi của ngành là bình quân cộng các mã có giá đã điều chỉnh ở cả hai phiên VN-Index liền nhau; phiên thiếu không được nối.
- Giá được làm mới lần lượt, nên phiên chỉ được tính khi ít nhất một nửa số mã của ngành có số. Trang ghi ngày cuối của số.
- Tương quan, beta khung 250 và 500 phiên; mức đổi bình quân trong các phiên VN-Index giảm từ 1% của 250 phiên gần nhất, cạnh VN-Index.
- Nhãn theo tương quan 250 phiên đã làm tròn hai số lẻ như trên bảng: từ 0,8 **tấn công**; tối đa 0,6 **phòng thủ**; còn lại **trung gian**. Ngành dưới 5 mã không gắn nhãn.
- `GET /internal/market/sector-correlation`, `valuation/sector_correlation.py`.

## 2. Đồng hồ đầu tư (trang Vĩ mô, dưới Bốn cú sốc cung – cầu)

- Bốn pha của bài theo hướng GDP và CPI so với kỳ trước: phục hồi (tăng, giảm), tăng nóng (tăng, tăng), đình lạm (giảm, tăng), suy thoái (giảm, giảm). Cùng ngưỡng 0,5 điểm với Bốn cú sốc; đổi dưới ngưỡng thì không xếp pha, chỉ ghi nghiêng về pha nào.
- Cạnh bảng tài sản và ngành của bài là kết quả thật: với mỗi ngành và mỗi pha, số năm ngành tăng hơn thị trường, cùng từng năm và mức chênh. Chênh là trung vị mức tăng cả năm (cuối tháng 12 so với cuối tháng 12) của các mã trong ngành trừ trung vị mọi mã HOSE; năm ngành có dưới 5 mã thì không tính.
- Tên ngành ICB gần nhất với ngành bài nêu, ví dụ thép là "Tài nguyên Cơ bản", dược là "Y tế"; trang giữ nguyên chữ của bài.
- `GET /internal/macro/clock`, `domain/investment_clock.py`.

## 3. MCP dữ liệu công khai (chủ sở hữu duyệt 20/12/2026)

- `tuong_quan_nganh` và `dong_ho_dau_tu` trả đúng số của hai trang, cùng hàm tính, kèm `nguon`. Chỉ nêu tên ngành và số mã, không nêu mã nào.
- Thiếu GDP, CPI hoặc giá thì trả `thieu` kèm lý do; riêng đồng hồ vẫn cho pha khi chỉ thiếu giá, với `ly_do_nganh`.

## Giới hạn

Mỗi pha chỉ có 2–4 năm, đa số chỉ nghiêng; thiếu các mã đã hủy niêm yết; pha của một năm chỉ biết sau khi năm kết thúc. Vì vậy chỉ là đối chiếu quá khứ, không dự báo.

## Số thật 20/12/2026

- Tương quan 250 phiên: ngân hàng 0,80 (tấn công), bất động sản 0,77, dịch vụ tài chính 0,69, điện nước và khí đốt 0,52 (phòng thủ). Bài nêu bất động sản khoảng 0,93, ngân hàng và chứng khoán 0,85–0,90, tiện ích khoảng 0,5.
- Quý III/2026: GDP +1,14 điểm, CPI −0,45 điểm: chưa rõ pha, nghiêng về phục hồi. Trong 15 năm 2011–2025 chỉ 4 năm xếp được pha (2012, 2014, 2015, 2022).
- Ngân hàng hơn thị trường 2/3 năm phục hồi và 4/4 năm tăng nóng; tiện ích 1/3 năm đình lạm nhưng 4/4 năm tăng nóng.
