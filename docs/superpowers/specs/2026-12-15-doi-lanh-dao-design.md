# Đổi lãnh đạo: báo công và tắm lớn

Ngày: 15/12/2026. Nguồn ý tưởng: CGBA buổi 3 (Long Phan), mục 2.2.

## Mục tiêu

Bài nêu hai hành vi kế toán quanh lúc đổi lãnh đạo cấp cao:
- **Báo công:** ban điều hành cũ đẩy lợi nhuận lên trước khi chuyển giao. Ví dụ trong bài là VietinBank, quý 1/2021.
- **Tắm lớn (Take a Big Bath):** ban mới trích lập dự phòng tối đa, hoặc dồn lỗ vào kỳ báo cáo đầu tiên. Ví dụ trong bài là VietinBank năm 2018.

Ngược lại, Vietcombank chủ động trích lập dự phòng từ trước, nên kết quả không bị sốc khi đổi người.

Ứng dụng tìm tin đổi Chủ tịch HĐQT hoặc Tổng Giám đốc, rồi đặt cạnh lợi nhuận của quý trước và các quý sau tin đó.

## Nguồn

Tin nhân sự VNDirect (`newsType:personnel`). Nguồn này chỉ giữ tin từ khoảng đầu năm 2024, nên không kiểm lại được ví dụ VietinBank trong bài.

Lượt chạy 20:00 (`holders-sync`) đọc tin của mọi mã đang theo dõi, từ ngày 1/1 của năm cách đây hai năm. Tiêu đề và đường dẫn được lưu vào `data/personnel-news/<MÃ>.json` (`market/personnel_news.py`). Mã nào đọc lỗi thì giữ bản đã lưu.

## Tin được tính (chủ sở hữu chọn)

Tiêu đề nhắc Chủ tịch HĐQT, Chủ tịch Hội đồng quản trị, Tổng Giám đốc hoặc Giám đốc điều hành, và có một trong các từ: miễn nhiệm, từ nhiệm, thôi giữ/đảm nhiệm/làm, đơn từ, bổ nhiệm, bầu.

Bỏ qua:
- tin về Phó Tổng Giám đốc hoặc Phó Chủ tịch;
- tin có "tái bổ nhiệm", "bổ nhiệm lại", "tái cử" hoặc "nhiệm kỳ", vì thường là cùng một người.

Khi làm, cách lọc này cho 21 tin ở 13 trong 56 mã đang theo dõi.

Tiêu đề không cho biết người được bổ nhiệm là người cũ hay người mới, nên phần quy tắc có dặn đọc tin để chắc.

## Dấu hiệu (chủ sở hữu chọn)

Nhãn `leadership_change`, tên "Đổi lãnh đạo: báo công, tắm lớn", thuộc bước 1 (Động cơ) của Chất lượng báo cáo, áp dụng cho mọi ngành.

- **Báo công:** LNST công ty mẹ của quý ngay trước quý có tin tăng từ 50% so với cùng kỳ năm trước.
- **Tắm lớn:** quý có tin hoặc quý ngay sau đó có một trong ba điều:
  - lỗ;
  - LNST công ty mẹ giảm từ 50% so với cùng kỳ;
  - với ngân hàng, chi phí dự phòng tăng từ 50% so với cùng kỳ.

Trạng thái của dấu hiệu:
- **Bật:** có ít nhất một tin mang báo công hoặc tắm lớn.
- **Không bật:** các tin đều có số nhưng không có mẫu nào.
- **Chưa đánh giá:** mọi quý cần xem đều chưa có số.
- **Không bật, ghi "Không có tin đổi Chủ tịch HĐQT hay Tổng Giám đốc từ …":** không có tin nào.
- **Không hiện dấu hiệu:** chưa lưu tin nhân sự.

Ghi chú của dấu hiệu liệt kê từng tin: ngày, tiêu đề, rồi số của từng quý, quý chưa có số thì ghi rõ.

## Số liệu dùng

LNST công ty mẹ và dự phòng theo quý lấy từ kho báo cáo tài chính (`data/statements`; ngân hàng dùng `data/statements-financial`).

Trang Định giá truyền cho mọi mã số theo quý của kho tương ứng (`services/holdings_view._quarter_records`, sửa ngày 15/12/2026): ngân hàng, công ty chứng khoán và bảo hiểm lấy từ `data/statements-financial`. Các dấu hiệu quý 4 vẫn bỏ qua ngành tài chính như trước. Công cụ MCP `chat_luong_bao_cao` đọc được cả hai kho.
