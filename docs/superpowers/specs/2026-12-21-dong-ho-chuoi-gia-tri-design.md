# Đồng hồ đầu tư → Chuỗi giá trị (Chu kỳ ngành bước 4, MAI buổi 5), 21/12/2026

Chủ sở hữu duyệt 21/12/2026. Bước 4 của [2026-12-20-chu-ky-nganh-mai-b05-design.md](2026-12-20-chu-ky-nganh-mai-b05-design.md).

## Mục đích

Kiểm tra chéo: bài nói pha này những ngành nào hưởng lợi; số liệu đầu vào – đầu ra hiện tại của chuỗi giá trị các ngành đó có ủng hộ không. Chỉ đối chiếu, không dự báo, không gợi ý tỷ trọng.

## Cách nối

- Ngành bài nêu cho mỗi pha là các ngành ICB cấp 2 của Đồng hồ đầu tư (`PHASES[...]["nganh"]`); mỗi chuỗi trong `config/value-chains.json` có `icb` cùng tên. Không thêm bảng đối chiếu.
- Mỗi ngành: số năm ngành hơn thị trường trong các năm của pha (cùng ô của bảng Đồng hồ), và mọi chuỗi có `icb` đó: đã duyệt hay chưa, nhận định tổng (chỉ chuỗi đã duyệt), tỷ trọng tốt · xấu · trung tính · chưa đánh giá (như trang Chuỗi giá trị), và tên các yếu tố đang tốt, đang xấu. Ngành không có chuỗi ghi "chưa có chuỗi giá trị".
- Pha mặc định: pha của quý gần nhất, hoặc pha nó nghiêng về (ghi rõ "nghiêng", không phải pha đã xếp); không có quý nào thì không chọn sẵn pha nào. Ba pha còn lại chọn được.

## Nơi hiện

- Trang Vĩ mô, trong Đồng hồ đầu tư, khối "Pha hiện tại → chuỗi giá trị", nút chọn pha.
- `GET /internal/macro/clock` thêm `chuoi_theo_pha`; MCP `dong_ho_dau_tu` thêm cùng phần đó, tên chuỗi và yếu tố che mã và tên doanh nghiệp như `chuoi_gia_tri`. Không nêu mã nào thuộc chuỗi.

## Cách làm đã cân nhắc

- Chỉ pha hiện tại: gọn nhưng không xem trước được khi chuyển pha. Cả bốn pha, mặc định pha hiện tại (chọn): giữ mục đích kiểm tra chéo và xem được pha kế.
- Huy hiệu pha trên trang Chuỗi giá trị: rải rác, khó so các ngành cùng pha; không làm.
