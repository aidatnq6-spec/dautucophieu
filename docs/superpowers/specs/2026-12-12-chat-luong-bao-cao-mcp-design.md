# Công cụ MCP chat_luong_bao_cao (12/12/2026)

Chủ sở hữu chọn ngày 12/12/2026 (bước 3 của các bước tiếp theo sau M-Score và F-Score Dechow): Claude trên web, điện thoại và Desktop đọc được
Chất lượng báo cáo của một mã. Theo [spec MCP dữ liệu công khai](2026-11-26-mcp-du-lieu-cong-khai-design.md): chỉ tệp thị trường trong `data/`.

## Công cụ
- `chat_luong_bao_cao(ma)`: như khối Chất lượng báo cáo trên trang mã. `diem`: F-Score Piotroski, hoặc Điểm sức khỏe cho ngân hàng, chứng khoán,
  bảo hiểm; `dau_hieu`: mọi dấu hiệu (id, label, flag, rule, detail, và value cho M-Score, F-Score Dechow); `ghi_chu_nganh`, `ly_do`, `nganh`,
  `nguon`, `lay_luc`, `luu_y` (flag true là cần xem kỹ, null là không đánh giá được; không kết luận gian lận).
- Đọc `fundamentals/`, `industries.json`, `financial-ratios/`, `statements-financial/` (dấu hiệu ngoại bảng ngân hàng). Không đọc số ngân hàng chủ
  sở hữu tự nhập (CASA, nợ nhóm 2 nhập tay ở Firestore): điểm sức khỏe ngân hàng ở đây có thể ít tiêu chí hơn trên trang. Không đọc văn bản
  công bố (dấu hiệu tranh chấp có ở `thuyet_minh_gian_tiep`).
- `valuation/quality.py` là phép tính thuần trên số đã lưu, nên vào danh sách module được phép import của server MCP.
- Thêm vào `docs/claude-project-instructions.md` (mục Chọn công cụ). Kiểm thật: 56 mã có dữ liệu cơ bản đều trả được; 8 mã bật M-Score, 10 mã bật
  F-Score Dechow, như trên trang.
