# Bán ra quanh đợt ESOP (tái cân bằng)

Ngày: 15/12/2026. Nguồn ý tưởng: CGBA buổi 2 (Long Phan), mục 5.3 "Kỹ thuật tái cân bằng vô hiệu hóa quy định hạn chế chuyển nhượng
ESOP": nhận cổ phiếu ESOP giá rẻ bị hạn chế 1 năm, bán ngay số cổ phiếu tự do tương ứng, tổng nắm giữ không đổi mà đã chốt tiền.
Chủ sở hữu chọn: khung 3 tháng trước đến 3 tháng sau ngày đợt ESOP; chỉ tính tin của chính người nội bộ.

## Dấu hiệu (Chất lượng báo cáo, bước 1 Động cơ, mọi ngành)

- Ngày đợt ESOP: ngày trong Sổ ESOP nhập tay, và ngày tin báo cáo kết quả phát hành ESOP của VNDirect (`data/esop-news`, loại `ket_qua`);
  chỉ các đợt trong 3 năm trước ngày đọc tin giao dịch nội bộ.
- Tin bán: tin HOSE đã lưu (`data/insider/<MÃ>.json`, VNDirect) loại "Bán" hoặc "Đăng kí bán", tiêu đề "… của người nội bộ <tên>";
  không gồm người, tổ chức có liên quan và cổ đông lớn. Trong 90 ngày trước hoặc sau ngày đợt.
- Bật khi một đợt có tin bán như vậy; tắt khi mọi đợt xem được đều không có; không đánh giá được khi khung của mọi đợt bắt đầu trước tin
  cũ nhất đã lưu ("chưa lưu tin giao dịch nội bộ đủ xa"). Không có đợt nào: tắt, ghi rõ.
- Chi tiết: từng đợt (ngày, nguồn), các tin bán (ngày, tên người nội bộ, bán hay đăng kí bán, số cổ phiếu nếu có), ngày của tin cũ nhất.
- Không có tin giao dịch nội bộ đã lưu (chưa mở trang mã trong ngày gần đây): không có dấu hiệu.

Nguồn không nói ai nhận ESOP: dấu hiệu chỉ là trùng thời điểm, cần đọc danh sách phân phối ESOP. Ngày 15/12/2026, 17 mã có tin giao
dịch nội bộ: 3 bật, 13 tắt, 1 chưa đánh giá được (chỉ với tin báo cáo kết quả). Công cụ MCP `chat_luong_bao_cao` dùng tin công khai
(không có Sổ ESOP nhập tay).
