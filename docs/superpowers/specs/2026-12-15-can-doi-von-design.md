# Vốn ngắn hạn tài trợ tài sản dài hạn (Chất lượng báo cáo)

Ngày: 15/12/2026. Nguồn: CGBA buổi 4, phần IV mục 4, "Nguyên tắc cân đối tài sản – nguồn vốn". Ngưỡng do chủ sở hữu chọn ngày 15/12/2026.

## Dấu hiệu

- Mã dấu hiệu: `short_funds_long`, tên hiển thị "Vốn ngắn hạn tài trợ tài sản dài hạn".
- Nằm ở bước 1 (Động cơ) của quy trình điều tra, cạnh dấu hiệu Nợ vay đến hạn trong 12 tháng lớn.
- Số lấy từ báo cáo tài chính VNDirect lưu trên máy (`data/statements`), gồm tài sản ngắn hạn, nợ ngắn hạn và vay ngắn hạn.

## Khi nào bật

Dấu hiệu bật khi cả 4 quý gần nhất đều thỏa hai điều:

- nợ ngắn hạn lớn hơn tài sản ngắn hạn;
- có vay ngắn hạn.

Lý do: khi đó công ty đang lấy vốn ngắn hạn để tài trợ tài sản dài hạn. Nợ đến hạn mà tài sản chưa tạo ra tiền thì công ty mất khả năng thanh toán.

## Trường hợp không bật

- Có quý nợ ngắn hạn vượt tài sản ngắn hạn mà không có vay ngắn hạn: phần thiếu đến từ chiếm dụng vốn (người mua trả trước, phải trả nhà cung cấp, như Coteccons thời đỉnh cao). Dấu hiệu chỉ ghi chú quý đó, không bật.
- Không đủ 4 quý vượt: không bật. Phần chi tiết ghi số quý vượt trên 4.

## Ngành và dữ liệu thiếu

- Ngân hàng, chứng khoán, bảo hiểm: không đánh giá, có ghi lý do. Các ngành này không chia tài sản và nợ theo ngắn hạn, dài hạn như doanh nghiệp thường.
- Bất động sản vẫn được đánh giá.
- Một quý thiếu dòng nào thì không kết luận. Phần chi tiết nêu dòng thiếu và quý thiếu.

## Đếm ngày 15/12/2026

Trên 42 mã có báo cáo chi tiết, 1 mã bật dấu hiệu.
