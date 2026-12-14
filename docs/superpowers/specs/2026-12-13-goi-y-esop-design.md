# Gợi ý đợt ESOP từ tin công bố — thiết kế

Ngày: 13/12/2026. Tiếp theo Sổ ESOP nhập tay (`2026-12-13-so-esop-design.md`): sổ chỉ có số khi chủ sở hữu nhập, nên cần biết mã nào đã
phát hành ESOP để nhập. Chủ sở hữu chọn: hiện trong Sổ ESOP và trên bảng Định giá.

## Đã dò (13/12/2026)

- API công khai VNDirect `v4/news` lọc được theo `tagCodes` và `newsType`: các loại `issue`, `os`, `charter`, `resolutions` chứa tin
  ESOP (nghị quyết HĐQT, thông báo phát hành, báo cáo kết quả phát hành, điều lệ cập nhật sau phát hành), một trang 100 tin đủ khoảng
  3–4 năm với đa số mã. Tiêu đề nêu rõ ESOP ("ESOP", "chương trình lựa chọn cho người lao động", "CBNV"); nội dung tin thì nhắc người
  lao động ở cả tin không liên quan, nên chỉ đọc tiêu đề.
- 56 mã đang theo dõi: 23 mã có tin ESOP từ 01/01/2024, 20 mã có báo cáo kết quả phát hành (191 tin; tiêu đề "Báo cáo kết quả đợt phát
  hành" cũng là kết quả).

- 14/12/2026: tin nghị quyết và thông báo phát hành cổ phiếu trả cổ tức kèm ESOP mang loại `dividend` (KDH, 18/09/2026: "Nghị
  quyết HĐQT, Thông báo số 147, 148 PHCP để trả cổ tức và ESOP"), nên KDH không có tin ESOP nào dù đã phát hành 2026. Chủ sở hữu chọn lấy
  thêm các loại `dividend` và `listed` (tin niêm yết bổ sung, thay đổi đăng ký niêm yết); vẫn chỉ giữ tin có tiêu đề nhắc ESOP.

## Thiết kế

- **Lấy:** lệnh `esop-news-sync`, lượt 20:00 trước văn bản công bố (giới hạn 5 phút): mỗi mã đang theo dõi một hoặc vài lần gọi (lật
  trang tới khi trang ngắn hơn 100, tối đa 10 trang), tin từ 01/01 của năm cách 2 năm, giữ tin có tiêu đề nhắc ESOP vào
  `data/esop-news/<MÃ>.json`: ngày, tiêu đề, loại (kết quả phát hành, thông báo phát hành, nghị quyết, tin khác), đường dẫn tin và tệp
  đính kèm. Một mã lỗi thì giữ bản đã lưu. Không lấy số nào từ tin.
- **Gợi ý:** năm có báo cáo kết quả phát hành mà Sổ ESOP chưa có đợt nào (một đợt phủ năm tài chính ghi trong sổ và năm của ngày phát hành).
- **Năm chưa thấy kết quả (chủ sở hữu, 14/12/2026):** năm có nghị quyết hoặc thông báo phát hành nhắc ESOP mà năm đó và năm sau không có
  báo cáo kết quả nhắc ESOP, và sổ chưa có đợt nào, cũng là gợi ý (loại `chua_ket_qua`), câu nhắc yêu cầu xem văn bản gốc vì đợt có thể
  đã dừng. Lý do: báo cáo kết quả của KDH năm 2026 có tiêu đề "báo cáo kết quả đợt phát hành CP", không nhắc ESOP, trên cả VNDirect và
  HOSE. Đã dò tin HOSE (`api.hsx.vn/n/api/v1/1/news/securities/<id>/0`) trên 56 mã từ 01/01/2024: chỉ thêm 1 năm có báo cáo kết quả so
  với VNDirect, nên không lấy. Nhãn định giá chỉ dùng năm có báo cáo kết quả. Chạy thử với sổ trống: 7 năm mới ở 7 mã.
- **Công văn UBCKNN (chủ sở hữu, 14/12/2026):** tiêu đề có "công văn" hoặc "đã nhận được tài liệu" là tin khác, dù nhắc "báo cáo kết quả
  phát hành" (công văn xác nhận đã nhận báo cáo, không phải báo cáo). Sổ trống: 8 tin đổi loại; năm có kết quả 36 → 35, năm chưa thấy
  kết quả 7 → 9.
- **Sổ ESOP (hồ sơ mã):** khung nhắc từng năm cần nhập kèm ngày báo cáo kết quả; danh sách tin (thu gọn) với loại, liên kết tin và tệp.
- **Định giá:** nhãn "Chi phí ESOP lớn so với lợi nhuận" có cả ở mã chưa nhập sổ nhưng có năm cần nhập trong 3 năm gần nhất: chưa đánh
  giá, ghi "có tin kết quả phát hành ESOP trên VNDirect nhưng Sổ ESOP chưa có đợt nào của năm này". Mã đã nhập sổ mà còn năm thiếu: vẫn
  bật nếu năm đã nhập vượt 10% LNST, không thì chưa đánh giá. Công cụ MCP không có (gắn với sổ cá nhân).

## Không làm

- Không đọc tệp đính kèm hay điền số tự động; không gửi Telegram.
