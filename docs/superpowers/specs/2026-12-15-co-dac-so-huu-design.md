# Mức cô đặc sở hữu

Ngày: 15/12/2026. Nguồn ý tưởng: CGBA buổi 2 (Long Phan, 02/07/2021), mục 5.4 "Mức độ cô đặc sở hữu" và mục 5 của Checklist quản trị
8 mục. Chủ sở hữu chọn bước này (không làm định vị chiến lược Porter, ESOP tái cân bằng, checklist 8 mục lúc này) và hai ngưỡng.

## Số liệu (khối Cổ đông lớn và ban lãnh đạo, trang mã)

Từ danh sách cổ đông và ban lãnh đạo đã lưu (`data/company/<MÃ>.json`, VNDirect, đọc lại sau 30 ngày):

- Cổ đông lớn nhất: tỷ lệ lớn nhất trong danh sách.
- Cổ đông từ 5%: số cổ đông và tổng tỷ lệ; mỗi cổ đông một lần, lấy dòng công bố mới nhất (như bảng 10 cổ đông lớn nhất); kèm ngày công
  bố cũ nhất trong nhóm này.
- Lãnh đạo đang nắm: tổng tỷ lệ của ban lãnh đạo, mỗi người một lần dù có hai chức vụ.

Dòng không có tỷ lệ không được cộng. VNDirect chỉ liệt kê lãnh đạo đang nắm cổ phiếu, không gồm người có liên quan, và không có tỷ lệ
Nhà nước.

## Dấu hiệu ở Chất lượng báo cáo (bước 1 Động cơ, mọi ngành)

- "Sở hữu cô đặc quá cao": các cổ đông từ 5% cộng lại từ 80% (mốc của bài).
- "Lãnh đạo nắm ít cổ phiếu": lãnh đạo đang nắm cộng lại dưới 5%. Nguồn không liệt kê lãnh đạo nào thì tính là 0% và ghi rõ.

Chi tiết ghi số, ngày công bố cũ nhất và ngày đọc danh sách. Mã chưa lưu danh sách cổ đông (chưa mở trang mã trong 30 ngày) thì không
có hai dấu hiệu này; danh sách rỗng thì không đánh giá được. Ngày 15/12/2026, 19 mã đang theo dõi có danh sách: 2 bật cô đặc, 10 bật lãnh
đạo nắm ít (nhiều mã là ngân hàng hay có cổ đông Nhà nước, nơi lãnh đạo là người đại diện vốn; quy tắc ghi điều này).

Công cụ MCP `chat_luong_bao_cao` đọc cùng tệp công khai đó.

## Bỏ qua mã chi phối hoặc tài chính (chủ sở hữu chọn, 15/12/2026)

"Lãnh đạo nắm ít cổ phiếu" bật ở 37/56 mã theo dõi, phần lớn là ngân hàng, chứng khoán, bảo hiểm và doanh nghiệp có cổ đông chi phối, nơi lãnh đạo là người đại diện vốn. Dấu hiệu nay **không đánh giá** (trạng thái chưa đánh giá, không phải đạt) khi:

- cổ đông lớn nhất nắm từ 50%, hoặc
- mã thuộc ngành Ngân hàng, Dịch vụ tài chính, Bảo hiểm.

Ghi chú nêu lý do, kèm số lãnh đạo đang nắm và tổng tỷ lệ. Ngưỡng 5% giữ nguyên. Số mã còn xét bật: 14/56 khi đếm lúc làm. "Sở hữu cô đặc quá cao" không đổi.
