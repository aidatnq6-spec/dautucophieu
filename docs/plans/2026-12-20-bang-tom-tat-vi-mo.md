# Kế hoạch: Bảng tóm tắt vĩ mô

Spec: [2026-12-20-bang-tom-tat-vi-mo-design.md](../superpowers/specs/2026-12-20-bang-tom-tat-vi-mo-design.md)

1. Backend, viết test trước (`backend/tests/domain/test_macro_summary.py`, `backend/tests/api/test_macro_route.py`):
   - `macro_summary(*, spread, money, fiscal, corridor, credit, shocks, inflation) -> list[dict]`: 7 dòng theo thứ tự của spec, mỗi dòng `id, ten, nhan, canh_bao, so, ky, ngay, ly_do`.
   - `read_summary(data_dir, today) -> {"dong", "luu_y"}`: đọc kho, thêm `cu` theo hạn của từng nguồn.
   - `GET /internal/macro/summary`.
2. Web, viết test trước (`macro-summary.test.ts`): khối `MacroSummary` đầu trang Vĩ mô; thêm `id` cho sáu khối chi tiết để liên kết tới.
3. Chạy `verify.ps1`, merge, dựng lại ứng dụng, đối chiếu từng dòng với khối chi tiết.

Cần thử: kho trống; chưa đủ phiên để gắn nhãn; chỉ qua đêm đảo ngược; chưa nhập chỉ tiêu của năm; số cũ.
