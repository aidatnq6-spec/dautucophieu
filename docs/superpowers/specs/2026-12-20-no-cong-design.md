# Nợ công, 20/12/2026

Chủ sở hữu duyệt ngày 20/12/2026. Phần mới trong khối "Tài khóa và phối hợp chính sách" trên trang Vĩ mô.

## Nguồn (kiểm tra 20/12/2026)

- Không có nguồn nào vừa cho tổng nợ công vừa đọc tự động được. IMF trả 403; DBnomics cấm trong robots.txt; World Bank không có tổng nợ công; ADB chưa tìm được địa chỉ đọc dữ liệu.
- Số chính thức: Biểu 01 kèm Quyết định 2823/QĐ-BTC (14/08/2025), năm 2020–2024. Số 2023 là (R), 2024 là (P): ghi "điều chỉnh", "sơ bộ". Chưa thấy quyết định công bố số 2025, chỉ có ước tính 35–36% GDP trong báo cáo của Chính phủ.
- Trần và ngưỡng cảnh báo của Quốc hội: 2021–2025 là 60% và 55%; 2026–2030 là 60% và 50% (đọc qua báo, chưa đọc bản gốc nghị quyết). Năm 2020 thuộc giai đoạn trước, chưa có trần đã kiểm tra nên để trống kèm lý do.
- World Bank `DT.DOD.DPPG.CD`: nợ nước ngoài dài hạn của khu vực công và được bảo lãnh, USD; chia cho GDP danh nghĩa `NY.GDP.MKTP.CD` cùng năm.

## Quy tắc

- Số chính thức trong `config/public-debt.json`, mỗi số kèm nguồn và ngày đọc. Nhập tay mỗi năm một lần, không tự tính.
- Các phần (Chính phủ, bảo lãnh, địa phương) trong biểu của Bộ cộng lại lớn hơn tổng ở mọi năm. Giữ nguyên như công bố và ghi chú, không tự cộng hay sửa.
- Ước tính là khoảng thì giữ cả hai đầu, không lấy điểm giữa.
- Cách trần = trần của đúng giai đoạn trừ nợ công/GDP. Đủ từ ngưỡng cảnh báo trở lên thì đánh dấu. Không gắn nhãn tốt hay xấu.
- Từ 01/10 mà chưa có số ngoài ước tính của năm trước thì nhắc số đã cũ (quyết định gần nhất ra giữa tháng 8).
- Số World Bank là một phần của nợ công, không thay cho tổng. Đọc lỗi thì giữ số cũ và ghi rõ.

## Cách làm

Đã cân nhắc để chủ sở hữu tự nhập như chỉ tiêu GDP; chọn tệp cấu hình vì mỗi năm chỉ đổi một lần. `domain/public_debt.py` (thuần), `market/public_debt.py` (đọc tệp, đọc World Bank mỗi ngày một lần cùng lượt với GDP vào `data/macro/vn-public-debt.json`), `/internal/macro/fiscal` → `no_cong`. MCP: `tai_khoa` → `no_cong`, cùng phép tính với trang web, có cả khi thiếu số ngân sách (chủ sở hữu yêu cầu 20/12/2026). Bản tin chưa có.
