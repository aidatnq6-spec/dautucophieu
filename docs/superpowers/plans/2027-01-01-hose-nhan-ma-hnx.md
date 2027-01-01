# HOSE sau khi nhận 299 mã từ HNX: kế hoạch

**Goal:** một mã chỉ vào số của cả sàn HOSE từ ngày nó niêm yết ở HOSE. **Spec:** `docs/superpowers/specs/2027-01-01-hose-nhan-ma-hnx-design.md` (chủ sở hữu duyệt cách A, 01/01/2027).
**Architecture:** `market/hose_joined.py` giữ ngày gia nhập, hàm cắt giá và khoảng so sánh qua mốc; mọi chỗ đọc giá cả sàn gọi nó. Làm trong phiên, TDD.

## Ràng buộc
- Không đoán số, không in tên mã theo dõi; 412 mã cũ cho kết quả y như trước; `public_tools.py` chỉ nhập từ `market/`.

## Việc
- [ ] **1. Danh sách.** `hose_listing()` trả `joined: dict[str, str]` (ngày niêm yết từ `2026-12-28`). `cli.brief_snapshot_cli`: thiếu `joined` thì lấy lại, `LISTING_MAX_AGE_DAYS = 1`, lỗi nguồn hoặc danh sách rỗng thì dùng bản đã lưu, `joined` cũ được giữ lại khi mã rời danh sách. Test: `test_vndirect_data.py`, `test_brief_cli.py`.
- [ ] **2. Cắt giá.** `hose_joined.py`: `read_joined(data_dir) -> dict[str, str]`, `since_joined(rows, day)`, `crosses(first, last) -> bool`, `scope_change(data_dir) -> {"date", "tickers"} | None`. Dùng ở `sector_closes`, `services/market_breadth`, `services/index_without`, `cli.index_history_cli`. Test từng chỗ.
- [ ] **3. Rẻ như 2022.** `cheap_moments` bỏ mã trong `joined`, trả `joined_out: int`; web ghi số mã.
- [ ] **4. Ghi chú mốc.** `hose_liquidity` thêm `scope_change: bool`; `deploy.now.scope_change: bool` (cửa sổ 120 phiên); breadth `joined`. Câu chữ ở Telegram và web.
- [ ] **5.** verify, so trong bộ nhớ trước và sau, merge, cập nhật ứng dụng, nạp dữ liệu.

## Review Focus (có test ở việc tương ứng)
- Nguồn lỗi lúc làm mới: dùng bản đã lưu (1). Mã rời HOSE sau khi gia nhập: vẫn bị cắt (1). Tệp danh sách hỏng hoặc thiếu: không cắt, không lỗi (2). Ảnh chụp Bản tin cũ không có trường mới: không hiện ghi chú (4). Mã vừa vào chưa có phiên nào sau ngày gia nhập: không tính, không lỗi (2).
